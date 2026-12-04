import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SAMPLES_DIR = BASE_DIR / "data_samples"
REPORTS_DIR = BASE_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"

# Ensure directories exist
for folder in [DATA_DIR, SAMPLES_DIR, REPORTS_DIR, LOGS_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

# Data File Paths
BOOKS_JSON_PATH = DATA_DIR / "books.json"
MEMBERS_JSON_PATH = DATA_DIR / "members.json"
ISSUES_JSON_PATH = DATA_DIR / "issues.json"

BOOKS_CSV_PATH = DATA_DIR / "books.csv"
MEMBERS_CSV_PATH = DATA_DIR / "members.csv"
ISSUES_CSV_PATH = DATA_DIR / "issues.csv"

AUDIT_LOG_PATH = LOGS_DIR / "library_audit.log"

# Business Logic Rules & Domain Constraints
LOAN_DURATION_DAYS = {
    "Student": 14,
    "Faculty": 30,
    "Staff": 21,
    "Guest": 7
}

MAX_ACTIVE_LOANS = {
    "Student": 3,
    "Faculty": 10,
    "Staff": 5,
    "Guest": 1
}

# Fine Rules
DAILY_FINE_RATE = 1.00  # Currency units per day overdue
MAX_UNPAID_FINE_LIMIT = 20.00  # Borrowing restricted if unpaid fines exceed this

# Book Categories
BOOK_CATEGORIES = [
    "Computer Science",
    "Data Science & AI",
    "Engineering",
    "Mathematics",
    "Physics",
    "Business & Management",
    "Literature",
    "History & Philosophy",
    "General Science"
]

# Membership Tiers
MEMBERSHIP_TIERS = ["Student", "Faculty", "Staff", "Guest"]
