"""
test_back_end.py - Statement-coverage unit tests for back_end.py.
"""

import pytest

from back_end import BackEnd, BackEndFilePaths
from builders import (account_line, game_line, collection_line, end_line, write_lines, make_state,
                      user_transaction_line, sell_line, buy_line)
from data_files import UserAccountsFile, AvailableGamesFile, GamesCollectionFile, TransactionFile
from error_logger import FatalError
from transactions import AddCreditTransaction


def make_paths(tmp_path):
    """BackEndFilePaths for seven files inside the test's temporary folder."""
    names = ["merged", "old_accounts", "old_games", "old_collection",
             "new_accounts", "new_games", "new_collection"]
    return BackEndFilePaths(*[str(tmp_path / f"{name}.txt") for name in names])


def write_old_files(tmp_path):
    """Old files: 'admin' (AA, 100.00) and 'seller' (SS, 0.00); 'seller' sells 'Celeste' at 20.00;
    the collection is empty."""
    write_lines(tmp_path / "old_accounts.txt", [account_line("admin", "AA", 100),
                                                account_line("seller", "SS", 0), end_line(28)])
    write_lines(tmp_path / "old_games.txt", [game_line("Celeste", "seller", 20), end_line(49)])
    write_lines(tmp_path / "old_collection.txt", [end_line(42)])


class TestBackEndFilePathsInit:
    """Method under test: BackEndFilePaths.__init__."""

    def test_stores_all_seven_paths(self):
        """Seven names 'm', 'oa', 'og', 'oc', 'na', 'ng', 'nc'. Expected: each stored in its own attribute."""
        p = BackEndFilePaths("m", "oa", "og", "oc", "na", "ng", "nc")
        assert (p.merged_transactions, p.old_accounts, p.old_games, p.old_collection,
                p.new_accounts, p.new_games, p.new_collection) == \
               ("m", "oa", "og", "oc", "na", "ng", "nc")


class TestBackEndInit:
    """Method under test: BackEnd.__init__."""

    def test_creates_file_handlers(self, logger):
        """BackEnd(logger). Expected: the logger and one handler for each kind of file."""
        back_end = BackEnd(logger)
        assert back_end.logger is logger
        assert isinstance(back_end.accounts_file, UserAccountsFile)
        assert isinstance(back_end.games_file, AvailableGamesFile)
        assert isinstance(back_end.collection_file, GamesCollectionFile)
        assert isinstance(back_end.transaction_file, TransactionFile)


class TestLoadOldFiles:
    """Method under test: BackEnd.load_old_files."""

    def test_loads_all_three_files(self, tmp_path, logger):
        """Old accounts, games and collection files. Expected: a SystemState holding 2 accounts, 1 game and 0 owned games."""
        write_old_files(tmp_path)
        state = BackEnd(logger).load_old_files(make_paths(tmp_path))
        assert sorted(state.accounts) == ["admin", "seller"]
        assert [g.game_name for g in state.games_for_sale] == ["Celeste"]
        assert state.owned_games == []


class TestApplyTransactions:
    """Method under test: BackEnd.apply_transactions."""

    def test_applies_in_order(self, logger):
        """Two 06 lines adding 10.00 then 5.00 to 'a' (0.00). Expected: 'a' has 15.00."""
        state = make_state(accounts=[("a", "FS", 0.0)])
        transactions = [AddCreditTransaction.from_line(user_transaction_line("06", "a", "FS", 10)),
                        AddCreditTransaction.from_line(user_transaction_line("06", "a", "FS", 5))]
        BackEnd(logger).apply_transactions(state, transactions)
        assert state.find_account("a").credit == 15.0

    def test_no_transactions(self, logger):
        """An empty list (loop body never runs). Expected: the state is unchanged."""
        state = make_state(accounts=[("a", "FS", 3.0)])
        BackEnd(logger).apply_transactions(state, [])
        assert state.find_account("a").credit == 3.0


class TestWriteNewFiles:
    """Method under test: BackEnd.write_new_files."""

    def test_writes_three_files(self, tmp_path, logger):
        """State with 1 account, 1 game, 1 owned game. Expected: the three new files, each ending in END."""
        state = make_state(accounts=[("a", "FS", 1.0)], games=[("G", "a", 2.0)], owned=[("H", "a")])
        paths = make_paths(tmp_path)
        BackEnd(logger).write_new_files(state, paths)
        assert (tmp_path / "new_accounts.txt").read_text().splitlines() == \
               [account_line("a", "FS", 1), end_line(28)]
        assert (tmp_path / "new_games.txt").read_text().splitlines() == \
               [game_line("G", "a", 2), end_line(49)]
        assert (tmp_path / "new_collection.txt").read_text().splitlines() == \
               [collection_line("H", "a"), end_line(42)]


class TestRun:
    """Method under test: BackEnd.run."""

    def test_full_overnight_update(self, tmp_path, logger):
        """Merged file: create 'newuser', admin buys 'Celeste' for 20.00, seller sells 'Hades', then 00. Expected: new files show all three changes."""
        write_old_files(tmp_path)
        write_lines(tmp_path / "merged.txt", [
            user_transaction_line("01", "newuser", "FS", 0),
            buy_line("Celeste", "seller", "admin", 20),
            sell_line("Hades", "seller", 25),
            user_transaction_line("00", "", "  ", 0)])
        BackEnd(logger).run(make_paths(tmp_path))
        assert (tmp_path / "new_accounts.txt").read_text().splitlines() == [
            account_line("admin", "AA", 80), account_line("seller", "SS", 20),
            account_line("newuser", "FS", 0), end_line(28)]
        assert (tmp_path / "new_games.txt").read_text().splitlines() == [
            game_line("Celeste", "seller", 20), game_line("Hades", "seller", 25), end_line(49)]
        assert (tmp_path / "new_collection.txt").read_text().splitlines() == [
            collection_line("Celeste", "admin"), end_line(42)]

    def test_fatal_error_writes_nothing(self, tmp_path, logger):
        """Old accounts file has a 5-character line. Expected: FatalError, and no new files are created."""
        write_old_files(tmp_path)
        write_lines(tmp_path / "old_accounts.txt", ["short", end_line(28)])
        write_lines(tmp_path / "merged.txt", [user_transaction_line("00", "", "  ", 0)])
        with pytest.raises(FatalError):
            BackEnd(logger).run(make_paths(tmp_path))
        assert not (tmp_path / "new_accounts.txt").exists()
