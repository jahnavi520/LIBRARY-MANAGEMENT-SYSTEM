import json
from datetime import date, timedelta
from pathlib import Path
from src.models import Book, Member, IssueRecord
from src.engine import LibraryEngine
from src.config import SAMPLES_DIR, DATA_DIR


SAMPLE_BOOKS_RAW = [
    {
        "id": "BK-101",
        "isbn": "978-0134685991",
        "title": "Effective Java (3rd Edition)",
        "author": "Joshua Bloch",
        "category": "Computer Science",
        "total_copies": 4,
        "available_copies": 2,
        "publisher": "Addison-Wesley",
        "publication_year": 2018
    },
    {
        "id": "BK-102",
        "isbn": "978-0262033848",
        "title": "Introduction to Algorithms (CLRS)",
        "author": "Thomas H. Cormen",
        "category": "Computer Science",
        "total_copies": 5,
        "available_copies": 2,
        "publisher": "MIT Press",
        "publication_year": 2009
    },
    {
        "id": "BK-103",
        "isbn": "978-1449355730",
        "title": "Learning Python (5th Edition)",
        "author": "Mark Lutz",
        "category": "Computer Science",
        "total_copies": 3,
        "available_copies": 1,
        "publisher": "O'Reilly Media",
        "publication_year": 2013
    },
    {
        "id": "BK-104",
        "isbn": "978-0131103627",
        "title": "The C Programming Language",
        "author": "Brian W. Kernighan",
        "category": "Computer Science",
        "total_copies": 2,
        "available_copies": 2,
        "publisher": "Prentice Hall",
        "publication_year": 1988
    },
    {
        "id": "BK-105",
        "isbn": "978-0132350884",
        "title": "Clean Code: Agile Software Craft",
        "author": "Robert C. Martin",
        "category": "Computer Science",
        "total_copies": 3,
        "available_copies": 0,
        "publisher": "Prentice Hall",
        "publication_year": 2008
    },
    {
        "id": "BK-106",
        "isbn": "978-0262035613",
        "title": "Deep Learning",
        "author": "Ian Goodfellow",
        "category": "Data Science & AI",
        "total_copies": 3,
        "available_copies": 1,
        "publisher": "MIT Press",
        "publication_year": 2016
    },
    {
        "id": "BK-107",
        "isbn": "978-1491957660",
        "title": "Hands-On Machine Learning with Scikit-Learn",
        "author": "Aurélien Géron",
        "category": "Data Science & AI",
        "total_copies": 4,
        "available_copies": 3,
        "publisher": "O'Reilly Media",
        "publication_year": 2019
    },
    {
        "id": "BK-108",
        "isbn": "978-0471198260",
        "title": "Calculus: Early Transcendentals",
        "author": "Howard Anton",
        "category": "Mathematics",
        "total_copies": 4,
        "available_copies": 3,
        "publisher": "Wiley",
        "publication_year": 2012
    },
    {
        "id": "BK-109",
        "isbn": "978-0980232714",
        "title": "Linear Algebra and Its Applications",
        "author": "Gilbert Strang",
        "category": "Mathematics",
        "total_copies": 3,
        "available_copies": 2,
        "publisher": "Wellesley-Cambridge",
        "publication_year": 2016
    },
    {
        "id": "BK-110",
        "isbn": "978-0465024933",
        "title": "The Feynman Lectures on Physics",
        "author": "Richard P. Feynman",
        "category": "Physics",
        "total_copies": 2,
        "available_copies": 1,
        "publisher": "Basic Books",
        "publication_year": 2011
    },
    {
        "id": "BK-111",
        "isbn": "978-0062316097",
        "title": "Sapiens: A Brief History of Humankind",
        "author": "Yuval Noah Harari",
        "category": "History & Philosophy",
        "total_copies": 4,
        "available_copies": 3,
        "publisher": "Harper",
        "publication_year": 2015
    },
    {
        "id": "BK-112",
        "isbn": "978-0743273565",
        "title": "The Great Gatsby",
        "author": "F. Scott Fitzgerald",
        "category": "Literature",
        "total_copies": 5,
        "available_copies": 4,
        "publisher": "Scribner",
        "publication_year": 2004
    },
    {
        "id": "BK-113",
        "isbn": "978-0385504201",
        "title": "The Da Vinci Code",
        "author": "Dan Brown",
        "category": "Literature",
        "total_copies": 3,
        "available_copies": 2,
        "publisher": "Doubleday",
        "publication_year": 2003
    },
    {
        "id": "BK-114",
        "isbn": "978-0060555665",
        "title": "The Intelligent Investor",
        "author": "Benjamin Graham",
        "category": "Business & Management",
        "total_copies": 3,
        "available_copies": 2,
        "publisher": "HarperBusiness",
        "publication_year": 2003
    },
    {
        "id": "BK-115",
        "isbn": "978-0131177055",
        "title": "Working Effectively with Legacy Code",
        "author": "Michael Feathers",
        "category": "Computer Science",
        "total_copies": 2,
        "available_copies": 1,
        "publisher": "Prentice Hall",
        "publication_year": 2004
    }
]

SAMPLE_MEMBERS_RAW = [
    {
        "id": "MEM-101",
        "name": "Aarav Sharma",
        "email": "aarav.sharma@campus.edu",
        "phone": "+1-555-0101",
        "tier": "Student",
        "status": "Active",
        "registered_date": "2026-01-15",
        "total_fines_due": 0.0
    },
    {
        "id": "MEM-102",
        "name": "Dr. Eleanor Vance",
        "email": "eleanor.vance@campus.edu",
        "phone": "+1-555-0102",
        "tier": "Faculty",
        "status": "Active",
        "registered_date": "2025-08-20",
        "total_fines_due": 0.0
    },
    {
        "id": "MEM-103",
        "name": "Carlos Rodriguez",
        "email": "carlos.r@campus.edu",
        "phone": "+1-555-0103",
        "tier": "Student",
        "status": "Active",
        "registered_date": "2026-02-01",
        "total_fines_due": 5.0
    },
    {
        "id": "MEM-104",
        "name": "Fatima Al-Mansoor",
        "email": "fatima.m@campus.edu",
        "phone": "+1-555-0104",
        "tier": "Staff",
        "status": "Active",
        "registered_date": "2025-11-10",
        "total_fines_due": 0.0
    },
    {
        "id": "MEM-105",
        "name": "Liam O'Connor",
        "email": "liam.oc@campus.edu",
        "phone": "+1-555-0105",
        "tier": "Student",
        "status": "Active",
        "registered_date": "2026-01-20",
        "total_fines_due": 0.0
    },
    {
        "id": "MEM-106",
        "name": "Prof. David Chen",
        "email": "david.chen@campus.edu",
        "phone": "+1-555-0106",
        "tier": "Faculty",
        "status": "Active",
        "registered_date": "2024-07-01",
        "total_fines_due": 0.0
    },
    {
        "id": "MEM-107",
        "name": "Marcus Aurelius Vance",
        "email": "marcus.v@campus.edu",
        "phone": "+1-555-0107",
        "tier": "Student",
        "status": "Suspended",
        "registered_date": "2025-10-12",
        "total_fines_due": 24.0
    },
    {
        "id": "MEM-108",
        "name": "Priya Patel",
        "email": "priya.patel@campus.edu",
        "phone": "+1-555-0108",
        "tier": "Student",
        "status": "Active",
        "registered_date": "2026-02-10",
        "total_fines_due": 0.0
    },
    {
        "id": "MEM-109",
        "name": "Jordan Smith",
        "email": "jordan.s@campus.edu",
        "phone": "+1-555-0109",
        "tier": "Guest",
        "status": "Active",
        "registered_date": "2026-03-01",
        "total_fines_due": 0.0
    },
    {
        "id": "MEM-110",
        "name": "Zoe Kravitz",
        "email": "zoe.k@campus.edu",
        "phone": "+1-555-0110",
        "tier": "Staff",
        "status": "Active",
        "registered_date": "2026-01-05",
        "total_fines_due": 0.0
    }
]


def generate_sample_issues():
    today = date.today()
    return [
        {
            "id": "ISS-0001",
            "book_id": "BK-101",
            "member_id": "MEM-101",
            "issue_date": (today - timedelta(days=5)).isoformat(),
            "due_date": (today + timedelta(days=9)).isoformat(),
            "return_date": None,
            "status": "Active",
            "fine_amount": 0.0,
            "fine_paid": False,
            "notes": "Course reserve assignment"
        },
        {
            "id": "ISS-0002",
            "book_id": "BK-102",
            "member_id": "MEM-102",
            "issue_date": (today - timedelta(days=10)).isoformat(),
            "due_date": (today + timedelta(days=20)).isoformat(),
            "return_date": None,
            "status": "Active",
            "fine_amount": 0.0,
            "fine_paid": False,
            "notes": "Faculty research"
        },
        {
            "id": "ISS-0003",
            "book_id": "BK-106",
            "member_id": "MEM-105",
            "issue_date": (today - timedelta(days=3)).isoformat(),
            "due_date": (today + timedelta(days=11)).isoformat(),
            "return_date": None,
            "status": "Active",
            "fine_amount": 0.0,
            "fine_paid": False,
            "notes": "AI capstone project"
        },
        {
            "id": "ISS-0004",
            "book_id": "BK-103",
            "member_id": "MEM-108",
            "issue_date": (today - timedelta(days=7)).isoformat(),
            "due_date": (today + timedelta(days=7)).isoformat(),
            "return_date": None,
            "status": "Active",
            "fine_amount": 0.0,
            "fine_paid": False,
            "notes": "Python workshop"
        },
        {
            "id": "ISS-0005",
            "book_id": "BK-105",
            "member_id": "MEM-101",
            "issue_date": (today - timedelta(days=8)).isoformat(),
            "due_date": (today + timedelta(days=6)).isoformat(),
            "return_date": None,
            "status": "Active",
            "fine_amount": 0.0,
            "fine_paid": False,
            "notes": "Clean code reading club"
        },
        {
            "id": "ISS-0006",
            "book_id": "BK-105",
            "member_id": "MEM-103",
            "issue_date": (today - timedelta(days=25)).isoformat(),
            "due_date": (today - timedelta(days=11)).isoformat(),
            "return_date": None,
            "status": "Overdue",
            "fine_amount": 11.0,
            "fine_paid": False,
            "notes": "Overdue by 11 days - notification sent"
        },
        {
            "id": "ISS-0007",
            "book_id": "BK-105",
            "member_id": "MEM-107",
            "issue_date": (today - timedelta(days=38)).isoformat(),
            "due_date": (today - timedelta(days=24)).isoformat(),
            "return_date": None,
            "status": "Overdue",
            "fine_amount": 24.0,
            "fine_paid": False,
            "notes": "Critical overdue: Account suspended"
        },
        {
            "id": "ISS-0008",
            "book_id": "BK-102",
            "member_id": "MEM-104",
            "issue_date": (today - timedelta(days=28)).isoformat(),
            "due_date": (today - timedelta(days=7)).isoformat(),
            "return_date": None,
            "status": "Overdue",
            "fine_amount": 7.0,
            "fine_paid": False,
            "notes": "Staff overdue 7 days"
        },
        {
            "id": "ISS-0009",
            "book_id": "BK-101",
            "member_id": "MEM-105",
            "issue_date": (today - timedelta(days=30)).isoformat(),
            "due_date": (today - timedelta(days=16)).isoformat(),
            "return_date": (today - timedelta(days=18)).isoformat(),
            "status": "Returned",
            "fine_amount": 0.0,
            "fine_paid": True,
            "notes": "Returned early, excellent condition"
        },
        {
            "id": "ISS-0010",
            "book_id": "BK-107",
            "member_id": "MEM-106",
            "issue_date": (today - timedelta(days=45)).isoformat(),
            "due_date": (today - timedelta(days=15)).isoformat(),
            "return_date": (today - timedelta(days=12)).isoformat(),
            "status": "Returned",
            "fine_amount": 3.0,
            "fine_paid": True,
            "notes": "Returned 3 days late, fine paid at desk"
        },
        {
            "id": "ISS-0011",
            "book_id": "BK-108",
            "member_id": "MEM-101",
            "issue_date": (today - timedelta(days=40)).isoformat(),
            "due_date": (today - timedelta(days=26)).isoformat(),
            "return_date": (today - timedelta(days=27)).isoformat(),
            "status": "Returned",
            "fine_amount": 0.0,
            "fine_paid": True,
            "notes": "Calculus midterm prep"
        },
        {
            "id": "ISS-0012",
            "book_id": "BK-111",
            "member_id": "MEM-110",
            "issue_date": (today - timedelta(days=20)).isoformat(),
            "due_date": (today - timedelta(days=1)).isoformat(),
            "return_date": (today - timedelta(days=1)).isoformat(),
            "status": "Returned",
            "fine_amount": 0.0,
            "fine_paid": True,
            "notes": "Returned on due date"
        },
        {
            "id": "ISS-0013",
            "book_id": "BK-114",
            "member_id": "MEM-109",
            "issue_date": (today - timedelta(days=14)).isoformat(),
            "due_date": (today - timedelta(days=7)).isoformat(),
            "return_date": (today - timedelta(days=5)).isoformat(),
            "status": "Returned",
            "fine_amount": 2.0,
            "fine_paid": True,
            "notes": "Guest returned 2 days late, paid"
        },
        {
            "id": "ISS-0014",
            "book_id": "BK-102",
            "member_id": "MEM-103",
            "issue_date": (today - timedelta(days=60)).isoformat(),
            "due_date": (today - timedelta(days=46)).isoformat(),
            "return_date": (today - timedelta(days=46)).isoformat(),
            "status": "Returned",
            "fine_amount": 0.0,
            "fine_paid": True,
            "notes": "Algorithm problem set completed"
        },
        {
            "id": "ISS-0015",
            "book_id": "BK-115",
            "member_id": "MEM-105",
            "issue_date": (today - timedelta(days=12)).isoformat(),
            "due_date": (today + timedelta(days=2)).isoformat(),
            "return_date": None,
            "status": "Active",
            "fine_amount": 0.0,
            "fine_paid": False,
            "notes": "Refactoring workshop"
        }
    ]


def create_sample_legacy_csvs():
    """Create sample legacy CSV files to demonstrate the Bulk CSV Import feature."""
    legacy_books_file = SAMPLES_DIR / "sample_legacy_books.csv"
    legacy_members_file = SAMPLES_DIR / "sample_legacy_members.csv"

    books_csv_content = (
        "id,isbn,title,author,category,total_copies,publisher,publication_year\n"
        "BK-201,978-0132350884,Clean Architecture,Robert C. Martin,Computer Science,3,Prentice Hall,2017\n"
        "BK-202,978-0596517748,JavaScript: The Good Parts,Douglas Crockford,Computer Science,2,O'Reilly Media,2008\n"
        "BK-203,978-0134494166,Clean Craftsmanship,Robert C. Martin,Computer Science,4,Prentice Hall,2021\n"
        "BK-204,978-0201633610,Design Patterns: Elements of Reusable Object-Oriented Software,Erich Gamma,Computer Science,5,Addison-Wesley,1994\n"
        "BK-205,INVALID_ISBN_123,Broken ISBN Entry,John Doe,Engineering,2,Unknown Press,2020\n"
        "BK-206,978-0131103627,Duplicate Kernighan C,Kernighan,Computer Science,-5,Prentice Hall,2020\n"
        "BK-207,978-0321356680,Effective Java 2nd Edition,Joshua Bloch,Computer Science,2,Addison-Wesley,2008\n"
    )

    members_csv_content = (
        "id,name,email,phone,tier\n"
        "MEM-301,Ananya Roy,ananya.roy@campus.edu,+1-555-0301,Student\n"
        "MEM-302,Brian Griffin,brian.g@campus.edu,+1-555-0302,Faculty\n"
        "MEM-303,Invalid Email User,not-an-email,12345,Student\n"
        "MEM-304,Clara Oswald,clara.o@campus.edu,+1-555-0304,Staff\n"
    )

    with open(legacy_books_file, "w", encoding="utf-8") as f:
        f.write(books_csv_content)

    with open(legacy_members_file, "w", encoding="utf-8") as f:
        f.write(members_csv_content)


def seed_database(engine: LibraryEngine) -> None:
    """Populate database with 40+ total entities and relations."""
    books = [Book.from_dict(b) for b in SAMPLE_BOOKS_RAW]
    members = [Member.from_dict(m) for m in SAMPLE_MEMBERS_RAW]
    issues = [IssueRecord.from_dict(i) for i in generate_sample_issues()]

    engine.storage.save_books(books, sync_csv=True)
    engine.storage.save_members(members, sync_csv=True)
    engine.storage.save_issues(issues, sync_csv=True)

    with open(SAMPLES_DIR / "sample_books.json", "w", encoding="utf-8") as f:
        json.dump([b.to_dict() for b in books], f, indent=2)

    with open(SAMPLES_DIR / "sample_members.json", "w", encoding="utf-8") as f:
        json.dump([m.to_dict() for m in members], f, indent=2)

    with open(SAMPLES_DIR / "sample_issues.json", "w", encoding="utf-8") as f:
        json.dump([i.to_dict() for i in issues], f, indent=2)

    create_sample_legacy_csvs()


if __name__ == "__main__":
    eng = LibraryEngine()
    seed_database(eng)
    print("Database successfully seeded with realistic sample records and legacy CSVs!")
