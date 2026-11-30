"""Entry point for the Student Management System (GUI by default, --cli for terminal)."""

from __future__ import annotations

import argparse

from sms.cli import run_cli
from sms.gui import launch_gui
from sms.services import StudentManagementService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Student Management System — Manage student records, attendance, and results."
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Launch the interactive terminal CLI instead of the desktop GUI.",
    )
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Populate sample students, attendance, and results if the database is empty.",
    )
    parser.add_argument(
        "--db",
        default=None,
        help="Optional path to SQLite database file (defaults to student_management.db).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    service = StudentManagementService(db_path=args.db)
    if args.seed:
        service.seed_sample_data()

    if args.cli:
        run_cli(service)
    else:
        launch_gui(service)


if __name__ == "__main__":
    main()
