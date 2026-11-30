"""
test_system_state.py - Statement-coverage unit tests for system_state.py.
"""

from builders import make_state


class TestSystemStateInit:
    """Method under test: SystemState.__init__."""

    def test_builds_dict_and_lists(self):
        """Two accounts, one game, one owned game. Expected: accounts keyed by username, lists kept in order."""
        state = make_state(accounts=[("a", "AA", 1.0), ("b", "FS", 2.0)],
                           games=[("G", "a", 5.0)], owned=[("H", "b")])
        assert list(state.accounts) == ["a", "b"]
        assert [g.game_name for g in state.games_for_sale] == ["G"]
        assert [o.game_name for o in state.owned_games] == ["H"]


class TestFindAccount:
    """Method under test: SystemState.find_account."""

    def test_existing_user(self):
        """Look up 'a', which exists. Expected: its UserAccount."""
        assert make_state(accounts=[("a", "AA", 1.0)]).find_account("a").username == "a"

    def test_missing_user(self):
        """Look up 'ghost', which doesn't exist. Expected: None."""
        assert make_state().find_account("ghost") is None


class TestAddAccount:
    """Method under test: SystemState.add_account."""

    def test_adds_account(self):
        """Add 'new' as FS with 10.00. Expected: find_account('new') returns it with those values."""
        state = make_state()
        state.add_account("new", "FS", 10.0)
        account = state.find_account("new")
        assert (account.user_type, account.credit) == ("FS", 10.0)


class TestRemoveAccount:
    """Method under test: SystemState.remove_account."""

    def test_removes_account_and_its_games_for_sale(self):
        """Delete 'a', who sells 'G1'; 'b' sells 'G2'. Expected: 'a' gone, only 'G2' still for sale."""
        state = make_state(accounts=[("a", "FS", 1.0), ("b", "FS", 1.0)],
                           games=[("G1", "a", 5.0), ("G2", "b", 5.0)])
        state.remove_account("a")
        assert state.find_account("a") is None
        assert [g.game_name for g in state.games_for_sale] == ["G2"]

    def test_keeps_deleted_users_owned_games(self):
        """Delete 'a', who owns 'H'. Expected: the collection still lists 'H' (team decision: purchase history is kept)."""
        state = make_state(accounts=[("a", "FS", 1.0)], owned=[("H", "a")])
        state.remove_account("a")
        assert [(o.game_name, o.owner_username) for o in state.owned_games] == [("H", "a")]


class TestAddGameForSale:
    """Method under test: SystemState.add_game_for_sale."""

    def test_appends_game(self):
        """Add 'G' sold by 'a' at 5.00. Expected: 'G' is the last game for sale."""
        state = make_state(games=[("F", "b", 1.0)])
        state.add_game_for_sale("G", "a", 5.0)
        last = state.games_for_sale[-1]
        assert (last.game_name, last.seller_username, last.price) == ("G", "a", 5.0)


class TestAddOwnedGame:
    """Method under test: SystemState.add_owned_game."""

    def test_appends_owned_game(self):
        """Record that 'b' owns 'G'. Expected: ('G', 'b') added to the collection."""
        state = make_state()
        state.add_owned_game("G", "b")
        assert [(o.game_name, o.owner_username) for o in state.owned_games] == [("G", "b")]


class TestFindGameForSale:
    """Method under test: SystemState.find_game_for_sale (added in the Phase 5 fix)."""

    def test_game_found_after_skipping_others(self):
        """Look up 'G2' in ['G1', 'G2']. Expected: the 'G2' game (loop passes 'G1' first)."""
        state = make_state(games=[("G1", "a", 1.0), ("G2", "b", 2.0)])
        assert state.find_game_for_sale("G2").seller_username == "b"

    def test_game_not_found(self):
        """Look up 'Nope' in ['G1']. Expected: None (loop ends without a match)."""
        assert make_state(games=[("G1", "a", 1.0)]).find_game_for_sale("Nope") is None


class TestOwnsGame:
    """Method under test: SystemState.owns_game (added in the Phase 5 fix)."""

    def test_owner_has_game(self):
        """'b' owns 'G'. Expected: True."""
        assert make_state(owned=[("G", "b")]).owns_game("b", "G") is True

    def test_other_owner_or_other_game(self):
        """'c' owns 'G' and 'b' owns 'H'; ask whether 'b' owns 'G'. Expected: False."""
        assert make_state(owned=[("G", "c"), ("H", "b")]).owns_game("b", "G") is False
