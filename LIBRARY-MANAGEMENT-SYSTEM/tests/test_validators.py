import unittest
from src.validators import (
    validate_isbn,
    validate_email,
    validate_phone,
    validate_positive_int,
    validate_date_str,
    validate_issue_dates,
    validate_return_date,
    ValidationError,
)


class TestValidators(unittest.TestCase):

    def test_isbn13_valid(self):
        valid_isbn = "978-0134685991"
        self.assertEqual(validate_isbn(valid_isbn), "9780134685991")

    def test_isbn10_valid(self):
        valid_isbn10 = "0-262-03384-4"
        self.assertEqual(validate_isbn(valid_isbn10), "0262033844")

    def test_isbn_invalid_check_digit(self):
        with self.assertRaises(ValidationError):
            validate_isbn("978-0134685999")

    def test_isbn_invalid_format(self):
        with self.assertRaises(ValidationError):
            validate_isbn("INVALID-ISBN")

    def test_email_valid(self):
        email = "student.name@campus.edu"
        self.assertEqual(validate_email(email), "student.name@campus.edu")

    def test_email_invalid(self):
        with self.assertRaises(ValidationError):
            validate_email("notanemail.com")
        with self.assertRaises(ValidationError):
            validate_email("user@")

    def test_phone_valid(self):
        self.assertEqual(validate_phone("+1-555-0199"), "+1-555-0199")
        self.assertEqual(validate_phone("5551234567"), "5551234567")

    def test_phone_invalid(self):
        with self.assertRaises(ValidationError):
            validate_phone("123")

    def test_positive_int(self):
        self.assertEqual(validate_positive_int(5, "Copies"), 5)
        with self.assertRaises(ValidationError):
            validate_positive_int(-1, "Copies", min_val=1)
        with self.assertRaises(ValidationError):
            validate_positive_int("abc", "Copies")
        with self.assertRaises(ValidationError):
            validate_positive_int(5.5, "Copies")
        with self.assertRaises(ValidationError):
            validate_positive_int(True, "Copies")

    def test_date_validation(self):
        self.assertEqual(validate_date_str("2026-11-22"), "2026-11-22")
        with self.assertRaises(ValidationError):
            validate_date_str("2026-02-31")

    def test_issue_dates_order(self):
        issue, due = validate_issue_dates("2026-11-01", "2026-11-15")
        self.assertEqual(issue, "2026-11-01")
        self.assertEqual(due, "2026-11-15")

        with self.assertRaises(ValidationError):
            validate_issue_dates("2026-11-20", "2026-11-10")

    def test_return_date_order(self):
        ret = validate_return_date("2026-11-10", "2026-11-01")
        self.assertEqual(ret, "2026-11-10")

        with self.assertRaises(ValidationError):
            validate_return_date("2026-10-30", "2026-11-01")


if __name__ == "__main__":
    unittest.main()
