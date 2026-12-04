import unittest
import tempfile
from pathlib import Path
from datetime import date, timedelta
from src.storage import StorageManager
from src.engine import LibraryEngine
from src.validators import ValidationError


class TestLibraryEngine(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        base_path = Path(self.temp_dir.name)

        storage = StorageManager()
        storage.books_file = base_path / "books.json"
        storage.members_file = base_path / "members.json"
        storage.issues_file = base_path / "issues.json"
        storage.books_csv = base_path / "books.csv"
        storage.members_csv = base_path / "members.csv"
        storage.issues_csv = base_path / "issues.csv"

        self.engine = LibraryEngine(storage=storage)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_book_crud_and_validation(self):
        book = self.engine.add_book(
            book_id="BK-TEST",
            isbn="978-0134685991",
            title="Clean Code",
            author="Robert C. Martin",
            category="Computer Science",
            total_copies=3,
        )
        self.assertEqual(book.id, "BK-TEST")
        self.assertEqual(book.available_copies, 3)

        with self.assertRaises(ValidationError):
            self.engine.add_book(
                book_id="BK-TEST",
                isbn="978-0262033848",
                title="Another",
                author="Author",
                category="Computer Science",
                total_copies=1,
            )

        self.engine.update_book("BK-TEST", total_copies=5)
        self.assertEqual(self.engine.books["BK-TEST"].available_copies, 5)

        self.engine.delete_book("BK-TEST")
        self.assertNotIn("BK-TEST", self.engine.books)

    def test_member_crud_and_fines(self):
        member = self.engine.add_member(
            member_id="MEM-TEST",
            name="Alice Walker",
            email="alice@campus.edu",
            phone="+1-555-0999",
            tier="Student",
        )
        self.assertEqual(member.id, "MEM-TEST")
        self.assertEqual(member.status, "Active")

        member.total_fines_due = 15.0
        m, paid = self.engine.pay_fine("MEM-TEST", 10.0)
        self.assertEqual(paid, 10.0)
        self.assertEqual(m.total_fines_due, 5.0)

    def test_issue_and_return_cycle(self):
        b = self.engine.add_book(
            book_id="BK-01",
            isbn="978-0134685991",
            title="Book 1",
            author="Author",
            category="Mathematics",
            total_copies=1,
        )
        m = self.engine.add_member(
            member_id="MEM-01",
            name="Bob",
            email="bob@campus.edu",
            phone="+1-555-0100",
            tier="Student",
        )

        iss = self.engine.issue_book("BK-01", "MEM-01")
        self.assertEqual(b.available_copies, 0)
        self.assertEqual(iss.status, "Active")

        m2 = self.engine.add_member(
            member_id="MEM-02",
            name="Charlie",
            email="charlie@campus.edu",
            phone="+1-555-0200",
            tier="Student",
        )
        with self.assertRaises(ValidationError):
            self.engine.issue_book("BK-01", "MEM-02")

        ret_iss, fine = self.engine.return_book(iss.id, return_date_str=iss.due_date)
        self.assertEqual(fine, 0.0)
        self.assertEqual(ret_iss.status, "Returned")
        self.assertEqual(b.available_copies, 1)

    def test_overdue_fine_computation(self):
        b = self.engine.add_book(
            book_id="BK-02",
            isbn="978-0134685991",
            title="Book 2",
            author="Author",
            category="Physics",
            total_copies=2,
        )
        m = self.engine.add_member(
            member_id="MEM-03",
            name="David",
            email="david@campus.edu",
            phone="+1-555-0300",
            tier="Student",
        )

        today = date.today()
        past_issue = (today - timedelta(days=20)).isoformat()
        iss = self.engine.issue_book("BK-02", "MEM-03", issue_date_str=past_issue, custom_due_days=10)

        ret_iss, fine = self.engine.return_book(iss.id, return_date_str=today.isoformat(), pay_fine_now=False)
        self.assertEqual(fine, 10.0)
        self.assertEqual(m.total_fines_due, 10.0)

    def test_invalid_payments_and_loan_durations(self):
        member = self.engine.add_member(
            member_id="MEM-04",
            name="Eve",
            email="eve@campus.edu",
            phone="+1-555-0400",
            tier="Student",
        )
        member.total_fines_due = 10.0

        with self.assertRaises(ValidationError):
            self.engine.pay_fine("MEM-04", 0)
        with self.assertRaises(ValidationError):
            self.engine.pay_fine("MEM-04", float("inf"))

        book = self.engine.add_book(
            book_id="BK-04",
            isbn="978-0134685991",
            title="Book 4",
            author="Author",
            category="Physics",
            total_copies=1,
        )
        with self.assertRaises(ValidationError):
            self.engine.issue_book("BK-04", "MEM-04", custom_due_days=0)
        issue = self.engine.issue_book("BK-04", "MEM-04", custom_due_days=10)
        with self.assertRaises(ValidationError):
            self.engine.renew_loan(issue.id, extra_days=0)


if __name__ == "__main__":
    unittest.main()
