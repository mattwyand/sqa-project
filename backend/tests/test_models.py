"""
test_models.py - Statement-coverage unit tests for models.py.
"""

from models import UserAccount, GameForSale, OwnedGame


class TestUserAccountInit:
    """Method under test: UserAccount.__init__."""

    def test_stores_fields(self):
        """UserAccount('admin', 'AA', 100.0). Expected: all three fields stored."""
        account = UserAccount("admin", "AA", 100.0)
        assert (account.username, account.user_type, account.credit) == ("admin", "AA", 100.0)


class TestGameForSaleInit:
    """Method under test: GameForSale.__init__."""

    def test_stores_fields(self):
        """GameForSale('Celeste', 'seller', 20.0). Expected: all three fields stored."""
        game = GameForSale("Celeste", "seller", 20.0)
        assert (game.game_name, game.seller_username, game.price) == ("Celeste", "seller", 20.0)


class TestOwnedGameInit:
    """Method under test: OwnedGame.__init__."""

    def test_stores_fields(self):
        """OwnedGame('Celeste', 'buyer'). Expected: both fields stored."""
        owned = OwnedGame("Celeste", "buyer")
        assert (owned.game_name, owned.owner_username) == ("Celeste", "buyer")
