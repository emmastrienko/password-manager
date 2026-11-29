"""Operator commands.

    python -m src.cli create-admin <login> "<full name>"
    python -m src.cli seed

`create-admin` reads the password interactively (or from stdin when piped); it is never
passed as an argument. `seed` loads demo data and refuses to run on staging or production.
"""

import argparse
import asyncio
import getpass
import sys

from src.auth.password_rules import find_issue, personal_inputs
from src.database import engine, session_factory
from src.seed import service as seed_service
from src.seed.data import DEMO_PASSWORD
from src.seed.exceptions import SeedNotAllowed
from src.users import service as users_service
from src.users.exceptions import LoginTaken


def _read_password() -> str:
    if not sys.stdin.isatty():
        return sys.stdin.readline().rstrip("\n")
    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        sys.exit("Passwords do not match")
    return password


async def _create_admin(login: str, full_name: str, password: str) -> None:
    async with session_factory() as session:
        try:
            user = await users_service.create_admin(session, login.lower(), full_name, password)
        except LoginTaken:
            sys.exit(f"Login '{login}' is already in use")
        print(f"Admin '{user.login}' created")  # noqa: T201
    await engine.dispose()


async def _seed() -> None:
    async with session_factory() as session:
        try:
            report = await seed_service.seed_demo_data(session)
        except SeedNotAllowed as error:
            sys.exit(str(error))
    await engine.dispose()
    print(f"Created {len(report.created)} demo users, skipped {len(report.skipped)} existing")  # noqa: T201
    print(  # noqa: T201
        f"Created {len(report.sources_created)} demo sources "
        f"with {report.credentials_created} passwords"
    )
    print(  # noqa: T201
        f"Created {len(report.clients_created)} demo clients, added {report.grants_added} grants"
    )
    print(f"Added {report.images_added} logos and photos")  # noqa: T201
    print(f"Password for every demo account: {DEMO_PASSWORD}")  # noqa: T201


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m src.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    create_admin = commands.add_parser("create-admin", help="Create an admin account")
    create_admin.add_argument("login")
    create_admin.add_argument("full_name")
    commands.add_parser("seed", help="Load demo data (local and testing only)")
    args = parser.parse_args()

    if args.command == "create-admin":
        password = _read_password()
        issue = find_issue(password, personal_inputs(args.login, args.full_name))
        if issue is not None:
            sys.exit(f"Password rejected ({issue}): use 12+ characters that are hard to guess")
        asyncio.run(_create_admin(args.login, args.full_name, password))
    elif args.command == "seed":
        asyncio.run(_seed())


if __name__ == "__main__":
    main()
