"""
test_file_formats.py - Statement-coverage unit tests for file_formats.py.
"""

from file_formats import (pad_text, format_money, read_text_field, read_money_field,
                          ACCOUNTS_LINE_LENGTH, AVAILABLE_GAMES_LINE_LENGTH,
                          COLLECTION_LINE_LENGTH, MAX_CREDIT)


class TestLineLengths:
    """Method under test: module constants (line lengths of the data files)."""

    def test_line_lengths_match_requirements(self):
        """Constants computed from the field widths. Expected: 28, 49 and 42 characters."""
        assert ACCOUNTS_LINE_LENGTH == 28
        assert AVAILABLE_GAMES_LINE_LENGTH == 49
        assert COLLECTION_LINE_LENGTH == 42

    def test_max_credit_fits_credit_field(self):
        """MAX_CREDIT formatted in the 9-character credit field. Expected: '999999.99', exactly 9 characters."""
        assert format_money(MAX_CREDIT, 9) == "999999.99"


class TestPadText:
    """Method under test: pad_text."""

    def test_pads_short_text(self):
        """'abc' padded to 6. Expected: 'abc   ' (left-justified, filled with spaces)."""
        assert pad_text("abc", 6) == "abc   "


class TestFormatMoney:
    """Method under test: format_money."""

    def test_formats_with_zero_padding_and_two_decimals(self):
        """5 in a 9-character field. Expected: '000005.00'."""
        assert format_money(5, 9) == "000005.00"

    def test_rounds_to_cents(self):
        """20.004999 in a 6-character price field. Expected: '020.00' (rounded to cents)."""
        assert format_money(20.004999, 6) == "020.00"


class TestReadTextField:
    """Method under test: read_text_field."""

    def test_strips_padding(self):
        """Field 'bob   ' at position 3, width 6. Expected: 'bob'."""
        assert read_text_field("01 bob    FS", 3, 6) == "bob"


class TestReadMoneyField:
    """Method under test: read_money_field."""

    def test_reads_number(self):
        """Field '000123.45'. Expected: 123.45 (the 'field not empty' branch)."""
        assert read_money_field("x 000123.45", 2, 9) == 123.45

    def test_empty_field_is_zero(self):
        """Field of only spaces (as on the END line). Expected: 0.0 (the 'empty' branch)."""
        assert read_money_field("END      ", 3, 6) == 0.0
