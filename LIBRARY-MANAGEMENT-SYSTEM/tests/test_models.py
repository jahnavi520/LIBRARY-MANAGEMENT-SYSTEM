import unittest
from datetime import date, timedelta
from src.models import Book, Member, IssueRecord


class TestModels(unittest.TestCase):

    def test_book_model(self):
        book = Book(
            id="BK-999",
            isbn="9780134685991",
            title="Refactoring",
            author="Martin Fowler",
            category="Computer Science",
            total_copies=5,
            available_copies=3,
        )
        self.assertEqual(book.borrowed_copies, 2)
        self.assertTrue(book.is_available)

        b_dict = book.to_dict()
        rebuilt = Book.from_dict(b_dict)
        self.assertEqual(rebuilt.id, "BK-999")
        self.assertEqual(rebuilt.title, "Refactoring")

    def test_member_model(self):
        member = Member(
            id="MEM-999",
            name="John Doe",
            email="john@campus.edu",
            phone="+1-555-9999",
            tier="Student",
            status="Active",
            total_fines_due=15.0,
        )
        self.assertTrue(member.can_borrow)

        member.total_fines_due = 25.0
        self.assertFalse(member.can_borrow)

        member.status = "Suspended"
        self.assertFalse(member.can_borrow)

    def test_issue_record_overdue_calc(self):
        today = date.today()
        issue = IssueRecord(
            id="ISS-999",
            book_id="BK-999",
            member_id="MEM-999",
            issue_date=(today - timedelta(days=20)).isoformat(),
            due_date=(today - timedelta(days=6)).isoformat(),
            return_date=None,
            status="Active",
        )
        self.assertTrue(issue.is_currently_overdue())
        self.assertEqual(issue.calculate_overdue_days(), 6)


if __name__ == "__main__":
    unittest.main()
