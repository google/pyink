import pytest

from pyink import ink
from pyink.mode import Quote
from pyink.parsing import lib2to3_parse


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("""a = t'one {x}'\nb = t'two {x}'\nc = "three"\n""", Quote.SINGLE),
        ("""a = t"{f('one', 'two')}"\n""", Quote.DOUBLE),
        ("""a = t'''{f('one', 'two')}'''\n""", Quote.DOUBLE),
    ],
)
def test_template_string_majority_quote(source: str, expected: Quote) -> None:
    assert ink.majority_quote(lib2to3_parse(source)) == expected
