"""
builders.py - Helpers that build fixed-width lines and small SystemStates for the tests.

Keeping these in one place means every test writes lines in exactly the formats the
Back End reads, without repeating the padding rules in each test.
"""

from models import UserAccount, GameForSale, OwnedGame
from system_state import SystemState


# ---- Data file lines ----

def account_line(username, user_type, credit):
    """A 28-character line of the Current User Accounts File."""
    return f"{username:<15} {user_type} {credit:09.2f}"


def game_line(game_name, seller, price):
    """A 49-character line of the Available Games File."""
    return f"{game_name:<26} {seller:<15} {price:06.2f}"


def collection_line(game_name, owner):
    """A 42-character line of the Games Collection File."""
    return f"{game_name:<26} {owner:<15}"


def end_line(length):
    """The END line of a data file whose lines are 'length' characters."""
    return "END".ljust(length)


# ---- Daily transaction file lines ----

def user_transaction_line(code, username, user_type, credit):
    """A 00, 01, 02 or 06 line:  XX username(15) TT credit(9)."""
    return f"{code} {username:<15} {user_type} {credit:09.2f}"


def refund_line(buyer, seller, amount):
    """A 05 line:  05 buyer(15) seller(15) amount(9)."""
    return f"05 {buyer:<15} {seller:<15} {amount:09.2f}"


def sell_line(game_name, seller, price):
    """A 03 line:  03 game(26) seller(15) price(6)."""
    return f"03 {game_name:<26} {seller:<15} {price:06.2f}"


def buy_line(game_name, seller, buyer, price):
    """A 04 line:  04 game(26) seller(15) buyer(15) price(6)."""
    return f"04 {game_name:<26} {seller:<15} {buyer:<15} {price:06.2f}"


# ---- Files and states ----

def write_lines(path, lines):
    """Write 'lines' to the file at 'path', one per line, and return the path as a string."""
    path.write_text("".join(line + "\n" for line in lines))
    return str(path)


def make_state(accounts=(), games=(), owned=()):
    """Build a SystemState from tuples:
    accounts = (username, type, credit), games = (name, seller, price), owned = (name, owner)."""
    return SystemState([UserAccount(*a) for a in accounts],
                       [GameForSale(*g) for g in games],
                       [OwnedGame(*o) for o in owned])
