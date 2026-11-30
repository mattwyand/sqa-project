"""
test_error_logger.py - Statement-coverage unit tests for error_logger.py.
"""

import pytest

from error_logger import ErrorLogger, FatalError


class TestLogConstraintError:
    """Method under test: ErrorLogger.log_constraint_error."""

    def test_prints_error_with_transaction(self, capsys):
        """Description 'bad' and line '01 x'. Expected: one 'ERROR: Failed constraint' line naming the transaction."""
        ErrorLogger().log_constraint_error("bad", "01 x")
        assert capsys.readouterr().out == "ERROR: Failed constraint: bad | transaction: 01 x\n"


class TestLogFatalError:
    """Method under test: ErrorLogger.log_fatal_error."""

    def test_prints_error_with_file_and_stops(self, capsys):
        """Description 'bad' and file 'f.txt'. Expected: 'ERROR: Fatal error' line naming the file, then FatalError raised."""
        with pytest.raises(FatalError):
            ErrorLogger().log_fatal_error("bad", "f.txt")
        assert capsys.readouterr().out == "ERROR: Fatal error: bad | file: f.txt\n"


class TestLogUsageError:
    """Method under test: ErrorLogger.log_usage_error."""

    def test_prints_usage(self, capsys):
        """Usage text 'usage: x'. Expected: the text printed on its own line."""
        ErrorLogger().log_usage_error("usage: x")
        assert capsys.readouterr().out == "usage: x\n"
