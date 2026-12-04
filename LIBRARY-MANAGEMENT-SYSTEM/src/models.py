from dataclasses import dataclass, field, asdict
from datetime import datetime, date
from typing import Optional, Dict, Any
from src.config import MAX_UNPAID_FINE_LIMIT

@dataclass
class Book:
    id: str
    isbn: str
    title: str
    author: str
    category: str
    total_copies: int
    available_copies: int
    publisher: str = "Unknown"
    publication_year: int = 2024

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Book":
        return cls(
            id=str(data.get("id", "")).strip(),
            isbn=str(data.get("isbn", "")).strip(),
            title=str(data.get("title", "")).strip(),
            author=str(data.get("author", "")).strip(),
            category=str(data.get("category", "General Science")).strip(),
            total_copies=int(data.get("total_copies", 1)),
            available_copies=int(data.get("available_copies", 1)),
            publisher=str(data.get("publisher", "Unknown")).strip(),
            publication_year=int(data.get("publication_year", 2024)),
        )

    @property
    def borrowed_copies(self) -> int:
        return max(0, self.total_copies - self.available_copies)

    @property
    def is_available(self) -> bool:
        return self.available_copies > 0


@dataclass
class Member:
    id: str
    name: str
    email: str
    phone: str
    tier: str = "Student"  # Student, Faculty, Staff, Guest
    status: str = "Active"  # Active, Suspended, Inactive
    registered_date: str = field(default_factory=lambda: date.today().isoformat())
    total_fines_due: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Member":
        return cls(
            id=str(data.get("id", "")).strip(),
            name=str(data.get("name", "")).strip(),
            email=str(data.get("email", "")).strip(),
            phone=str(data.get("phone", "")).strip(),
            tier=str(data.get("tier", "Student")).strip(),
            status=str(data.get("status", "Active")).strip(),
            registered_date=str(data.get("registered_date", date.today().isoformat())),
            total_fines_due=float(data.get("total_fines_due", 0.0)),
        )

    @property
    def can_borrow(self) -> bool:
        return self.status.lower() == "active" and self.total_fines_due <= MAX_UNPAID_FINE_LIMIT


@dataclass
class IssueRecord:
    id: str
    book_id: str
    member_id: str
    issue_date: str  # YYYY-MM-DD
    due_date: str    # YYYY-MM-DD
    return_date: Optional[str] = None  # YYYY-MM-DD or None
    status: str = "Active"  # Active, Returned, Overdue
    fine_amount: float = 0.0
    fine_paid: bool = False
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IssueRecord":
        return cls(
            id=str(data.get("id", "")).strip(),
            book_id=str(data.get("book_id", "")).strip(),
            member_id=str(data.get("member_id", "")).strip(),
            issue_date=str(data.get("issue_date", "")).strip(),
            due_date=str(data.get("due_date", "")).strip(),
            return_date=data.get("return_date") if data.get("return_date") else None,
            status=str(data.get("status", "Active")).strip(),
            fine_amount=float(data.get("fine_amount", 0.0)),
            fine_paid=bool(data.get("fine_paid", False)),
            notes=str(data.get("notes", "")).strip(),
        )

    def is_currently_overdue(self, reference_date: Optional[date] = None) -> bool:
        if self.return_date:
            return False
        ref = reference_date or date.today()
        try:
            due = datetime.strptime(self.due_date, "%Y-%m-%d").date()
            return ref > due
        except ValueError:
            return False

    def calculate_overdue_days(self, reference_date: Optional[date] = None) -> int:
        target_date = None
        if self.return_date:
            try:
                target_date = datetime.strptime(self.return_date, "%Y-%m-%d").date()
            except ValueError:
                return 0
        else:
            target_date = reference_date or date.today()

        try:
            due = datetime.strptime(self.due_date, "%Y-%m-%d").date()
            if target_date > due:
                return (target_date - due).days
            return 0
        except ValueError:
            return 0
