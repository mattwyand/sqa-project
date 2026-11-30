"""
test_data_files.py - Unit tests for data_files.py.

Every method has statement-coverage tests. DataFile.read also has a full
PATH-COVERAGE suite (class TestDataFileReadPathCoverage below).
"""

import pytest

from builders import (account_line, game_line, collection_line, end_line, write_lines,
                      user_transaction_line, refund_line, sell_line, buy_line)
from data_files import (DataFile, UserAccountsFile, AvailableGamesFile, GamesCollectionFile,
                        TransactionFile)
from error_logger import FatalError
from models import UserAccount, GameForSale, OwnedGame
from transactions import (EndOfSessionTransaction, CreateUserTransaction, RefundTransaction,
                          SellGameTransaction, BuyGameTransaction)

ACCOUNTS_END = end_line(28)


# =====================================================================================
#  PATH COVERAGE: DataFile.read
#
#  DataFile.read has a loop over the file's lines and two decisions inside it:
#     D1  "is the line the wrong length?"  -> True: fatal error (leaves the method)
#     D2  "is the line the END line?"      -> True: stop reading and return the records
#  Otherwise the line becomes a record and the loop goes round again. When the loop
#  runs out of lines without reaching END, the method ends after the loop.
#  Loop paths are tested for 0, 1 and 2 passes through the loop body.
# =====================================================================================

class TestDataFileReadPathCoverage:
    """Method under test: DataFile.read (via UserAccountsFile). Coverage: PATH coverage."""

    def test_p1_empty_file(self, tmp_path, logger, capsys):
        """P1: loop runs 0 times (empty file, no END line). Expected: fatal error 'missing END line'."""
        path = write_lines(tmp_path / "accounts.txt", [])
        with pytest.raises(FatalError):
            UserAccountsFile(logger).read(path)
        assert "missing END line" in capsys.readouterr().out

    def test_p2_first_line_wrong_length(self, tmp_path, logger, capsys):
        """P2: 1 pass, D1 true (first line is 5 characters). Expected: fatal error naming the length and the file."""
        path = write_lines(tmp_path / "accounts.txt", ["short", ACCOUNTS_END])
        with pytest.raises(FatalError):
            UserAccountsFile(logger).read(path)
        out = capsys.readouterr().out
        assert "line is 5 characters, expected 28" in out and path in out

    def test_p3_first_line_is_end(self, tmp_path, logger):
        """P3: 1 pass, D1 false, D2 true (file holds only END). Expected: empty list of records."""
        path = write_lines(tmp_path / "accounts.txt", [ACCOUNTS_END])
        assert UserAccountsFile(logger).read(path) == []

    def test_p4_one_record_then_end_of_file(self, tmp_path, logger, capsys):
        """P4: 1 pass through the record branch, then the file ends with no END line. Expected: fatal error 'missing END line'."""
        path = write_lines(tmp_path / "accounts.txt", [account_line("admin", "AA", 1)])
        with pytest.raises(FatalError):
            UserAccountsFile(logger).read(path)
        assert "missing END line" in capsys.readouterr().out

    def test_p5_one_record_then_wrong_length(self, tmp_path, logger):
        """P5: record branch, then D1 true on the 2nd line (29 characters). Expected: fatal error."""
        path = write_lines(tmp_path / "accounts.txt",
                           [account_line("admin", "AA", 1), account_line("admin", "AA", 1) + "x"])
        with pytest.raises(FatalError):
            UserAccountsFile(logger).read(path)

    def test_p6_one_record_then_end(self, tmp_path, logger):
        """P6: record branch once, then D2 true. Expected: the one record is returned."""
        path = write_lines(tmp_path / "accounts.txt", [account_line("admin", "AA", 1), ACCOUNTS_END])
        records = UserAccountsFile(logger).read(path)
        assert [(r.username, r.user_type, r.credit) for r in records] == [("admin", "AA", 1.0)]

    def test_p7_two_records_then_end(self, tmp_path, logger):
        """P7: record branch twice (loop repeats), then D2 true. Expected: both records, in file order."""
        path = write_lines(tmp_path / "accounts.txt",
                           [account_line("a", "AA", 1), account_line("b", "FS", 2), ACCOUNTS_END])
        assert [r.username for r in UserAccountsFile(logger).read(path)] == ["a", "b"]

    def test_p6_windows_line_endings(self, tmp_path, logger):
        """P6 again with Windows CRLF line endings. Expected: '\\r' is stripped, so the line length is still 28."""
        path = tmp_path / "accounts.txt"
        path.write_bytes((account_line("a", "AA", 1) + "\r\n" + ACCOUNTS_END + "\r\n").encode())
        assert [r.username for r in UserAccountsFile(logger).read(str(path))] == ["a"]


# =====================================================================================
#  Statement coverage for the rest of data_files.py
# =====================================================================================

class TestDataFileInit:
    """Method under test: DataFile.__init__."""

    def test_stores_logger(self, logger):
        """Create a UserAccountsFile with a logger. Expected: the logger is stored."""
        assert UserAccountsFile(logger).logger is logger


class TestDataFileAbstractMethods:
    """Methods under test: DataFile.name_width, parse_line, format_line, end_line (abstract)."""

    def test_base_class_methods_must_be_overridden(self, logger):
        """Call each method on the base DataFile. Expected: NotImplementedError from all four."""
        base = DataFile(logger)
        for call in (base.name_width, lambda: base.parse_line("x"),
                     lambda: base.format_line(None), base.end_line):
            with pytest.raises(NotImplementedError):
                call()


class TestDataFileParseCheckedLine:
    """Method under test: DataFile.parse_checked_line (added in the Phase 5 fix)."""

    def test_valid_line_is_parsed(self, logger):
        """Valid accounts line for 'admin'. Expected: the UserAccount from parse_line (the 'try' succeeds)."""
        account = UserAccountsFile(logger).parse_checked_line(account_line("admin", "AA", 1), "f")
        assert account.username == "admin"

    def test_invalid_number_is_fatal(self, logger, capsys):
        """Credit field '12x456.00'. Expected: the ValueError becomes a fatal error naming file 'f'."""
        with pytest.raises(FatalError):
            UserAccountsFile(logger).parse_checked_line(f"{'admin':<15} AA 12x456.00", "f")
        assert "invalid numeric field" in capsys.readouterr().out


class TestDataFileParseFields:
    """Method under test: DataFile.read -> parse_line on a bad numeric field."""

    def test_non_numeric_credit_is_fatal(self, tmp_path, logger, capsys):
        """Accounts line whose credit field is 'abcdef.gh'. Expected: a logged fatal error (FatalError), not a Python crash."""
        path = write_lines(tmp_path / "accounts.txt",
                           [f"{'admin':<15} AA abcdef.gh", ACCOUNTS_END])
        with pytest.raises(FatalError):
            UserAccountsFile(logger).read(path)
        assert "ERROR: Fatal error" in capsys.readouterr().out


class TestDataFileWrite:
    """Method under test: DataFile.write."""

    def test_writes_records_then_end(self, tmp_path, logger):
        """Write two accounts. Expected: two 28-character lines and then the END line."""
        path = tmp_path / "new_accounts.txt"
        UserAccountsFile(logger).write(str(path), [UserAccount("a", "AA", 1.0),
                                                   UserAccount("b", "FS", 2.5)])
        assert path.read_text().splitlines() == [account_line("a", "AA", 1),
                                                 account_line("b", "FS", 2.5), ACCOUNTS_END]

    def test_writes_only_end_for_no_records(self, tmp_path, logger):
        """Write an empty list (loop body never runs). Expected: the file holds just END."""
        path = tmp_path / "new_accounts.txt"
        UserAccountsFile(logger).write(str(path), [])
        assert path.read_text().splitlines() == [ACCOUNTS_END]


class TestUserAccountsFileMethods:
    """Methods under test: UserAccountsFile.name_width, parse_line, format_line, end_line."""

    def test_name_width(self, logger):
        """Call name_width(). Expected: 15, the username width."""
        assert UserAccountsFile(logger).name_width() == 15

    def test_parse_line(self, logger):
        """Line for 'admin', AA, 000123.45. Expected: UserAccount('admin', 'AA', 123.45)."""
        account = UserAccountsFile(logger).parse_line(account_line("admin", "AA", 123.45))
        assert (account.username, account.user_type, account.credit) == ("admin", "AA", 123.45)

    def test_format_line(self, logger):
        """UserAccount('admin', 'AA', 5). Expected: 'admin           AA 000005.00' (28 characters)."""
        line = UserAccountsFile(logger).format_line(UserAccount("admin", "AA", 5))
        assert line == "admin           AA 000005.00" and len(line) == 28

    def test_end_line(self, logger):
        """Call end_line(). Expected: \'END\' padded to 28 characters."""
        assert UserAccountsFile(logger).end_line() == ACCOUNTS_END


class TestAvailableGamesFileMethods:
    """Methods under test: AvailableGamesFile.name_width, parse_line, format_line, end_line."""

    def test_name_width(self, logger):
        """Call name_width(). Expected: 26, the game name width."""
        assert AvailableGamesFile(logger).name_width() == 26

    def test_parse_line(self, logger):
        """Line for 'Celeste' sold by 'seller' at 020.00. Expected: GameForSale('Celeste', 'seller', 20.0)."""
        game = AvailableGamesFile(logger).parse_line(game_line("Celeste", "seller", 20))
        assert (game.game_name, game.seller_username, game.price) == ("Celeste", "seller", 20.0)

    def test_format_line(self, logger):
        """GameForSale('Celeste', 'seller', 20). Expected: the 49-character line."""
        line = AvailableGamesFile(logger).format_line(GameForSale("Celeste", "seller", 20))
        assert line == game_line("Celeste", "seller", 20) and len(line) == 49

    def test_end_line(self, logger):
        """Call end_line(). Expected: \'END\' padded to 49 characters."""
        assert AvailableGamesFile(logger).end_line() == end_line(49)


class TestGamesCollectionFileMethods:
    """Methods under test: GamesCollectionFile.name_width, parse_line, format_line, end_line."""

    def test_name_width(self, logger):
        """Call name_width(). Expected: 26, the game name width."""
        assert GamesCollectionFile(logger).name_width() == 26

    def test_parse_line(self, logger):
        """Line for 'Celeste' owned by 'buyer'. Expected: OwnedGame('Celeste', 'buyer')."""
        owned = GamesCollectionFile(logger).parse_line(collection_line("Celeste", "buyer"))
        assert (owned.game_name, owned.owner_username) == ("Celeste", "buyer")

    def test_format_line(self, logger):
        """OwnedGame('Celeste', 'buyer'). Expected: the 42-character line."""
        line = GamesCollectionFile(logger).format_line(OwnedGame("Celeste", "buyer"))
        assert line == collection_line("Celeste", "buyer") and len(line) == 42

    def test_end_line(self, logger):
        """Call end_line(). Expected: \'END\' padded to 42 characters."""
        assert GamesCollectionFile(logger).end_line() == end_line(42)


class TestGamesFilesRead:
    """Method under test: DataFile.read through AvailableGamesFile and GamesCollectionFile."""

    def test_reads_games_file(self, tmp_path, logger):
        """Games file with one game and END. Expected: one GameForSale."""
        path = write_lines(tmp_path / "games.txt", [game_line("Celeste", "s", 20), end_line(49)])
        assert [g.game_name for g in AvailableGamesFile(logger).read(path)] == ["Celeste"]

    def test_reads_collection_file(self, tmp_path, logger):
        """Collection file with one owned game and END. Expected: one OwnedGame."""
        path = write_lines(tmp_path / "coll.txt", [collection_line("Celeste", "b"), end_line(42)])
        assert [o.owner_username for o in GamesCollectionFile(logger).read(path)] == ["b"]


class TestTransactionFileInit:
    """Method under test: TransactionFile.__init__."""

    def test_stores_logger(self, logger):
        """Create a TransactionFile with a logger. Expected: the logger is stored."""
        assert TransactionFile(logger).logger is logger


class TestTransactionFileRead:
    """Method under test: TransactionFile.read."""

    def test_reads_each_code_in_order(self, tmp_path, logger):
        """Lines 01, 03, 04, 05, 00 with a blank line between. Expected: matching Transaction objects in order; blank line skipped."""
        path = write_lines(tmp_path / "merged.txt", [
            user_transaction_line("01", "new", "FS", 0),
            sell_line("Celeste", "seller", 20),
            "",
            buy_line("Celeste", "seller", "buyer", 20),
            refund_line("buyer", "seller", 5),
            user_transaction_line("00", "", "  ", 0)])
        types = [type(t) for t in TransactionFile(logger).read(path)]
        assert types == [CreateUserTransaction, SellGameTransaction, BuyGameTransaction,
                         RefundTransaction, EndOfSessionTransaction]

    def test_unknown_code_is_fatal(self, tmp_path, logger, capsys):
        """A line starting with code '99'. Expected: fatal error naming the code and the file."""
        path = write_lines(tmp_path / "merged.txt", ["99 nonsense"])
        with pytest.raises(FatalError):
            TransactionFile(logger).read(path)
        assert "unknown transaction code '99'" in capsys.readouterr().out

    def test_non_numeric_amount_is_fatal(self, tmp_path, logger, capsys):
        """06 line whose credit field is 'abcdef.gh'. Expected: a logged fatal error (FatalError), not a Python crash."""
        path = write_lines(tmp_path / "merged.txt", [f"06 {'buyer':<15} FS abcdef.gh"])
        with pytest.raises(FatalError):
            TransactionFile(logger).read(path)
        assert "ERROR: Fatal error" in capsys.readouterr().out
