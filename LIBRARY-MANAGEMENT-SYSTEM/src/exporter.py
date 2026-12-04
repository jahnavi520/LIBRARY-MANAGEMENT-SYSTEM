import csv
from datetime import datetime, date
from pathlib import Path
from typing import Dict, Any, List
from src.config import REPORTS_DIR
from src.analytics import AnalyticsEngine
from src.engine import LibraryEngine


class MultiFormatExporter:
    """Exports structured reports across Markdown, CSV, and plain-text formats."""

    def __init__(self, engine: LibraryEngine):
        self.engine = engine
        self.analytics = AnalyticsEngine(engine)

    def export_all(self) -> Dict[str, Path]:
        """Generate and export Markdown, CSV, and Plain-text reports."""
        md_path = self.export_markdown_report()
        csv_path = self.export_summary_csv()
        audit_path = self.export_overdue_audit_text()
        return {
            "markdown": md_path,
            "csv": csv_path,
            "audit_text": audit_path,
        }

    def export_markdown_report(self) -> Path:
        summary = self.analytics.generate_executive_summary()
        warnings = self.engine.get_threshold_warnings()
        out_file = REPORTS_DIR / "executive_summary.md"

        lines = [
            "# CampusSolve: Library Record Application",
            f"**Executive Performance & Circulation Report**  ",
            f"*Generated on: {summary['generated_at']}*",
            "",
            "---",
            "",
            "## 1. Key Performance Indicators (KPIs)",
            "",
            "| Metric | Value |",
            "| :--- | :--- |",
            f"| **Total Unique Titles** | {summary['catalog']['total_titles']} |",
            f"| **Total Catalog Inventory** | {summary['catalog']['total_copies']} copies |",
            f"| **Currently Borrowed** | {summary['catalog']['borrowed_copies']} ({summary['catalog']['utilization_rate_pct']}%) |",
            f"| **Available on Shelf** | {summary['catalog']['available_copies']} |",
            f"| **Registered Members** | {summary['members']['total_members']} ({summary['members']['active_members']} Active) |",
            f"| **Active Loans** | {summary['circulation']['active_loans']} |",
            f"| **Overdue Loans** | {summary['circulation']['overdue_loans']} ({summary['circulation']['overdue_rate_pct']}%) |",
            f"| **Total Outstanding Fines** | ${summary['financial']['total_fines_outstanding']:.2f} |",
            "",
            "---",
            "",
            "## 2. Catalog Categories Breakdown",
            "",
            "| Category | Titles Count |",
            "| :--- | :--- |",
        ]

        for cat, count in summary["catalog"]["categories"].items():
            lines.append(f"| {cat} | {count} |")

        lines.extend([
            "",
            "---",
            "",
            "## 3. Top 5 Most Borrowed Titles",
            "",
            "| Rank | Book Title | Book ID | Times Borrowed |",
            "| :---: | :--- | :--- | :---: |",
        ])

        if summary["top_books"]:
            for idx, item in enumerate(summary["top_books"], start=1):
                lines.append(f"| {idx} | {item['title']} | `{item['book_id']}` | {item['borrow_count']} |")
        else:
            lines.append("| - | No circulation activity recorded yet | - | 0 |")

        lines.extend([
            "",
            "---",
            "",
            "## 4. Threshold & Anomaly Alerts",
            "",
        ])

        if warnings:
            lines.append("| Priority | Category | Alert Description |")
            lines.append("| :---: | :--- | :--- |")
            for w in warnings:
                lines.append(f"| **{w['level']}** | {w['category']} | {w['message']} |")
        else:
            lines.append("> No critical threshold alerts detected. All systems operating within normal parameters.")

        with open(out_file, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

        return out_file

    def export_summary_csv(self) -> Path:
        summary = self.analytics.generate_executive_summary()
        out_file = REPORTS_DIR / "summary_metrics.csv"

        rows = [
            {"domain": "Catalog", "metric": "Total Titles", "value": summary["catalog"]["total_titles"]},
            {"domain": "Catalog", "metric": "Total Copies", "value": summary["catalog"]["total_copies"]},
            {"domain": "Catalog", "metric": "Available Copies", "value": summary["catalog"]["available_copies"]},
            {"domain": "Catalog", "metric": "Borrowed Copies", "value": summary["catalog"]["borrowed_copies"]},
            {"domain": "Catalog", "metric": "Utilization Rate (%)", "value": summary["catalog"]["utilization_rate_pct"]},
            {"domain": "Members", "metric": "Total Members", "value": summary["members"]["total_members"]},
            {"domain": "Members", "metric": "Active Members", "value": summary["members"]["active_members"]},
            {"domain": "Members", "metric": "Suspended Members", "value": summary["members"]["suspended_members"]},
            {"domain": "Circulation", "metric": "Total Transactions", "value": summary["circulation"]["total_transactions"]},
            {"domain": "Circulation", "metric": "Active Loans", "value": summary["circulation"]["active_loans"]},
            {"domain": "Circulation", "metric": "Overdue Loans", "value": summary["circulation"]["overdue_loans"]},
            {"domain": "Finance", "metric": "Total Fines Assessed ($)", "value": summary["financial"]["total_fines_assessed"]},
            {"domain": "Finance", "metric": "Total Fines Paid ($)", "value": summary["financial"]["total_fines_paid"]},
            {"domain": "Finance", "metric": "Outstanding Fines ($)", "value": summary["financial"]["total_fines_outstanding"]},
        ]

        with open(out_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["domain", "metric", "value"])
            writer.writeheader()
            writer.writerows(rows)

        return out_file

    def export_overdue_audit_text(self) -> Path:
        out_file = REPORTS_DIR / "overdue_audit.txt"
        today = date.today()

        overdue_issues = [
            i for i in self.engine.issues.values()
            if not i.return_date and i.is_currently_overdue()
        ]

        with open(out_file, "w", encoding="utf-8") as f:
            f.write("=" * 80 + "\n")
            f.write(f"CAMPUSSOLVE LIBRARY - OVERDUE LOAN AUDIT REPORT\n")
            f.write(f"Generated Date: {today.isoformat()}\n")
            f.write(f"Total Overdue Items: {len(overdue_issues)}\n")
            f.write("=" * 80 + "\n\n")

            if not overdue_issues:
                f.write("All active loans are in good standing. Zero overdue books.\n")
            else:
                f.write(f"{'ISSUE ID':<16} | {'MEMBER':<20} | {'BOOK TITLE':<25} | {'DUE DATE':<10} | {'DAYS LATE':<9} | {'FINE ($)'}\n")
                f.write("-" * 95 + "\n")
                for iss in overdue_issues:
                    due = datetime.strptime(iss.due_date, "%Y-%m-%d").date()
                    days = (today - due).days
                    fine = days * 1.00
                    member_name = self.engine.members[iss.member_id].name if iss.member_id in self.engine.members else iss.member_id
                    book_title = self.engine.books[iss.book_id].title if iss.book_id in self.engine.books else iss.book_id
                    f.write(
                        f"{iss.id:<16} | {member_name[:18]:<20} | {book_title[:23]:<25} | {iss.due_date:<10} | {days:<9} | ${fine:.2f}\n"
                    )

            f.write("\n" + "=" * 80 + "\n")
            f.write("END OF REPORT\n")

        return out_file
