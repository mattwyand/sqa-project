"""
test_main.py - Statement-coverage unit tests for main.py.
"""

import os
import runpy
import sys

import pytest

from builders import account_line, game_line, end_line, write_lines, user_transaction_line
from main import main, USAGE


def file_arguments(tmp_path):
    """The seven command-line arguments, all inside the test's temporary folder."""
    names = ["merged", "old_accounts", "old_games", "old_collection",
             "new_accounts", "new_games", "new_collection"]
    return [str(tmp_path / f"{name}.txt") for name in names]


class TestMain:
    """Method under test: main."""

    def test_wrong_number_of_arguments(self, capsys):
        """Only 2 arguments. Expected: usage message printed and exit status 1."""
        assert main(["a", "b"]) == 1
        assert capsys.readouterr().out == USAGE + "\n"

    def test_successful_run(self, tmp_path, capsys):
        """Seven valid files; merged file holds one 06 adding 5.00 to 'admin'. Expected: exit status 0 and admin has 105.00."""
        write_lines(tmp_path / "old_accounts.txt", [account_line("admin", "AA", 100), end_line(28)])
        write_lines(tmp_path / "old_games.txt", [game_line("Celeste", "admin", 20), end_line(49)])
        write_lines(tmp_path / "old_collection.txt", [end_line(42)])
        write_lines(tmp_path / "merged.txt", [user_transaction_line("06", "admin", "AA", 5),
                                              user_transaction_line("00", "", "  ", 0)])
        assert main(file_arguments(tmp_path)) == 0
        assert (tmp_path / "new_accounts.txt").read_text().splitlines()[0] == \
               account_line("admin", "AA", 105)
        assert capsys.readouterr().out == ""

    def test_fatal_error_exit_status(self, tmp_path, capsys):
        """Merged file contains unknown code '99'. Expected: one 'ERROR: Fatal error' line and exit status 1."""
        write_lines(tmp_path / "old_accounts.txt", [end_line(28)])
        write_lines(tmp_path / "old_games.txt", [end_line(49)])
        write_lines(tmp_path / "old_collection.txt", [end_line(42)])
        write_lines(tmp_path / "merged.txt", ["99 bad"])
        assert main(file_arguments(tmp_path)) == 1
        assert capsys.readouterr().out.startswith("ERROR: Fatal error")


class TestScriptEntryPoint:
    """Method under test: the 'if __name__ == "__main__"' entry point of main.py."""

    def test_running_the_script_exits_with_mains_status(self, monkeypatch, capsys):
        """Run main.py as a script with no arguments. Expected: usage printed and the program exits with status 1."""
        main_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
        monkeypatch.setattr(sys, "argv", ["main.py"])
        with pytest.raises(SystemExit) as exit_info:
            runpy.run_path(main_path, run_name="__main__")
        assert exit_info.value.code == 1
        assert capsys.readouterr().out == USAGE + "\n"
