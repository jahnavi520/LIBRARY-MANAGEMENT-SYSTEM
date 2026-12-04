import os
import csv
import json
import shutil
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Tuple
from src.config import (
    BOOKS_JSON_PATH,
    MEMBERS_JSON_PATH,
    ISSUES_JSON_PATH,
    BOOKS_CSV_PATH,
    MEMBERS_CSV_PATH,
    ISSUES_CSV_PATH,
    AUDIT_LOG_PATH,
)
from src.models import Book, Member, IssueRecord

# Setup storage logger
logger = logging.getLogger("LibraryStorage")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    file_handler = logging.FileHandler(AUDIT_LOG_PATH, encoding="utf-8")
    formatter = logging.Formatter("[%(asctime)s] %(levelname)s: %(message)s")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)


def log_audit(action: str, details: str) -> None:
    """Log an audit event with timestamp."""
    logger.info(f"{action.upper():<15} | {details}")


def atomic_write_json(file_path: Path, data: Any) -> None:
    """Safely write JSON using atomic replace to prevent corrupted states."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = file_path.with_suffix(".tmp")
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(temp_path, file_path)


def safe_load_json(file_path: Path, default_factory=list) -> Tuple[Any, bool]:
    """
    Safely load JSON file. If file is missing or corrupted,
    backs up corrupted file, logs warning, and returns fresh default.
    """
    if not file_path.exists():
        default_data = default_factory()
        atomic_write_json(file_path, default_data)
        return default_data, False

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f), False
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as err:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = file_path.parent / f"corrupted_{file_path.stem}_{timestamp}.bak"
        try:
            shutil.copy2(file_path, backup_path)
        except Exception:
            pass
        log_audit(
            "STORAGE_CORRUPT",
            f"Corrupt JSON detected in {file_path.name}: {err}. Backed up to {backup_path.name}."
        )
        default_data = default_factory()
        atomic_write_json(file_path, default_data)
        return default_data, True


class StorageManager:
    """Manages file persistence across JSON and CSV for Library Records."""

    def __init__(self):
        self.books_file = BOOKS_JSON_PATH
        self.members_file = MEMBERS_JSON_PATH
        self.issues_file = ISSUES_JSON_PATH

        self.books_csv = BOOKS_CSV_PATH
        self.members_csv = MEMBERS_CSV_PATH
        self.issues_csv = ISSUES_CSV_PATH

    def load_books(self) -> List[Book]:
        raw_data, corrupted = safe_load_json(self.books_file, list)
        books = []
        for item in raw_data:
            try:
                books.append(Book.from_dict(item))
            except Exception as e:
                log_audit("RECORD_PARSE_ERROR", f"Skipping invalid book record: {e}")
        return books

    def save_books(self, books: List[Book], sync_csv: bool = True) -> None:
        data = [book.to_dict() for book in books]
        atomic_write_json(self.books_file, data)
        if sync_csv:
            self.export_books_csv(books)
        log_audit("SAVE_BOOKS", f"Successfully persisted {len(books)} books.")

    def export_books_csv(self, books: List[Book]) -> None:
        fieldnames = [
            "id", "isbn", "title", "author", "category",
            "total_copies", "available_copies", "publisher", "publication_year"
        ]
        temp_csv = self.books_csv.with_suffix(".tmp")
        with open(temp_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for book in books:
                writer.writerow(book.to_dict())
        os.replace(temp_csv, self.books_csv)

    def load_members(self) -> List[Member]:
        raw_data, corrupted = safe_load_json(self.members_file, list)
        members = []
        for item in raw_data:
            try:
                members.append(Member.from_dict(item))
            except Exception as e:
                log_audit("RECORD_PARSE_ERROR", f"Skipping invalid member record: {e}")
        return members

    def save_members(self, members: List[Member], sync_csv: bool = True) -> None:
        data = [member.to_dict() for member in members]
        atomic_write_json(self.members_file, data)
        if sync_csv:
            self.export_members_csv(members)
        log_audit("SAVE_MEMBERS", f"Successfully persisted {len(members)} members.")

    def export_members_csv(self, members: List[Member]) -> None:
        fieldnames = ["id", "name", "email", "phone", "tier", "status", "registered_date", "total_fines_due"]
        temp_csv = self.members_csv.with_suffix(".tmp")
        with open(temp_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for m in members:
                writer.writerow(m.to_dict())
        os.replace(temp_csv, self.members_csv)

    def load_issues(self) -> List[IssueRecord]:
        raw_data, corrupted = safe_load_json(self.issues_file, list)
        issues = []
        for item in raw_data:
            try:
                issues.append(IssueRecord.from_dict(item))
            except Exception as e:
                log_audit("RECORD_PARSE_ERROR", f"Skipping invalid issue record: {e}")
        return issues

    def save_issues(self, issues: List[IssueRecord], sync_csv: bool = True) -> None:
        data = [issue.to_dict() for issue in issues]
        atomic_write_json(self.issues_file, data)
        if sync_csv:
            self.export_issues_csv(issues)
        log_audit("SAVE_ISSUES", f"Successfully persisted {len(issues)} issue/return records.")

    def export_issues_csv(self, issues: List[IssueRecord]) -> None:
        fieldnames = [
            "id", "book_id", "member_id", "issue_date", "due_date",
            "return_date", "status", "fine_amount", "fine_paid", "notes"
        ]
        temp_csv = self.issues_csv.with_suffix(".tmp")
        with open(temp_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for issue in issues:
                row = issue.to_dict()
                if row["return_date"] is None:
                    row["return_date"] = ""
                writer.writerow(row)
        os.replace(temp_csv, self.issues_csv)
