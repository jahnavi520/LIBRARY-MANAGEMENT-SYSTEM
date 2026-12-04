import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.engine import LibraryEngine
from src.cli.menu import LibraryCLI
from src.validators import ValidationError
from src.exporter import MultiFormatExporter
from seed_data import seed_database


def run_library_menu(engine, cli):
    """Run the compact console menu shown by the main application entry point."""
    while True:
        warnings = engine.get_threshold_warnings()
        stock_warnings = [w for w in warnings if w["category"] == "Zero Stock"]
        if stock_warnings:
            print("[Threshold Warning Indicators]")
            for warning in stock_warnings:
                book = next(
                    (book for book in engine.books.values()
                     if f"ID: {book.id})" in warning["message"]),
                    None,
                )
                if book:
                    print(
                        f"  ! STOCK DEPLETED: '{book.title}' ({book.id}) "
                        "has 0 available copies."
                    )
            print()

        print("Main Menu:")
        print("  [1] Add Book")
        print("  [2] Register Member")
        print("  [3] Issue Book")
        print("  [4] Return Book")
        print("  [5] Search & View Books")
        print("  [6] Executive Summary & Export Reports")
        print("  [7] Bulk Import Books (CSV)")
        print("  [8] View All Issue/Return Records")
        print("  [0] Save & Exit")

        choice = input("\nSelect an option [0-8]: ").strip()
        if choice == "1":
            cli.action_add_book()
        elif choice == "2":
            cli.action_register_member()
        elif choice == "3":
            issue_book_from_prompt(engine)
        elif choice == "4":
            return_book_from_prompt(engine)
        elif choice == "5":
            cli.action_search_books()
        elif choice == "6":
            cli.view_executive_summary()
        elif choice == "7":
            cli.action_import_books()
        elif choice == "8":
            cli.view_loans_table(None, "All Issue/Return Records")
        elif choice == "0":
            print("All changes are saved. Goodbye!")
            return
        else:
            print("Invalid option. Please select a number from 0 to 8.")


def issue_book_from_prompt(engine):
    print("\n--- Issue Book to Member ---")
    book_id = input("Book ID: ").strip().upper()
    if book_id not in engine.books:
        print(f"[Validation Error] Book '{book_id}' does not exist.")
        return

    member_id = input("Member ID: ").strip().upper()
    if member_id not in engine.members:
        print(f"[Validation Error] Member '{member_id}' does not exist.")
        return

    while True:
        raw_days = input("Loan Duration in Days (1-60, default 14): ").strip()
        if not raw_days:
            loan_days = 14
            break
        try:
            loan_days = int(raw_days)
        except ValueError:
            print("[Validation Error] Loan Days must be a whole number. Please try again.")
            continue
        if not 1 <= loan_days <= 60:
            print(
                f"[Validation Error] Loan Days must be 1-60 (got {loan_days}). "
                "Please try again."
            )
            continue
        break

    notes = input("Notes (optional): ").strip()
    try:
        issue = engine.issue_book(
            book_id=book_id,
            member_id=member_id,
            custom_due_days=loan_days,
            notes=notes,
        )
    except ValidationError as error:
        print(f"[Validation Error] {error}")
        return

    print(
        f"Issued {book_id} to {member_id} | Transaction ID: {issue.id} "
        f"| Due Date: {issue.due_date}"
    )


def return_book_from_prompt(engine):
    print("\n--- Process Book Return ---")
    active_issues = [
        issue for issue in engine.issues.values()
        if issue.status in ("Active", "Overdue") and not issue.return_date
    ]
    if active_issues:
        headers = ("Txn ID", "Book", "Member", "Issued", "Due Date")
        rows = [
            (
                issue.id,
                issue.book_id,
                issue.member_id,
                issue.issue_date,
                issue.due_date,
            )
            for issue in active_issues
        ]
        widths = tuple(
            max(len(header), *(len(row[index]) for row in rows))
            for index, header in enumerate(headers)
        )
        border = "+" + "+".join("-" * (width + 2) for width in widths) + "+"
        print(border)
        print("|" + "|".join(
            f" {header:<{width}} " for header, width in zip(headers, widths)
        ) + "|")
        print(border)
        for values in rows:
            print("|" + "|".join(
                f" {value:<{width}} " for value, width in zip(values, widths)
            ) + "|")
        print(border)
    else:
        print("No books are currently on loan.")

    issue_id = input("Enter Transaction ID to return: ").strip().upper()
    if issue_id not in engine.issues:
        print(f"[Validation Error] Transaction '{issue_id}' not found.")
        return

    return_date = input("Return Date YYYY-MM-DD (blank for today): ").strip() or None
    try:
        issue, fine = engine.return_book(
            issue_id=issue_id,
            return_date_str=return_date,
            pay_fine_now=False,
        )
    except ValidationError as error:
        print(f"[Validation Error] {error}")
        return

    print(
        f"Returned {issue.id} ({issue.book_id}) on {issue.return_date}. "
        f"Overdue Fine Assessed: INR {fine:.2f}"
    )


def main():
    parser = argparse.ArgumentParser(
        description="CampusSolve: Library Record Application (Campus & Administration)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py            # Launch Desktop Graphical User Interface (Tkinter)
  python main.py --cli      # Launch interactive Terminal User Interface (CLI)
  python main.py --gui      # Launch Desktop Graphical User Interface (Tkinter)
  python main.py --seed     # Reset/Seed 40+ realistic records (books, members, issues)
  python main.py --export   # Generate Markdown, CSV, and Audit text reports
  python main.py --test     # Run comprehensive unit test suite
        """,
    )

    parser.add_argument("--gui", action="store_true", help="Launch Graphical User Interface (Tkinter)")
    parser.add_argument("--cli", action="store_true", help="Force Terminal Console Interface")
    parser.add_argument("--seed", action="store_true", help="Seed/Reset database with sample records")
    parser.add_argument("--export", action="store_true", help="Export Markdown and CSV reports immediately")
    parser.add_argument("--test", action="store_true", help="Run full test suite")

    args = parser.parse_args()

    engine = LibraryEngine()

    if args.seed:
        print("Seeding database with sample records...")
        seed_database(engine)
        print("Done! Database ready.")
        return

    if args.export:
        exporter = MultiFormatExporter(engine)
        paths = exporter.export_all()
        print("Successfully exported reports:")
        for k, p in paths.items():
            print(f"  • {k.upper():<10}: {p}")
        return

    if args.test:
        from tests import run_all_tests
        success = run_all_tests()
        sys.exit(0 if success else 1)

    if args.gui or not args.cli:
        try:
            from src.gui.app_gui import run_gui_app
            run_gui_app(engine)
        except (ImportError, RuntimeError, OSError) as e:
            print(f"Failed to start GUI: {e}")
            print("Falling back to Terminal CLI...")
            cli = LibraryCLI(engine)
            run_library_menu(engine, cli)
    else:
        cli = LibraryCLI(engine)
        run_library_menu(engine, cli)


if __name__ == "__main__":
    main()
