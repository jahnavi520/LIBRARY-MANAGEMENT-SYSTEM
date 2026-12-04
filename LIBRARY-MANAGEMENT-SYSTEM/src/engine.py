import math
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Tuple
from src.config import (
    LOAN_DURATION_DAYS,
    MAX_ACTIVE_LOANS,
    DAILY_FINE_RATE,
    MAX_UNPAID_FINE_LIMIT,
)
from src.models import Book, Member, IssueRecord
from src.storage import StorageManager, log_audit
from src.validators import (
    ValidationError,
    validate_id,
    validate_isbn,
    validate_non_empty,
    validate_email,
    validate_phone,
    validate_category,
    validate_tier,
    validate_positive_int,
    validate_year,
    validate_date_str,
    validate_return_date,
)


class LibraryEngine:
    """Core computational and business logic engine for Campus Library records."""

    def __init__(self, storage: Optional[StorageManager] = None):
        self.storage = storage or StorageManager()
        self.books: Dict[str, Book] = {}
        self.members: Dict[str, Member] = {}
        self.issues: Dict[str, IssueRecord] = {}
        self.load_all()

    def load_all(self) -> None:
        """Load all data collections into memory."""
        self.books = {b.id: b for b in self.storage.load_books()}
        self.members = {m.id: m for m in self.storage.load_members()}
        self.issues = {i.id: i for i in self.storage.load_issues()}
        self.refresh_issue_statuses()

    def refresh_issue_statuses(self, reference_date: Optional[date] = None) -> None:
        """Update active issues to 'Overdue' if due_date has passed."""
        ref = reference_date or date.today()
        changed = False
        for issue in self.issues.values():
            if issue.status == "Active" and not issue.return_date:
                try:
                    due = datetime.strptime(issue.due_date, "%Y-%m-%d").date()
                    if ref > due:
                        issue.status = "Overdue"
                        changed = True
                except ValueError:
                    pass
        if changed:
            self.storage.save_issues(list(self.issues.values()), sync_csv=True)

    # ------------------ BOOK OPERATIONS ------------------ #

    def add_book(
        self,
        book_id: str,
        isbn: str,
        title: str,
        author: str,
        category: str,
        total_copies: int,
        publisher: str = "Campus Press",
        publication_year: int = 2024,
    ) -> Book:
        v_id = validate_id(book_id, "Book ID")
        if v_id in self.books:
            raise ValidationError(f"Book with ID '{v_id}' already exists.")

        v_isbn = validate_isbn(isbn)
        for existing in self.books.values():
            if existing.isbn == v_isbn:
                raise ValidationError(f"A book with ISBN '{v_isbn}' already exists ({existing.title}).")

        v_title = validate_non_empty(title, "Book Title", min_len=2)
        v_author = validate_non_empty(author, "Author", min_len=2)
        v_category = validate_category(category)
        v_copies = validate_positive_int(total_copies, "Total Copies", min_val=1, max_val=5000)
        v_pub = validate_non_empty(publisher, "Publisher", min_len=1)
        v_year = validate_year(publication_year)

        book = Book(
            id=v_id,
            isbn=v_isbn,
            title=v_title,
            author=v_author,
            category=v_category,
            total_copies=v_copies,
            available_copies=v_copies,
            publisher=v_pub,
            publication_year=v_year,
        )

        self.books[book.id] = book
        self.storage.save_books(list(self.books.values()))
        log_audit("BOOK_ADD", f"Added book ID={book.id}, Title='{book.title}', Copies={book.total_copies}")
        return book

    def update_book(
        self,
        book_id: str,
        title: Optional[str] = None,
        author: Optional[str] = None,
        category: Optional[str] = None,
        total_copies: Optional[int] = None,
        publisher: Optional[str] = None,
        publication_year: Optional[int] = None,
    ) -> Book:
        if book_id not in self.books:
            raise ValidationError(f"Book with ID '{book_id}' does not exist.")

        book = self.books[book_id]
        if title is not None:
            book.title = validate_non_empty(title, "Book Title", min_len=2)
        if author is not None:
            book.author = validate_non_empty(author, "Author", min_len=2)
        if category is not None:
            book.category = validate_category(category)
        if publisher is not None:
            book.publisher = validate_non_empty(publisher, "Publisher", min_len=1)
        if publication_year is not None:
            book.publication_year = validate_year(publication_year)

        if total_copies is not None:
            new_total = validate_positive_int(total_copies, "Total Copies", min_val=1, max_val=5000)
            diff = new_total - book.total_copies
            new_available = book.available_copies + diff
            if new_available < 0:
                raise ValidationError(
                    f"Cannot reduce total copies to {new_total}. Currently {book.borrowed_copies} copies are borrowed."
                )
            book.total_copies = new_total
            book.available_copies = new_available

        self.storage.save_books(list(self.books.values()))
        log_audit("BOOK_UPDATE", f"Updated book ID={book.id}")
        return book

    def delete_book(self, book_id: str) -> Book:
        if book_id not in self.books:
            raise ValidationError(f"Book with ID '{book_id}' does not exist.")

        active_loans = [
            i for i in self.issues.values()
            if i.book_id == book_id and i.status in ["Active", "Overdue"]
        ]
        if active_loans:
            raise ValidationError(
                f"Cannot delete book '{book_id}'. There are currently {len(active_loans)} active loans outstanding."
            )

        book = self.books.pop(book_id)
        self.storage.save_books(list(self.books.values()))
        log_audit("BOOK_DELETE", f"Deleted book ID={book.id}, Title='{book.title}'")
        return book

    # ------------------ MEMBER OPERATIONS ------------------ #

    def add_member(
        self,
        member_id: str,
        name: str,
        email: str,
        phone: str,
        tier: str = "Student",
    ) -> Member:
        v_id = validate_id(member_id, "Member ID")
        if v_id in self.members:
            raise ValidationError(f"Member with ID '{v_id}' already exists.")

        v_email = validate_email(email)
        for existing in self.members.values():
            if existing.email.lower() == v_email:
                raise ValidationError(f"Member with email '{v_email}' already exists ({existing.name}).")

        v_name = validate_non_empty(name, "Member Name", min_len=2)
        v_phone = validate_phone(phone)
        v_tier = validate_tier(tier)

        member = Member(
            id=v_id,
            name=v_name,
            email=v_email,
            phone=v_phone,
            tier=v_tier,
            status="Active",
            registered_date=date.today().isoformat(),
            total_fines_due=0.0,
        )

        self.members[member.id] = member
        self.storage.save_members(list(self.members.values()))
        log_audit("MEMBER_ADD", f"Added member ID={member.id}, Name='{member.name}', Tier={member.tier}")
        return member

    def update_member(
        self,
        member_id: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        tier: Optional[str] = None,
        status: Optional[str] = None,
    ) -> Member:
        if member_id not in self.members:
            raise ValidationError(f"Member with ID '{member_id}' does not exist.")

        member = self.members[member_id]
        if name is not None:
            member.name = validate_non_empty(name, "Member Name", min_len=2)
        if email is not None:
            v_email = validate_email(email)
            for m_id, m in self.members.items():
                if m_id != member_id and m.email.lower() == v_email:
                    raise ValidationError(f"Email '{v_email}' already in use by another member.")
            member.email = v_email
        if phone is not None:
            member.phone = validate_phone(phone)
        if tier is not None:
            member.tier = validate_tier(tier)
        if status is not None:
            status_clean = status.strip().capitalize()
            if status_clean not in ["Active", "Suspended", "Inactive"]:
                raise ValidationError("Member status must be 'Active', 'Suspended', or 'Inactive'.")
            member.status = status_clean

        self.storage.save_members(list(self.members.values()))
        log_audit("MEMBER_UPDATE", f"Updated member ID={member.id}")
        return member

    def pay_fine(self, member_id: str, amount: float) -> Tuple[Member, float]:
        """Pay down a member's fine balance."""
        if member_id not in self.members:
            raise ValidationError(f"Member with ID '{member_id}' does not exist.")
        if isinstance(amount, bool):
            raise ValidationError("Payment amount must be greater than zero.")
        try:
            payment = float(amount)
        except (TypeError, ValueError):
            raise ValidationError("Payment amount must be a valid number.")
        if not math.isfinite(payment) or payment <= 0:
            raise ValidationError("Payment amount must be greater than zero.")

        member = self.members[member_id]
        if member.total_fines_due <= 0:
            raise ValidationError(f"Member '{member.name}' has no outstanding fines to pay.")

        actual_paid = round(min(member.total_fines_due, payment), 2)
        member.total_fines_due = round(member.total_fines_due - actual_paid, 2)

        if member.status == "Suspended" and member.total_fines_due <= MAX_UNPAID_FINE_LIMIT:
            member.status = "Active"

        self.storage.save_members(list(self.members.values()))
        log_audit("FINE_PAYMENT", f"Member {member.id} paid ${actual_paid:.2f}. Balance: ${member.total_fines_due:.2f}")
        return member, actual_paid

    # ------------------ ISSUE & RETURN OPERATIONS ------------------ #

    def get_member_active_loans(self, member_id: str) -> List[IssueRecord]:
        return [
            i for i in self.issues.values()
            if i.member_id == member_id and i.status in ["Active", "Overdue"]
        ]

    def issue_book(
        self,
        book_id: str,
        member_id: str,
        issue_date_str: Optional[str] = None,
        custom_due_days: Optional[int] = None,
        notes: str = "",
    ) -> IssueRecord:
        if book_id not in self.books:
            raise ValidationError(f"Book '{book_id}' does not exist.")
        book = self.books[book_id]
        if book.available_copies <= 0:
            raise ValidationError(
                f"Cannot issue '{book.title}'. Zero copies available (All {book.total_copies} borrowed)."
            )

        if member_id not in self.members:
            raise ValidationError(f"Member '{member_id}' does not exist.")
        member = self.members[member_id]

        if member.status.lower() != "active":
            raise ValidationError(
                f"Member '{member.name}' is {member.status}. Only 'Active' members can borrow books."
            )

        if member.total_fines_due > MAX_UNPAID_FINE_LIMIT:
            raise ValidationError(
                f"Borrowing blocked! Member '{member.name}' has ${member.total_fines_due:.2f} in unpaid fines "
                f"(Limit is ${MAX_UNPAID_FINE_LIMIT:.2f}). Please clear fines first."
            )

        active_loans = self.get_member_active_loans(member_id)
        max_allowed = MAX_ACTIVE_LOANS.get(member.tier, 3)
        if len(active_loans) >= max_allowed:
            raise ValidationError(
                f"Borrowing limit reached for {member.tier} tier: {len(active_loans)}/{max_allowed} active loans."
            )

        for active in active_loans:
            if active.book_id == book_id:
                raise ValidationError(
                    f"Member '{member.name}' currently has an active loan for this book (Issue ID: {active.id})."
                )

        if issue_date_str:
            i_date_str = validate_date_str(issue_date_str, "Issue Date")
            i_date = datetime.strptime(i_date_str, "%Y-%m-%d").date()
            if i_date > date.today():
                raise ValidationError("Issue Date cannot be in the future.")
        else:
            i_date = date.today()
            i_date_str = i_date.isoformat()

        if custom_due_days is not None:
            duration = validate_positive_int(custom_due_days, "Loan Duration", min_val=1, max_val=365)
        else:
            duration = LOAN_DURATION_DAYS.get(member.tier, 14)
        due_date = i_date + timedelta(days=duration)
        due_date_str = due_date.isoformat()

        timestamp_suffix = datetime.now().strftime("%f")[:4]
        sequence = len(self.issues) + 1
        issue_id = f"ISS-{sequence:04d}-{timestamp_suffix}"
        while issue_id in self.issues:
            sequence += 1
            issue_id = f"ISS-{sequence:04d}-{timestamp_suffix}"

        issue = IssueRecord(
            id=issue_id,
            book_id=book.id,
            member_id=member.id,
            issue_date=i_date_str,
            due_date=due_date_str,
            return_date=None,
            status="Active",
            fine_amount=0.0,
            fine_paid=False,
            notes=notes.strip(),
        )

        book.available_copies -= 1

        self.issues[issue.id] = issue
        self.storage.save_books(list(self.books.values()))
        self.storage.save_issues(list(self.issues.values()))
        log_audit("ISSUE_BOOK", f"Issued Book {book.id} to Member {member.id} (Issue ID: {issue.id}, Due: {due_date_str})")
        return issue

    def return_book(
        self,
        issue_id: str,
        return_date_str: Optional[str] = None,
        pay_fine_now: bool = False,
    ) -> Tuple[IssueRecord, float]:
        """Return a borrowed book, calculate overdue fine, and update records."""
        if issue_id not in self.issues:
            raise ValidationError(f"Issue record '{issue_id}' does not exist.")

        issue = self.issues[issue_id]
        if issue.status == "Returned" or issue.return_date is not None:
            raise ValidationError(f"Issue record '{issue_id}' was already returned on {issue.return_date}.")

        if return_date_str:
            r_date_str = validate_return_date(return_date_str, issue.issue_date)
            r_date = datetime.strptime(r_date_str, "%Y-%m-%d").date()
        else:
            r_date = date.today()
            r_date_str = r_date.isoformat()

        issue.return_date = r_date_str
        issue.status = "Returned"

        due_date = datetime.strptime(issue.due_date, "%Y-%m-%d").date()
        days_overdue = max(0, (r_date - due_date).days)
        calculated_fine = round(days_overdue * DAILY_FINE_RATE, 2)
        issue.fine_amount = calculated_fine

        if issue.book_id in self.books:
            book = self.books[issue.book_id]
            if book.available_copies < book.total_copies:
                book.available_copies += 1
            self.storage.save_books(list(self.books.values()))

        if calculated_fine > 0 and issue.member_id in self.members:
            member = self.members[issue.member_id]
            if pay_fine_now:
                issue.fine_paid = True
                log_audit("FINE_PAID_AT_RETURN", f"Member {member.id} paid fine ${calculated_fine:.2f} at return.")
            else:
                issue.fine_paid = False
                member.total_fines_due = round(member.total_fines_due + calculated_fine, 2)
                log_audit("FINE_ACCRUED", f"Member {member.id} accrued fine ${calculated_fine:.2f}. Total due: ${member.total_fines_due:.2f}")
            self.storage.save_members(list(self.members.values()))

        self.storage.save_issues(list(self.issues.values()))
        log_audit("RETURN_BOOK", f"Returned Book {issue.book_id} from Member {issue.member_id}. Overdue: {days_overdue} days, Fine: ${calculated_fine:.2f}")
        return issue, calculated_fine

    def renew_loan(self, issue_id: str, extra_days: int = 14) -> IssueRecord:
        """Extend the loan period of an active issue if not already overdue."""
        if issue_id not in self.issues:
            raise ValidationError(f"Issue record '{issue_id}' does not exist.")

        issue = self.issues[issue_id]
        if issue.status == "Returned" or issue.return_date is not None:
            raise ValidationError(f"Cannot renew returned loan '{issue_id}'.")
        extra_days = validate_positive_int(extra_days, "Renewal Duration", min_val=1, max_val=365)

        due_date = datetime.strptime(issue.due_date, "%Y-%m-%d").date()
        if date.today() > due_date:
            raise ValidationError(f"Cannot renew overdue loan '{issue_id}'. Please return the book and clear fines.")

        new_due = due_date + timedelta(days=extra_days)
        issue.due_date = new_due.isoformat()
        issue.notes = (issue.notes + f" [Renewed +{extra_days}d]").strip()

        self.storage.save_issues(list(self.issues.values()))
        log_audit("RENEW_LOAN", f"Renewed issue {issue_id}. New Due Date: {issue.due_date}")
        return issue

    # ------------------ THRESHOLD & ANOMALY CHECKS ------------------ #

    def get_threshold_warnings(self) -> List[Dict[str, str]]:
        """Identify critical alerts, stock breaches, and overdue warnings."""
        warnings = []
        today = date.today()

        for book in self.books.values():
            if book.available_copies == 0:
                warnings.append({
                    "level": "WARNING",
                    "category": "Zero Stock",
                    "message": f"Book '{book.title}' (ID: {book.id}) has 0 copies available ({book.total_copies} total)."
                })

        for issue in self.issues.values():
            if issue.status in ["Active", "Overdue"] and not issue.return_date:
                try:
                    due = datetime.strptime(issue.due_date, "%Y-%m-%d").date()
                    if today > due:
                        overdue_days = (today - due).days
                        book_title = self.books[issue.book_id].title if issue.book_id in self.books else issue.book_id
                        member_name = self.members[issue.member_id].name if issue.member_id in self.members else issue.member_id
                        warnings.append({
                            "level": "CRITICAL" if overdue_days > 14 else "WARNING",
                            "category": "Overdue Loan",
                            "message": f"Issue {issue.id}: '{book_title}' with {member_name} is overdue by {overdue_days} days!"
                        })
                except ValueError:
                    pass

        for member in self.members.values():
            if member.total_fines_due > MAX_UNPAID_FINE_LIMIT:
                warnings.append({
                    "level": "CRITICAL",
                    "category": "High Fines",
                    "message": f"Member '{member.name}' (ID: {member.id}) has ${member.total_fines_due:.2f} unpaid fines (Limit: ${MAX_UNPAID_FINE_LIMIT:.2f})."
                })

        return warnings
