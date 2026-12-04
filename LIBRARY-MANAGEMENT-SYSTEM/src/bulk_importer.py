import csv
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
from src.engine import LibraryEngine
from src.validators import ValidationError
from src.config import LOGS_DIR


class BulkImporter:
    """Ingests legacy CSV datasets with row-by-row validation and error logging."""

    def __init__(self, engine: LibraryEngine):
        self.engine = engine

    def import_books_csv(self, file_path: Path) -> Dict[str, Any]:
        """
        Import books from CSV file.
        Expected headers (flexible): id, isbn, title, author, category, total_copies, publisher, publication_year
        """
        if not file_path.exists():
            return {"success": False, "message": f"File '{file_path}' does not exist."}

        errors: List[Dict[str, Any]] = []
        imported: List[str] = []
        row_num = 1

        with open(file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                return {"success": False, "message": "CSV file is empty or headers are missing."}

            headers_map = {h.strip().lower(): h for h in reader.fieldnames if h}

            for row in reader:
                row_num += 1
                try:
                    b_id = row.get(headers_map.get("id", "id"), "").strip()
                    isbn = row.get(headers_map.get("isbn", "isbn"), "").strip()
                    title = row.get(headers_map.get("title", "title"), "").strip()
                    author = row.get(headers_map.get("author", "author"), "").strip()
                    category = row.get(headers_map.get("category", "category"), "Computer Science").strip()
                    copies_str = row.get(headers_map.get("total_copies", "total_copies"), "1").strip()
                    publisher = row.get(headers_map.get("publisher", "publisher"), "Unknown").strip()
                    year_str = row.get(headers_map.get("publication_year", "publication_year"), "2024").strip()

                    copies = int(copies_str) if copies_str.isdigit() else 1
                    year = int(year_str) if year_str.isdigit() else 2024

                    book = self.engine.add_book(
                        book_id=b_id,
                        isbn=isbn,
                        title=title,
                        author=author,
                        category=category,
                        total_copies=copies,
                        publisher=publisher or "Unknown",
                        publication_year=year,
                    )
                    imported.append(book.id)

                except (ValidationError, Exception) as err:
                    errors.append({
                        "row": row_num,
                        "raw_data": dict(row),
                        "error": str(err),
                    })

        if errors:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            error_log = LOGS_DIR / f"bulk_import_books_errors_{timestamp}.log"
            with open(error_log, "w", encoding="utf-8") as elog:
                elog.write(f"Bulk Import Error Log - {datetime.now().isoformat()}\n")
                elog.write(f"Source: {file_path.name}\n")
                elog.write("=" * 60 + "\n\n")
                for e in errors:
                    elog.write(f"Row {e['row']}: {e['error']}\n")
                    elog.write(f"Data: {e['raw_data']}\n\n")

        return {
            "success": True,
            "total_rows": row_num - 1,
            "imported_count": len(imported),
            "error_count": len(errors),
            "errors": errors,
            "imported_ids": imported,
        }

    def import_members_csv(self, file_path: Path) -> Dict[str, Any]:
        """
        Import members from CSV file.
        Expected headers: id, name, email, phone, tier
        """
        if not file_path.exists():
            return {"success": False, "message": f"File '{file_path}' does not exist."}

        errors: List[Dict[str, Any]] = []
        imported: List[str] = []
        row_num = 1

        with open(file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                return {"success": False, "message": "CSV file is empty or headers are missing."}

            headers_map = {h.strip().lower(): h for h in reader.fieldnames if h}

            for row in reader:
                row_num += 1
                try:
                    m_id = row.get(headers_map.get("id", "id"), "").strip()
                    name = row.get(headers_map.get("name", "name"), "").strip()
                    email = row.get(headers_map.get("email", "email"), "").strip()
                    phone = row.get(headers_map.get("phone", "phone"), "").strip()
                    tier = row.get(headers_map.get("tier", "tier"), "Student").strip()

                    member = self.engine.add_member(
                        member_id=m_id,
                        name=name,
                        email=email,
                        phone=phone,
                        tier=tier,
                    )
                    imported.append(member.id)

                except (ValidationError, Exception) as err:
                    errors.append({
                        "row": row_num,
                        "raw_data": dict(row),
                        "error": str(err),
                    })

        return {
            "success": True,
            "total_rows": row_num - 1,
            "imported_count": len(imported),
            "error_count": len(errors),
            "errors": errors,
            "imported_ids": imported,
        }
