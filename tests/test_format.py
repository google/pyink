import re
from collections.abc import Iterator
from dataclasses import replace
from typing import Any
from unittest.mock import patch

import pytest

import pyink
from pyink.mode import TargetVersion
from tests.util import (
    all_data_cases,
    assert_format,
    dump_to_stderr,
    read_data,
    read_data_with_mode,
)


@pytest.fixture(autouse=True)
def patch_dump_to_file(request: Any) -> Iterator[None]:
    with patch("pyink.dump_to_file", dump_to_stderr):
        yield


def check_file(subdir: str, filename: str, *, data: bool = True) -> None:
    args, source, expected = read_data_with_mode(subdir, filename, data=data)
    assert_format(
        source,
        expected,
        args.mode,
        fast=args.fast,
        minimum_version=args.minimum_version,
        lines=args.lines,
        no_preview_line_length_1=args.no_preview_line_length_1,
    )
    if args.minimum_version is not None:
        major, minor = args.minimum_version
        target_version = TargetVersion[f"PY{major}{minor}"]
        mode = replace(args.mode, target_versions={target_version})
        assert_format(
            source,
            expected,
            mode,
            fast=args.fast,
            minimum_version=args.minimum_version,
            lines=args.lines,
            no_preview_line_length_1=args.no_preview_line_length_1,
        )


_DISABLED_TESTS = frozenset([
    "preview_comments7",
    "import_line_collapse",
    # Feature.UNPARENTHESIZED_EXCEPT_TYPES is disabled for now.
    "remove_except_types_parens",
])


@pytest.mark.filterwarnings("ignore:invalid escape sequence.*:DeprecationWarning")
@pytest.mark.parametrize(
    "filename",
    [
        pytest.param(name, marks=pytest.mark.skip(reason="Skipping to suppress black incompatibility."))
        if name in _DISABLED_TESTS
        else name
        for name in all_data_cases("cases")
    ],
)
def test_simple_format(filename: str) -> None:
    check_file("cases", filename)


@pytest.mark.parametrize("filename", all_data_cases("line_ranges_formatted"))
def test_line_ranges_line_by_line(filename: str) -> None:
    args, source, expected = read_data_with_mode("line_ranges_formatted", filename)
    assert (
        source == expected
    ), "Test cases in line_ranges_formatted must already be formatted."
    line_count = len(source.splitlines())
    for line in range(1, line_count + 1):
        assert_format(
            source,
            expected,
            args.mode,
            fast=args.fast,
            minimum_version=args.minimum_version,
            lines=[(line, line)],
        )


# =============== #
# Unusual cases
# =============== #


def test_empty() -> None:
    source = expected = ""
    assert_format(source, expected)


def test_patma_invalid() -> None:
    source, expected = read_data("miscellaneous", "pattern_matching_invalid")
    mode = pyink.Mode(target_versions={pyink.TargetVersion.PY310})
    with pytest.raises(pyink.parsing.InvalidInput) as exc_info:
        assert_format(source, expected, mode, minimum_version=(3, 10))

    exc_info.match(
        re.escape(
            "cannot parse for target version Python 3.10: 10:11\n"
            "        case a := b:\n"
            "              ^\n"
            "ParseError: bad input"
        )
    )


# =============== #
# contains_fmt_directive
# =============== #


@pytest.mark.parametrize(
    "comment_line,expected",
    [
        # Real directives should be detected
        ("# fmt: off", True),
        ("# fmt:off", True),
        ("# fmt: on", True),
        ("# fmt:on", True),
        ("# fmt: skip", True),
        ("# fmt:skip", True),
        ("# yapf: disable", True),
        ("# yapf: enable", True),
        # Multiple comments on one line
        ("# foo # fmt: off", True),
        ("# fmt: off # bar", True),
        ("## foo # fmt: off", True),
        # Semicolon-separated comments
        ("# foo; # fmt: off", True),
        # "##"-prefixed comments are NOT directives (regression test for #102)
        ("## fmt: off", False),
        ("## fmt: on", False),
        ("## fmt: skip", False),
        ("## yapf: disable", False),
        # Trailing stray "#" is not a directive
        ("# fmt: skip #", False),
        ("# fmt: off #", False),
        # Ordinary comments should not match
        ("# random comment", False),
        ("## random comment", False),
        ("# this mentions fmt: off in prose", False),
    ],
)
def test_contains_fmt_directive(comment_line: str, expected: bool) -> None:
    from pyink.comments import contains_fmt_directive

    assert contains_fmt_directive(comment_line) == expected
