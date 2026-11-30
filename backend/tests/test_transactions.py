"""
test_transactions.py - Statement-coverage unit tests for transactions.py.

Each apply() test builds a small SystemState, applies one transaction and checks the
state and the terminal log. A failed constraint must print an 'ERROR: Failed
constraint' line and leave the state unchanged.
"""

import pytest

from builders import (make_state, user_transaction_line, refund_line, sell_line, buy_line)
from models import UserAccount
from transactions import (exceeds_max_credit, Transaction, UserTransaction, EndOfSessionTransaction,
                          CreateUserTransaction, DeleteUserTransaction, AddCreditTransaction,
                          RefundTransaction, SellGameTransaction, BuyGameTransaction,
                          TRANSACTION_TYPES)

CONSTRAINT_ERROR = "ERROR: Failed constraint"


def credits(state):
    """Every account's credit, by username, for checking that nothing changed."""
    return {name: account.credit for name, account in state.accounts.items()}


# ---- Helper ----

class TestExceedsMaxCredit:
    """Method under test: exceeds_max_credit (added in the Phase 5 fix)."""

    def test_at_maximum(self):
        """999000.00 + 999.99 = 999999.99. Expected: False (the maximum itself is allowed)."""
        assert exceeds_max_credit(UserAccount("a", "FS", 999000.0), 999.99) is False

    def test_over_maximum(self):
        """999999.99 + 0.01. Expected: True."""
        assert exceeds_max_credit(UserAccount("a", "FS", 999999.99), 0.01) is True


# ---- Transaction (base class) ----

class TestTransactionInit:
    """Method under test: Transaction.__init__."""

    def test_stores_line(self):
        """Transaction('00 x'). Expected: the original line is kept for error messages."""
        assert Transaction("00 x").line == "00 x"


class TestTransactionAbstractMethods:
    """Methods under test: Transaction.from_line and Transaction.apply (abstract)."""

    def test_from_line_must_be_overridden(self):
        """Call Transaction.from_line. Expected: NotImplementedError."""
        with pytest.raises(NotImplementedError):
            Transaction.from_line("00")

    def test_apply_must_be_overridden(self, logger):
        """Call apply on a base Transaction. Expected: NotImplementedError."""
        with pytest.raises(NotImplementedError):
            Transaction("00").apply(make_state(), logger)


# ---- UserTransaction (codes 00, 01, 02, 06) ----

class TestUserTransactionInit:
    """Method under test: UserTransaction.__init__."""

    def test_stores_fields(self):
        """UserTransaction(line, 'bob', 'FS', 5.0). Expected: line, username, type and credit stored."""
        t = UserTransaction("line", "bob", "FS", 5.0)
        assert (t.line, t.username, t.user_type, t.credit) == ("line", "bob", "FS", 5.0)


class TestUserTransactionFromLine:
    """Method under test: UserTransaction.from_line."""

    def test_reads_fields(self):
        """'01 newuser         FS 000050.00'. Expected: CreateUserTransaction with 'newuser', 'FS', 50.0."""
        line = user_transaction_line("01", "newuser", "FS", 50)
        t = CreateUserTransaction.from_line(line)
        assert (type(t), t.username, t.user_type, t.credit, t.line) == \
               (CreateUserTransaction, "newuser", "FS", 50.0, line)


# ---- 00 end of session ----

class TestEndOfSessionApply:
    """Method under test: EndOfSessionTransaction.apply."""

    def test_changes_nothing(self, logger, capsys):
        """Apply a 00 line. Expected: no change to the state and nothing printed."""
        state = make_state(accounts=[("a", "AA", 1.0)])
        EndOfSessionTransaction.from_line(user_transaction_line("00", "a", "AA", 0)).apply(state, logger)
        assert credits(state) == {"a": 1.0} and capsys.readouterr().out == ""


# ---- 01 create ----

class TestCreateUserApply:
    """Method under test: CreateUserTransaction.apply."""

    def test_creates_new_user(self, logger):
        """Create 'new' (FS, 0.00), who doesn't exist. Expected: account added."""
        state = make_state()
        CreateUserTransaction.from_line(user_transaction_line("01", "new", "FS", 0)).apply(state, logger)
        assert state.find_account("new").user_type == "FS"

    def test_existing_username_rejected(self, logger, capsys):
        """Create 'a', who already exists with 1.00. Expected: constraint error; 'a' unchanged."""
        state = make_state(accounts=[("a", "AA", 1.0)])
        CreateUserTransaction.from_line(user_transaction_line("01", "a", "FS", 9)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out
        assert (state.find_account("a").user_type, state.find_account("a").credit) == ("AA", 1.0)


# ---- 02 delete ----

class TestDeleteUserApply:
    """Method under test: DeleteUserTransaction.apply."""

    def test_deletes_existing_user(self, logger):
        """Delete 'a', who exists and sells 'G'. Expected: 'a' removed and 'G' no longer for sale."""
        state = make_state(accounts=[("a", "FS", 1.0)], games=[("G", "a", 5.0)])
        DeleteUserTransaction.from_line(user_transaction_line("02", "a", "FS", 1)).apply(state, logger)
        assert state.find_account("a") is None and state.games_for_sale == []

    def test_missing_user_rejected(self, logger, capsys):
        """Delete 'ghost', who doesn't exist. Expected: constraint error; state unchanged."""
        state = make_state(accounts=[("a", "FS", 1.0)])
        DeleteUserTransaction.from_line(user_transaction_line("02", "ghost", "FS", 0)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out and list(state.accounts) == ["a"]


# ---- 06 add credit ----

class TestAddCreditApply:
    """Method under test: AddCreditTransaction.apply."""

    def test_adds_credit(self, logger):
        """Add 100.00 to 'a' (50.00). Expected: 'a' has 150.00."""
        state = make_state(accounts=[("a", "FS", 50.0)])
        AddCreditTransaction.from_line(user_transaction_line("06", "a", "FS", 100)).apply(state, logger)
        assert state.find_account("a").credit == 150.0

    def test_missing_user_rejected(self, logger, capsys):
        """Add credit to 'ghost', who doesn't exist. Expected: constraint error."""
        state = make_state()
        AddCreditTransaction.from_line(user_transaction_line("06", "ghost", "FS", 1)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out

    def test_cannot_exceed_maximum_credit(self, logger, capsys):
        """Add 1000.00 to 'a' (999500.00); 1,000,500.00 doesn't fit the 9-character credit field (max 999999.99). Expected: constraint error; credit unchanged."""
        state = make_state(accounts=[("a", "FS", 999500.0)])
        AddCreditTransaction.from_line(user_transaction_line("06", "a", "FS", 1000)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out
        assert state.find_account("a").credit == 999500.0

    def test_reaching_exactly_maximum_is_allowed(self, logger, capsys):
        """Add 999.99 to 'a' (999000.00) = exactly 999999.99. Expected: accepted, no error."""
        state = make_state(accounts=[("a", "FS", 999000.0)])
        AddCreditTransaction.from_line(user_transaction_line("06", "a", "FS", 999.99)).apply(state, logger)
        assert capsys.readouterr().out == ""
        assert round(state.find_account("a").credit, 2) == 999999.99


# ---- 05 refund ----

class TestRefundInit:
    """Method under test: RefundTransaction.__init__."""

    def test_stores_fields(self):
        """RefundTransaction(line, 'b', 's', 5.0). Expected: all fields stored."""
        t = RefundTransaction("line", "b", "s", 5.0)
        assert (t.line, t.buyer_username, t.seller_username, t.amount) == ("line", "b", "s", 5.0)


class TestRefundFromLine:
    """Method under test: RefundTransaction.from_line."""

    def test_reads_fields(self):
        """'05 buyer ... seller ... 000005.00'. Expected: buyer 'buyer', seller 'seller', amount 5.0."""
        t = RefundTransaction.from_line(refund_line("buyer", "seller", 5))
        assert (t.buyer_username, t.seller_username, t.amount) == ("buyer", "seller", 5.0)


class TestRefundApply:
    """Method under test: RefundTransaction.apply."""

    def test_moves_credit(self, logger):
        """Refund 5.00 from 's' (20.00) to 'b' (10.00). Expected: s = 15.00, b = 15.00."""
        state = make_state(accounts=[("b", "FS", 10.0), ("s", "FS", 20.0)])
        RefundTransaction.from_line(refund_line("b", "s", 5)).apply(state, logger)
        assert credits(state) == {"b": 15.0, "s": 15.0}

    def test_missing_buyer_rejected(self, logger, capsys):
        """Buyer 'ghost' doesn't exist. Expected: constraint error; seller unchanged."""
        state = make_state(accounts=[("s", "FS", 20.0)])
        RefundTransaction.from_line(refund_line("ghost", "s", 5)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out and credits(state) == {"s": 20.0}

    def test_missing_seller_rejected(self, logger, capsys):
        """Seller 'ghost' doesn't exist. Expected: constraint error; buyer unchanged."""
        state = make_state(accounts=[("b", "FS", 10.0)])
        RefundTransaction.from_line(refund_line("b", "ghost", 5)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out and credits(state) == {"b": 10.0}

    def test_seller_cannot_go_negative(self, logger, capsys):
        """Refund 30.00 from 's', who has 20.00 ('no user should ever have a negative balance'). Expected: constraint error; both credits unchanged."""
        state = make_state(accounts=[("b", "FS", 10.0), ("s", "FS", 20.0)])
        RefundTransaction.from_line(refund_line("b", "s", 30)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out
        assert credits(state) == {"b": 10.0, "s": 20.0}

    def test_buyer_cannot_exceed_maximum_credit(self, logger, capsys):
        """Refund 10.00 to 'b', who has 999995.00. Expected: constraint error; both credits unchanged."""
        state = make_state(accounts=[("b", "FS", 999995.0), ("s", "FS", 20.0)])
        RefundTransaction.from_line(refund_line("b", "s", 10)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out
        assert credits(state) == {"b": 999995.0, "s": 20.0}


# ---- 03 sell ----

class TestSellInit:
    """Method under test: SellGameTransaction.__init__."""

    def test_stores_fields(self):
        """SellGameTransaction(line, 'G', 's', 5.0). Expected: all fields stored."""
        t = SellGameTransaction("line", "G", "s", 5.0)
        assert (t.line, t.game_name, t.seller_username, t.price) == ("line", "G", "s", 5.0)


class TestSellFromLine:
    """Method under test: SellGameTransaction.from_line."""

    def test_reads_fields(self):
        """'03 Stardew Valley ... seller 015.00'. Expected: game 'Stardew Valley' (with its space), seller 'seller', price 15.0."""
        t = SellGameTransaction.from_line(sell_line("Stardew Valley", "seller", 15))
        assert (t.game_name, t.seller_username, t.price) == ("Stardew Valley", "seller", 15.0)


class TestSellApply:
    """Method under test: SellGameTransaction.apply."""

    def test_puts_game_for_sale(self, logger):
        """'s' sells new game 'G' at 5.00. Expected: 'G' added to the games for sale."""
        state = make_state(accounts=[("s", "SS", 0.0)])
        SellGameTransaction.from_line(sell_line("G", "s", 5)).apply(state, logger)
        assert [(g.game_name, g.seller_username, g.price) for g in state.games_for_sale] == \
               [("G", "s", 5.0)]

    def test_duplicate_game_name_rejected(self, logger, capsys):
        """'s' sells 'G', which 'x' already sells ('all games must have unique names'). Expected: constraint error; only one 'G' for sale."""
        state = make_state(accounts=[("s", "SS", 0.0), ("x", "SS", 0.0)], games=[("G", "x", 1.0)])
        SellGameTransaction.from_line(sell_line("G", "s", 5)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out
        assert [g.seller_username for g in state.games_for_sale] == ["x"]

    def test_missing_seller_rejected(self, logger, capsys):
        """'ghost' (deleted earlier in the day) sells 'G'. Expected: constraint error; nothing for sale."""
        state = make_state()
        SellGameTransaction.from_line(sell_line("G", "ghost", 5)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out and state.games_for_sale == []


# ---- 04 buy ----

class TestBuyInit:
    """Method under test: BuyGameTransaction.__init__."""

    def test_stores_fields(self):
        """BuyGameTransaction(line, 'G', 's', 'b', 5.0). Expected: all fields stored."""
        t = BuyGameTransaction("line", "G", "s", "b", 5.0)
        assert (t.line, t.game_name, t.seller_username, t.buyer_username, t.price) == \
               ("line", "G", "s", "b", 5.0)


class TestBuyFromLine:
    """Method under test: BuyGameTransaction.from_line."""

    def test_reads_fields(self):
        """'04 Celeste ... seller ... buyer 020.00'. Expected: game, seller, buyer and price 20.0."""
        t = BuyGameTransaction.from_line(buy_line("Celeste", "seller", "buyer", 20))
        assert (t.game_name, t.seller_username, t.buyer_username, t.price) == \
               ("Celeste", "seller", "buyer", 20.0)


class TestBuyApply:
    """Method under test: BuyGameTransaction.apply."""

    @staticmethod
    def shop(buyer_credit=50.0, seller_credit=0.0, owned=()):
        """A state where 's' sells 'G' at 20.00 and 'b' can buy it."""
        return make_state(accounts=[("b", "BS", buyer_credit), ("s", "SS", seller_credit)],
                          games=[("G", "s", 20.0)], owned=owned)

    def test_successful_purchase(self, logger):
        """'b' (50.00) buys 'G' from 's' (0.00) for 20.00. Expected: b = 30.00, s = 20.00, 'b' owns 'G'."""
        state = self.shop()
        BuyGameTransaction.from_line(buy_line("G", "s", "b", 20)).apply(state, logger)
        assert credits(state) == {"b": 30.0, "s": 20.0}
        assert [(o.game_name, o.owner_username) for o in state.owned_games] == [("G", "b")]

    def test_missing_buyer_rejected(self, logger, capsys):
        """Buyer 'ghost' doesn't exist. Expected: constraint error; nothing changes."""
        state = self.shop()
        BuyGameTransaction.from_line(buy_line("G", "s", "ghost", 20)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out and state.owned_games == []

    def test_insufficient_credit_rejected(self, logger, capsys):
        """'b' has 10.00 and 'G' costs 20.00. Expected: constraint error; credits unchanged; 'b' doesn't own 'G'."""
        state = self.shop(buyer_credit=10.0)
        BuyGameTransaction.from_line(buy_line("G", "s", "b", 20)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out
        assert credits(state) == {"b": 10.0, "s": 0.0} and state.owned_games == []

    def test_exact_credit_allowed(self, logger, capsys):
        """'b' has exactly 20.00 and 'G' costs 20.00. Expected: accepted; b = 0.00."""
        state = self.shop(buyer_credit=20.0)
        BuyGameTransaction.from_line(buy_line("G", "s", "b", 20)).apply(state, logger)
        assert capsys.readouterr().out == "" and state.find_account("b").credit == 0.0

    def test_game_not_for_sale_rejected(self, logger, capsys):
        """'b' buys 'Nope' from 's', but 's' isn't selling it ('game name must be an existing game'). Expected: constraint error; nothing changes."""
        state = self.shop()
        BuyGameTransaction.from_line(buy_line("Nope", "s", "b", 20)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out
        assert credits(state) == {"b": 50.0, "s": 0.0} and state.owned_games == []

    def test_already_owned_rejected(self, logger, capsys):
        """'b' already owns 'G' ('buyer must not already have a copy'). Expected: constraint error; credits unchanged; still one copy."""
        state = self.shop(owned=[("G", "b")])
        BuyGameTransaction.from_line(buy_line("G", "s", "b", 20)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out
        assert credits(state) == {"b": 50.0, "s": 0.0} and len(state.owned_games) == 1

    def test_seller_cannot_exceed_maximum_credit(self, logger, capsys):
        """'s' has 999990.00 and would receive 20.00. Expected: constraint error; nothing changes."""
        state = self.shop(seller_credit=999990.0)
        BuyGameTransaction.from_line(buy_line("G", "s", "b", 20)).apply(state, logger)
        assert CONSTRAINT_ERROR in capsys.readouterr().out
        assert credits(state) == {"b": 50.0, "s": 999990.0} and state.owned_games == []


# ---- Code table ----

class TestTransactionTypes:
    """Method under test: TRANSACTION_TYPES (code -> class table)."""

    def test_every_code_maps_to_its_class(self):
        """Look up codes 00-06. Expected: each maps to the matching Transaction class."""
        assert TRANSACTION_TYPES == {
            "00": EndOfSessionTransaction, "01": CreateUserTransaction,
            "02": DeleteUserTransaction, "03": SellGameTransaction,
            "04": BuyGameTransaction, "05": RefundTransaction, "06": AddCreditTransaction}
