from collections import Counter
from datetime import datetime, date
from typing import Dict, Any, List
from src.engine import LibraryEngine


class AnalyticsEngine:
    """Computes executive aggregation metrics, trends, and summary reports."""

    def __init__(self, engine: LibraryEngine):
        self.engine = engine

    def generate_executive_summary(self) -> Dict[str, Any]:
        books = list(self.engine.books.values())
        members = list(self.engine.members.values())
        issues = list(self.engine.issues.values())

        total_titles = len(books)
        total_copies = sum(b.total_copies for b in books)
        available_copies = sum(b.available_copies for b in books)
        borrowed_copies = total_copies - available_copies
        utilization_rate = (borrowed_copies / total_copies * 100) if total_copies > 0 else 0.0

        categories_count = Counter(b.category for b in books)

        total_members = len(members)
        active_members = sum(1 for m in members if m.status.lower() == "active")
        suspended_members = sum(1 for m in members if m.status.lower() == "suspended")
        tier_counts = Counter(m.tier for m in members)
        members_with_fines = sum(1 for m in members if m.total_fines_due > 0)
        total_unpaid_fines = sum(m.total_fines_due for m in members)

        total_transactions = len(issues)
        active_loans = sum(1 for i in issues if i.status == "Active" and not i.return_date)
        overdue_loans = sum(1 for i in issues if i.status == "Overdue" or (not i.return_date and i.is_currently_overdue()))
        returned_loans = sum(1 for i in issues if i.status == "Returned" or i.return_date is not None)
        overdue_rate = (overdue_loans / (active_loans + overdue_loans) * 100) if (active_loans + overdue_loans) > 0 else 0.0

        total_fines_assessed = sum(i.fine_amount for i in issues)
        total_fines_paid = sum(i.fine_amount for i in issues if i.fine_paid)

        book_issue_counts = Counter(i.book_id for i in issues)
        top_books_raw = book_issue_counts.most_common(5)
        top_books = []
        for b_id, count in top_books_raw:
            b_title = self.engine.books[b_id].title if b_id in self.engine.books else b_id
            top_books.append({"book_id": b_id, "title": b_title, "borrow_count": count})

        member_issue_counts = Counter(i.member_id for i in issues)
        top_members_raw = member_issue_counts.most_common(5)
        top_members = []
        for m_id, count in top_members_raw:
            m_name = self.engine.members[m_id].name if m_id in self.engine.members else m_id
            top_members.append({"member_id": m_id, "name": m_name, "loan_count": count})

        return {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "catalog": {
                "total_titles": total_titles,
                "total_copies": total_copies,
                "available_copies": available_copies,
                "borrowed_copies": borrowed_copies,
                "utilization_rate_pct": round(utilization_rate, 1),
                "categories": dict(categories_count),
            },
            "members": {
                "total_members": total_members,
                "active_members": active_members,
                "suspended_members": suspended_members,
                "members_with_fines": members_with_fines,
                "total_unpaid_fines": round(total_unpaid_fines, 2),
                "tiers": dict(tier_counts),
            },
            "circulation": {
                "total_transactions": total_transactions,
                "active_loans": active_loans,
                "overdue_loans": overdue_loans,
                "returned_loans": returned_loans,
                "overdue_rate_pct": round(overdue_rate, 1),
            },
            "financial": {
                "total_fines_assessed": round(total_fines_assessed, 2),
                "total_fines_paid": round(total_fines_paid, 2),
                "total_fines_outstanding": round(total_unpaid_fines, 2),
            },
            "top_books": top_books,
            "top_members": top_members,
        }

    @staticmethod
    def render_ascii_bar_chart(data: Dict[str, int], max_width: int = 30) -> str:
        """Render a clean text-based horizontal bar chart."""
        if not data:
            return "No data available."
        max_val = max(data.values()) if data.values() else 1
        lines = []
        for label, val in data.items():
            bar_len = int((val / max_val) * max_width) if max_val > 0 else 0
            bar = "█" * bar_len
            lines.append(f"{label:<22} | {bar:<{max_width}} ({val})")
        return "\n".join(lines)
