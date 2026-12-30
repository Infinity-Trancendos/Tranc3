"""
Infinity Auth — promote an account to administrator.

Registration always creates a ``user``, and only an admin can change roles, so
the first admin has to be made from the server itself. This is a command, not an
endpoint: whoever can run it already controls the database file.

    python bootstrap_admin.py <username>
    docker exec <infinity-auth container> python bootstrap_admin.py <username>

The new role applies from the account's next sign-in.
"""

from __future__ import annotations

import sys

from database import AuthDatabase


def promote(db: AuthDatabase, username: str) -> bool:
    """Give ``username`` the admin role. Returns False if there is no such account."""
    cursor = db.execute("UPDATE users SET role = ? WHERE username = ?", ("admin", username))
    db.commit()
    return cursor.rowcount == 1


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: python bootstrap_admin.py <username>", file=sys.stderr)
        return 2
    username = argv[0]
    if not promote(AuthDatabase(), username):
        print(f"No account named {username!r}. Register it first.", file=sys.stderr)
        return 1
    print(f"{username!r} is now an admin. Sign in again to get the new role.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
