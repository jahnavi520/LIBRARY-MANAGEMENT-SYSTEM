import sys
from datetime import datetime, date
from pathlib import Path
from typing import Optional

from src.engine import LibraryEngine
from src.search import SearchService
from src.analytics import AnalyticsEngine
from src.bulk_importer import BulkImporter
from src.exporter import MultiFormatExporter
from src.config import BOOK_CATEGORIES, MEMBERSHIP_TIERS, SAMPLES_DIR
from src.validators import (
    validate_isbn,
    validate_email,
    validate_phone,
    validate_date_str,
    validate_id,
    validate_non_empty,
    validate_positive_int,
    validate_year,
    ValidationError,
)
from src.cli.ui_helpers import (
    Colors,
    colorize,
    clear_screen,
    print_header,
    print_section,
    print_success,
    print_error,
    print_warning,
    print_info,
    prompt_str,
    prompt_int,
    prompt_choice,
    prompt_confirm,
    print_paginated_table,
)


class LibraryCLI:
    """Interactive command-line interface for CampusSolve Library Record Application."""

    def __init__(self, engine: LibraryEngine):
        self.engine = engine
        self.search = SearchService(engine)
        self.analytics = AnalyticsEngine(engine)
        self.importer = BulkImporter(engine)
        self.exporter = MultiFormatExporter(engine)

    def run(self) -> None:
        """Main menu loop."""
        while True:
            try:
                self.show_main_menu()
                choice = input(colorize("\nSelect an option (0-8): ", Colors.BOLD + Colors.WHITE)).strip()

                if choice == "1":
                    self.menu_books()
                elif choice == "2":
                    self.menu_members()
                elif choice == "3":
                    self.menu_circulation()
                elif choice == "4":
                    self.view_executive_summary()
                elif choice == "5":
                    self.view_threshold_warnings()
                elif choice == "6":
                    self.menu_data_import_export()
                elif choice == "7":
                    self.seed_sample_data_dialog()
                elif choice == "8":
                    self.launch_gui()
                elif choice in ["0", "exit", "quit", "q"]:
                    print_header("Goodbye", "Thank you for using CampusSolve Library Application!")
                    sys.exit(0)
                else:
                    print_error("Invalid selection. Please choose an option from the menu.")
                    input(colorize("\nPress Enter to continue...", Colors.GRAY))
            except (KeyboardInterrupt, EOFError):
                print("\n\nExiting application. Goodbye!")
                break
            except Exception as e:
                print_error(f"Unexpected error: {e}")
                input(colorize("\nPress Enter to return to menu...", Colors.GRAY))

    def show_main_menu(self) -> None:
        clear_screen()
        print_header(
            "CampusSolve Library Record System",
            "Zero-Dependency • Robust Defensive Validation • Local JSON/CSV Persistence"
        )

        total_books = len(self.engine.books)
        total_members = len(self.engine.members)
        active_loans = sum(1 for i in self.engine.issues.values() if i.status in ["Active", "Overdue"])
        warnings = self.engine.get_threshold_warnings()
        crit_count = sum(1 for w in warnings if w["level"] == "CRITICAL")

        ribbon = (
            f" 📚 Titles: {colorize(str(total_books), Colors.BOLD)} | "
            f"👥 Members: {colorize(str(total_members), Colors.BOLD)} | "
            f"🔄 Active Loans: {colorize(str(active_loans), Colors.BOLD)}"
        )
        if crit_count > 0:
            ribbon += f" | {colorize(f'⚠ {crit_count} Alerts', Colors.BOLD + Colors.RED)}"
        print(ribbon + "\n" + colorize("─" * 76, Colors.GRAY))

        print(f" {colorize('[1]', Colors.CYAN)} 📖 Book Catalog Management     {colorize('(Add, Search, Edit, Delete Books)', Colors.GRAY)}")
        print(f" {colorize('[2]', Colors.CYAN)} 👤 Member Directory            {colorize('(Register, Search, Update, Pay Fines)', Colors.GRAY)}")
        print(f" {colorize('[3]', Colors.CYAN)} 🔄 Circulation & Desk Ops       {colorize('(Issue, Return, Renew, Overdue Tracker)', Colors.GRAY)}")
        print(f" {colorize('[4]', Colors.CYAN)} 📊 Executive Summary & Analytics{colorize('(KPIs, Aggregations, Bar Charts)', Colors.GRAY)}")
        print(f" {colorize('[5]', Colors.CYAN)} ⚠  Threshold & Warning Monitor  {colorize('(Overdue Alerts, Stock Depletion)', Colors.GRAY)}")
        print(f" {colorize('[6]', Colors.CYAN)} 📁 Data Tools & CSV Importer    {colorize('(Bulk CSV Ingestion, Markdown Exports)', Colors.GRAY)}")
        print(f" {colorize('[7]', Colors.CYAN)} 🧪 Seed Sample Dataset          {colorize('(Load 40+ Pre-validated Demo Records)', Colors.GRAY)}")
        print(f" {colorize('[8]', Colors.CYAN)} 🖥  Launch Graphical UI (Tkinter){colorize('(Open Windowed Desktop Interface)', Colors.GRAY)}")
        print(f" {colorize('[0]', Colors.RED)} 🚪 Exit Application")

    # ------------------ 1. BOOKS MANAGEMENT ------------------ #

    def menu_books(self) -> None:
        while True:
            clear_screen()
            print_header("Book Catalog Management", "Maintain books collection with strict format validation")
            print(f" {colorize('[1]', Colors.CYAN)} View All Books (Paginated Table)")
            print(f" {colorize('[2]', Colors.CYAN)} Add New Book (With Defensive Validation)")
            print(f" {colorize('[3]', Colors.CYAN)} Search & Filter Books (Keyword, Category, Availability)")
            print(f" {colorize('[4]', Colors.CYAN)} Update Existing Book (Copies, Title, Details)")
            print(f" {colorize('[5]', Colors.CYAN)} Delete Book from Catalog")
            print(f" {colorize('[0]', Colors.YELLOW)} Back to Main Menu")

            choice = input(colorize("\nSelect option: ", Colors.BOLD)).strip()
            if choice == "1":
                self.view_books_table(list(self.engine.books.values()), "All Catalog Books")
            elif choice == "2":
                self.action_add_book()
            elif choice == "3":
                self.action_search_books()
            elif choice == "4":
                self.action_update_book()
            elif choice == "5":
                self.action_delete_book()
            elif choice in ["0", "b", "back"]:
                break
            else:
                print_error("Invalid selection.")
                input("\nPress Enter to continue...")

    def view_books_table(self, books, title="Book List") -> None:
        headers = ["ID", "ISBN", "Title", "Author", "Category", "Copies", "Avail", "Year"]
        rows = [
            [
                b.id,
                b.isbn,
                b.title[:26],
                b.author[:18],
                b.category[:16],
                str(b.total_copies),
                colorize(str(b.available_copies), Colors.GREEN if b.available_copies > 0 else Colors.RED),
                str(b.publication_year),
            ]
            for b in books
        ]
        print_paginated_table(headers, rows, page_size=10, title=title)
        input(colorize("\nPress Enter to return...", Colors.GRAY))

    def action_add_book(self) -> None:
        print_section("Record New Book Entry")
        print_info("All inputs are validated in real time against domain constraints.")

        b_id = prompt_str("Enter Book ID (e.g. BK-101)", validator=lambda s: validate_id(s, "Book ID"))
        isbn = prompt_str("Enter ISBN-10 or ISBN-13 (e.g. 978-0134685991)", validator=validate_isbn)
        title = prompt_str("Enter Book Title", validator=lambda s: validate_non_empty(s, "Book Title", 2))
        author = prompt_str("Enter Author Name", validator=lambda s: validate_non_empty(s, "Author", 2))
        category = prompt_choice("Select Category:", BOOK_CATEGORIES, default_idx=1)
        copies = prompt_int("Enter Total Copies (1-5000)", min_val=1, max_val=5000, default=3)
        publisher = prompt_str("Enter Publisher", default="Campus Academic Press")
        year = prompt_int("Enter Publication Year", min_val=1500, max_val=date.today().year + 1, default=date.today().year)

        try:
            book = self.engine.add_book(
                book_id=b_id,
                isbn=isbn,
                title=title,
                author=author,
                category=category,
                total_copies=copies,
                publisher=publisher,
                publication_year=year,
            )
            print_success(f"Book '{book.title}' (ID: {book.id}) added successfully and saved to storage!")
        except ValidationError as e:
            print_error(f"Failed to add book: {e}")

        input(colorize("\nPress Enter to continue...", Colors.GRAY))

    def action_search_books(self) -> None:
        print_section("Search & Filter Book Catalog")
        kw = prompt_str("Search keyword (leave blank to skip)", allow_empty=True)
        use_cat = prompt_confirm("Filter by category?", default=False)
        category = prompt_choice("Select category to filter:", BOOK_CATEGORIES) if use_cat else None
        avail_only = prompt_confirm("Show available copies only?", default=False)

        results = self.search.search_books(keyword=kw, category=category, only_available=avail_only)
        self.view_books_table(results, f"Search Results ({len(results)} matches)")

    def action_update_book(self) -> None:
        print_section("Update Book Details")
        b_id = prompt_str("Enter Book ID to update").upper()
        if b_id not in self.engine.books:
            print_error(f"Book with ID '{b_id}' not found.")
            input("\nPress Enter to return...")
            return

        book = self.engine.books[b_id]
        print_info(f"Current Title: '{book.title}' | Copies: {book.total_copies} (Available: {book.available_copies})")

        new_title = prompt_str(f"New Title (leave blank to keep current)", default=book.title)
        new_author = prompt_str(f"New Author (leave blank to keep current)", default=book.author)
        new_copies = prompt_int(f"Total Copies", min_val=1, max_val=5000, default=book.total_copies)

        try:
            self.engine.update_book(b_id, title=new_title, author=new_author, total_copies=new_copies)
            print_success(f"Book '{b_id}' updated successfully!")
        except ValidationError as e:
            print_error(f"Update failed: {e}")
        input("\nPress Enter to continue...")

    def action_delete_book(self) -> None:
        print_section("Delete Book")
        b_id = prompt_str("Enter Book ID to delete").upper()
        if b_id not in self.engine.books:
            print_error(f"Book with ID '{b_id}' not found.")
            input("\nPress Enter to return...")
            return

        book = self.engine.books[b_id]
        if prompt_confirm(f"Are you sure you want to permanently delete '{book.title}' (ID: {book.id})?", default=False):
            try:
                self.engine.delete_book(b_id)
                print_success(f"Book '{book.title}' deleted from catalog.")
            except ValidationError as e:
                print_error(f"Delete blocked: {e}")
        else:
            print_info("Deletion cancelled.")
        input("\nPress Enter to continue...")

    # ------------------ 2. MEMBER DIRECTORY ------------------ #

    def menu_members(self) -> None:
        while True:
            clear_screen()
            print_header("Member Directory", "Maintain student, faculty, and staff membership records")
            print(f" {colorize('[1]', Colors.CYAN)} View All Members (Paginated Table)")
            print(f" {colorize('[2]', Colors.CYAN)} Register New Member (With Strict Validation)")
            print(f" {colorize('[3]', Colors.CYAN)} Search Members (By Name, ID, Email, Tier)")
            print(f" {colorize('[4]', Colors.CYAN)} Update Member Status / Tier")
            print(f" {colorize('[5]', Colors.CYAN)} Settle / Pay Member Outstanding Fines")
            print(f" {colorize('[0]', Colors.YELLOW)} Back to Main Menu")

            choice = input(colorize("\nSelect option: ", Colors.BOLD)).strip()
            if choice == "1":
                self.view_members_table(list(self.engine.members.values()), "All Registered Members")
            elif choice == "2":
                self.action_register_member()
            elif choice == "3":
                self.action_search_members()
            elif choice == "4":
                self.action_update_member()
            elif choice == "5":
                self.action_pay_fines()
            elif choice in ["0", "b", "back"]:
                break
            else:
                print_error("Invalid selection.")
                input("\nPress Enter to continue...")

    def view_members_table(self, members, title="Members List") -> None:
        headers = ["Member ID", "Name", "Tier", "Status", "Email", "Phone", "Fines Due ($)"]
        rows = [
            [
                m.id,
                m.name[:20],
                m.tier,
                colorize(m.status, Colors.GREEN if m.status == "Active" else Colors.RED),
                m.email[:24],
                m.phone,
                colorize(f"${m.total_fines_due:.2f}", Colors.RED if m.total_fines_due > 0 else Colors.GREEN),
            ]
            for m in members
        ]
        print_paginated_table(headers, rows, page_size=10, title=title)
        input(colorize("\nPress Enter to return...", Colors.GRAY))

    def action_register_member(self) -> None:
        print_section("Register New Member")
        m_id = prompt_str("Enter Member ID (e.g. MEM-201)", validator=lambda s: validate_id(s, "Member ID"))
        name = prompt_str("Enter Full Name", validator=lambda s: validate_non_empty(s, "Member Name", 2))
        email = prompt_str("Enter University/Official Email", validator=validate_email)
        phone = prompt_str("Enter Contact Phone (+1-555-0199)", validator=validate_phone)
        tier = prompt_choice("Select Membership Tier:", MEMBERSHIP_TIERS, default_idx=1)

        try:
            member = self.engine.add_member(
                member_id=m_id,
                name=name,
                email=email,
                phone=phone,
                tier=tier,
            )
            print_success(f"Member '{member.name}' ({member.id}) registered successfully!")
        except ValidationError as e:
            print_error(f"Registration failed: {e}")
        input("\nPress Enter to continue...")

    def action_search_members(self) -> None:
        print_section("Search Member Directory")
        kw = prompt_str("Search keyword (ID, name, email, phone) - leave blank to skip", allow_empty=True)
        tier_filter = prompt_confirm("Filter by membership tier?", default=False)
        tier = prompt_choice("Select tier:", MEMBERSHIP_TIERS) if tier_filter else None
        status_filter = prompt_confirm("Filter by status (Active/Suspended)?", default=False)
        status = prompt_choice("Select status:", ["Active", "Suspended", "Inactive"]) if status_filter else None

        results = self.search.search_members(keyword=kw, tier=tier, status=status)
        self.view_members_table(results, f"Search Results ({len(results)} matches)")

    def action_update_member(self) -> None:
        print_section("Update Member")
        m_id = prompt_str("Enter Member ID").upper()
        if m_id not in self.engine.members:
            print_error(f"Member '{m_id}' not found.")
            input("\nPress Enter to return...")
            return

        member = self.engine.members[m_id]
        print_info(f"Current Member: {member.name} | Tier: {member.tier} | Status: {member.status}")
        new_name = prompt_str("New Name", default=member.name)
        new_phone = prompt_str("New Phone", default=member.phone, validator=validate_phone)
        new_status = prompt_choice("Status:", ["Active", "Suspended", "Inactive"], default_idx=1 if member.status == "Active" else 2)

        try:
            self.engine.update_member(m_id, name=new_name, phone=new_phone, status=new_status)
            print_success(f"Member '{m_id}' updated successfully!")
        except ValidationError as e:
            print_error(f"Update failed: {e}")
        input("\nPress Enter to continue...")

    def action_pay_fines(self) -> None:
        print_section("Settle Member Fines")
        m_id = prompt_str("Enter Member ID").upper()
        if m_id not in self.engine.members:
            print_error(f"Member '{m_id}' not found.")
            input("\nPress Enter to return...")
            return

        member = self.engine.members[m_id]
        if member.total_fines_due <= 0:
            print_info(f"Member '{member.name}' has zero outstanding fines.")
            input("\nPress Enter to continue...")
            return

        print_warning(f"Member '{member.name}' has ${member.total_fines_due:.2f} outstanding fines due.")
        amount = prompt_int("Enter payment amount ($)", min_val=1, max_val=int(member.total_fines_due) + 1, default=int(member.total_fines_due))

        try:
            updated_m, paid = self.engine.pay_fine(m_id, float(amount))
            print_success(f"Received payment of ${paid:.2f}. Remaining balance: ${updated_m.total_fines_due:.2f}")
        except ValidationError as e:
            print_error(f"Payment error: {e}")
        input("\nPress Enter to continue...")

    # ------------------ 3. CIRCULATION DESK ------------------ #

    def menu_circulation(self) -> None:
        while True:
            clear_screen()
            print_header("Circulation Desk & Transactions", "Book issues, returns, extensions, and overdue tracking")
            print(f" {colorize('[1]', Colors.CYAN)} Issue a Book (With Quota, Eligibility & Stock Checks)")
            print(f" {colorize('[2]', Colors.CYAN)} Return a Book (Automated Overdue & Fine Computation)")
            print(f" {colorize('[3]', Colors.CYAN)} Renew / Extend an Active Loan")
            print(f" {colorize('[4]', Colors.CYAN)} View All Active Loans")
            print(f" {colorize('[5]', Colors.CYAN)} View Overdue Loans & Accrued Fines")
            print(f" {colorize('[6]', Colors.CYAN)} View Full Transaction History")
            print(f" {colorize('[0]', Colors.YELLOW)} Back to Main Menu")

            choice = input(colorize("\nSelect option: ", Colors.BOLD)).strip()
            if choice == "1":
                self.action_issue_book()
            elif choice == "2":
                self.action_return_book()
            elif choice == "3":
                self.action_renew_loan()
            elif choice == "4":
                self.view_loans_table("Active", "Active Circulation Loans")
            elif choice == "5":
                self.view_loans_table("Overdue", "Overdue Circulation Loans")
            elif choice == "6":
                self.view_loans_table(None, "All Transaction History")
            elif choice in ["0", "b", "back"]:
                break
            else:
                print_error("Invalid selection.")
                input("\nPress Enter to continue...")

    def view_loans_table(self, status_filter: Optional[str], title: str) -> None:
        issues = self.search.search_issues(status=status_filter)
        headers = ["Issue ID", "Book Title", "Member Name", "Issue Date", "Due Date", "Status", "Fine ($)"]
        rows = []
        for iss in issues:
            b_title = self.engine.books[iss.book_id].title if iss.book_id in self.engine.books else iss.book_id
            m_name = self.engine.members[iss.member_id].name if iss.member_id in self.engine.members else iss.member_id
            st_color = Colors.GREEN if iss.status == "Returned" else (Colors.YELLOW if iss.status == "Active" else Colors.RED)
            rows.append([
                iss.id,
                b_title[:24],
                m_name[:18],
                iss.issue_date,
                iss.due_date,
                colorize(iss.status, st_color),
                f"${iss.fine_amount:.2f}",
            ])
        print_paginated_table(headers, rows, page_size=10, title=title)
        input(colorize("\nPress Enter to return...", Colors.GRAY))

    def action_issue_book(self) -> None:
        print_section("Issue Book to Member")
        b_id = prompt_str("Enter Book ID (e.g. BK-101)").upper()
        if b_id not in self.engine.books:
            print_error(f"Book '{b_id}' does not exist.")
            input("\nPress Enter to return...")
            return

        book = self.engine.books[b_id]
        print_info(f"Book: '{book.title}' | Copies Available: {book.available_copies}/{book.total_copies}")

        m_id = prompt_str("Enter Member ID (e.g. MEM-101)").upper()
        if m_id not in self.engine.members:
            print_error(f"Member '{m_id}' does not exist.")
            input("\nPress Enter to return...")
            return

        member = self.engine.members[m_id]

        print_info(f"Borrower: {member.name} ({member.tier}) | Status: {member.status}")

        notes = prompt_str("Optional transaction notes", allow_empty=True)

        try:
            issue = self.engine.issue_book(book_id=b_id, member_id=m_id, notes=notes)
            print_success(
                f"Successfully issued '{book.title}' to {member.name}!\n"
                f"   • Issue ID: {issue.id}\n"
                f"   • Due Date: {issue.due_date}\n"
                f"   • Remaining Available Copies: {book.available_copies}"
            )
        except ValidationError as e:
            print_error(f"Cannot issue book: {e}")

        input(colorize("\nPress Enter to continue...", Colors.GRAY))

    def action_return_book(self) -> None:
        print_section("Process Book Return")
        issue_id = prompt_str("Enter Issue ID to return (e.g. ISS-0001)").upper()
        if issue_id not in self.engine.issues:
            print_error(f"Issue record '{issue_id}' not found.")
            input("\nPress Enter to return...")
            return

        issue = self.engine.issues[issue_id]
        if issue.status == "Returned":
            print_warning(f"This record was already marked returned on {issue.return_date}.")
            input("\nPress Enter to return...")
            return

        book = self.engine.books.get(issue.book_id)
        member = self.engine.members.get(issue.member_id)
        b_title = book.title if book else issue.book_id
        m_name = member.name if member else issue.member_id

        print_info(f"Returning: '{b_title}' borrowed by {m_name}")
        print_info(f"Issue Date: {issue.issue_date} | Due Date: {issue.due_date}")

        use_custom_date = prompt_confirm("Use custom return date? (Useful for demoing overdue calculations)", default=False)
        r_date_str = None
        if use_custom_date:
            r_date_str = prompt_str("Enter Return Date (YYYY-MM-DD)", validator=lambda d: validate_date_str(d, "Return Date"))

        pay_now = prompt_confirm("Pay any overdue fines immediately?", default=True)

        try:
            returned_iss, fine = self.engine.return_book(
                issue_id=issue_id,
                return_date_str=r_date_str,
                pay_fine_now=pay_now,
            )
            print_success(
                f"Book returned successfully!\n"
                f"   • Return Date: {returned_iss.return_date}\n"
                f"   • Overdue Fine Incurred: ${fine:.2f}\n"
                f"   • Payment Status: {'Paid in Full' if returned_iss.fine_paid else 'Accrued to Member Account'}"
            )
        except ValidationError as e:
            print_error(f"Return error: {e}")

        input(colorize("\nPress Enter to continue...", Colors.GRAY))

    def action_renew_loan(self) -> None:
        print_section("Renew / Extend Loan Period")
        issue_id = prompt_str("Enter Issue ID to extend").upper()
        if issue_id not in self.engine.issues:
            print_error(f"Issue record '{issue_id}' not found.")
            input("\nPress Enter to return...")
            return

        extra_days = prompt_int("Days to extend loan", min_val=1, max_val=30, default=14)
        try:
            updated = self.engine.renew_loan(issue_id, extra_days=extra_days)
            print_success(f"Loan extended! New Due Date: {updated.due_date}")
        except ValidationError as e:
            print_error(f"Renewal failed: {e}")

        input(colorize("\nPress Enter to continue...", Colors.GRAY))

    # ------------------ 4. EXECUTIVE SUMMARY ------------------ #

    def view_executive_summary(self) -> None:
        clear_screen()
        print_header("Executive Summary & Analytics", "Aggregated intelligence, KPIs, circulation metrics & trends")
        summary = self.analytics.generate_executive_summary()

        print_section("1. Catalog & Inventory KPIs")
        print(f"  • Total Distinct Titles  : {colorize(str(summary['catalog']['total_titles']), Colors.BOLD)}")
        print(f"  • Total Book Inventory   : {summary['catalog']['total_copies']} copies")
        print(f"  • Available On Shelf     : {colorize(str(summary['catalog']['available_copies']), Colors.GREEN)}")
        print(f"  • Currently Circulating  : {colorize(str(summary['catalog']['borrowed_copies']), Colors.YELLOW)}")
        print(f"  • Catalog Utilization    : {colorize(str(summary['catalog']['utilization_rate_pct']) + '%', Colors.CYAN)}")

        print_section("2. Membership & Borrowers Overview")
        print(f"  • Registered Members     : {summary['members']['total_members']}")
        print(f"  • Active Status Members  : {colorize(str(summary['members']['active_members']), Colors.GREEN)}")
        print(f"  • Suspended Accounts     : {colorize(str(summary['members']['suspended_members']), Colors.RED)}")
        print(f"  • Accounts with Fines    : {summary['members']['members_with_fines']}")
        print(f"  • Outstanding Fine Debt  : {colorize('$' + str(summary['members']['total_unpaid_fines']), Colors.RED)}")

        print_section("3. Circulation Velocity & Financials")
        print(f"  • Total Transactions     : {summary['circulation']['total_transactions']}")
        print(f"  • Active Loans           : {summary['circulation']['active_loans']}")
        print(f"  • Overdue Loans          : {colorize(str(summary['circulation']['overdue_loans']), Colors.RED)}")
        print(f"  • Overdue Rate           : {summary['circulation']['overdue_rate_pct']}%")
        print(f"  • Total Fines Assessed   : ${summary['financial']['total_fines_assessed']:.2f}")
        print(f"  • Total Fines Collected  : ${summary['financial']['total_fines_paid']:.2f}")

        print_section("4. Catalog Distribution by Category (Visual ASCII Chart)")
        chart = self.analytics.render_ascii_bar_chart(summary["catalog"]["categories"], max_width=25)
        print(chart)

        print_section("5. Top 5 Most Borrowed Titles")
        if summary["top_books"]:
            for idx, item in enumerate(summary["top_books"], start=1):
                print(f"  {idx}. {item['title'][:32]:<34} | Borrowed {colorize(str(item['borrow_count']), Colors.BOLD)} times")
        else:
            print("  No circulation activity recorded yet.")

        print("\n" + colorize("─" * 76, Colors.GRAY))
        if prompt_confirm("Would you like to export this executive summary to Markdown & CSV?", default=False):
            paths = self.exporter.export_all()
            print_success(f"Reports generated:\n  • Markdown : {paths['markdown']}\n  • CSV      : {paths['csv']}\n  • Text Log : {paths['audit_text']}")

        input(colorize("\nPress Enter to return to main menu...", Colors.GRAY))

    # ------------------ 5. THRESHOLD WARNINGS ------------------ #

    def view_threshold_warnings(self) -> None:
        clear_screen()
        print_header("Threshold Warning Indicators", "Proactive alerts for stock depletion, overdue loans & limit breaches")
        warnings = self.engine.get_threshold_warnings()

        if not warnings:
            print_success("All operational indicators healthy. Zero threshold breaches.")
        else:
            print_warning(f"Detected {len(warnings)} threshold warning(s):\n")
            for w in warnings:
                color = Colors.RED if w["level"] == "CRITICAL" else Colors.YELLOW
                print(f"  [{colorize(w['level'], color)}] {colorize(w['category'], Colors.BOLD)}: {w['message']}")

        input(colorize("\nPress Enter to return...", Colors.GRAY))

    # ------------------ 6. DATA TOOLS & BULK IMPORT ------------------ #

    def menu_data_import_export(self) -> None:
        while True:
            clear_screen()
            print_header("Data Management & CSV Tools", "Bulk CSV ingestion with row-level validation & multi-format export")
            print(f" {colorize('[1]', Colors.CYAN)} Bulk Import Books CSV (With Row-by-Row Error Log)")
            print(f" {colorize('[2]', Colors.CYAN)} Bulk Import Members CSV (With Row-by-Row Error Log)")
            print(f" {colorize('[3]', Colors.CYAN)} Export Multi-Format Summary (Markdown, CSV, Audit Log)")
            print(f" {colorize('[4]', Colors.CYAN)} View System Audit Log")
            print(f" {colorize('[0]', Colors.YELLOW)} Back to Main Menu")

            choice = input(colorize("\nSelect option: ", Colors.BOLD)).strip()
            if choice == "1":
                self.action_import_books()
            elif choice == "2":
                self.action_import_members()
            elif choice == "3":
                paths = self.exporter.export_all()
                print_success(
                    f"Generated Reports:\n"
                    f"  1. Markdown Summary: {paths['markdown']}\n"
                    f"  2. Metrics CSV:      {paths['csv']}\n"
                    f"  3. Overdue Audit:    {paths['audit_text']}"
                )
                input("\nPress Enter to continue...")
            elif choice == "4":
                self.view_audit_log()
            elif choice in ["0", "b", "back"]:
                break
            else:
                print_error("Invalid selection.")
                input("\nPress Enter to continue...")

    def action_import_books(self) -> None:
        print_section("Bulk Import Books CSV")
        sample_path = SAMPLES_DIR / "sample_legacy_books.csv"
        print_info(f"Default sample file available at: {sample_path}")
        path_str = prompt_str("Enter CSV path", default=str(sample_path))
        target_path = Path(path_str)

        res = self.importer.import_books_csv(target_path)
        if not res["success"]:
            print_error(res["message"])
        else:
            print_success(
                f"Import complete! Processed {res['total_rows']} rows.\n"
                f"   • Successfully Imported: {res['imported_count']}\n"
                f"   • Skipped with Errors  : {res['error_count']}"
            )
            if res["errors"]:
                print_warning(f"Logged {len(res['errors'])} validation errors. Check the logs/ folder for row details.")
        input("\nPress Enter to continue...")

    def action_import_members(self) -> None:
        print_section("Bulk Import Members CSV")
        sample_path = SAMPLES_DIR / "sample_legacy_members.csv"
        print_info(f"Default sample file available at: {sample_path}")
        path_str = prompt_str("Enter CSV path", default=str(sample_path))
        target_path = Path(path_str)

        res = self.importer.import_members_csv(target_path)
        if not res["success"]:
            print_error(res["message"])
        else:
            print_success(
                f"Import complete! Processed {res['total_rows']} rows.\n"
                f"   • Successfully Imported: {res['imported_count']}\n"
                f"   • Skipped with Errors  : {res['error_count']}"
            )
        input("\nPress Enter to continue...")

    def view_audit_log(self) -> None:
        from src.config import AUDIT_LOG_PATH
        print_section("System Audit Log (Last 25 entries)")
        if not AUDIT_LOG_PATH.exists():
            print_info("No audit log file created yet.")
        else:
            with open(AUDIT_LOG_PATH, "r", encoding="utf-8") as f:
                lines = f.readlines()
                for l in lines[-25:]:
                    print("  " + l.strip())
        input("\nPress Enter to return...")

    # ------------------ 7. SEED SAMPLE DATA ------------------ #

    def seed_sample_data_dialog(self) -> None:
        print_section("Seed Realistic Sample Dataset")
        print_warning("This will populate 40+ realistic records across Books, Members, and Circulation Transactions.")
        if prompt_confirm("Proceed with seeding sample data?", default=True):
            from seed_data import seed_database
            seed_database(self.engine)
            self.engine.load_all()
            print_success("Database loaded with realistic sample records!")
        input("\nPress Enter to continue...")

    # ------------------ 8. LAUNCH GUI ------------------ #

    def launch_gui(self) -> None:
        print_section("Launch Tkinter Graphical User Interface")
        print_info("Starting graphical window...")
        try:
            from src.gui.app_gui import run_gui_app
            run_gui_app(self.engine)
        except Exception as e:
            print_error(f"Failed to launch GUI: {e}")
            input("\nPress Enter to return...")
