from typing import List, Optional
from src.models import Book, Member, IssueRecord
from src.engine import LibraryEngine


class SearchService:
    """Keyword, category, and multi-criteria query and filtering service."""

    def __init__(self, engine: LibraryEngine):
        self.engine = engine

    def search_books(
        self,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        only_available: bool = False,
        sort_by: str = "title",
    ) -> List[Book]:
        results = list(self.engine.books.values())

        if category and category.strip():
            cat_clean = category.strip().lower()
            results = [b for b in results if b.category.lower() == cat_clean]

        if only_available:
            results = [b for b in results if b.available_copies > 0]

        if keyword and keyword.strip():
            kw = keyword.strip().lower()
            results = [
                b for b in results
                if kw in b.title.lower()
                or kw in b.author.lower()
                or kw in b.isbn.lower()
                or kw in b.id.lower()
                or kw in b.publisher.lower()
            ]

        if sort_by == "title":
            results.sort(key=lambda x: x.title.lower())
        elif sort_by == "author":
            results.sort(key=lambda x: x.author.lower())
        elif sort_by == "copies":
            results.sort(key=lambda x: x.available_copies, reverse=True)
        elif sort_by == "year":
            results.sort(key=lambda x: x.publication_year, reverse=True)

        return results

    def search_members(
        self,
        keyword: Optional[str] = None,
        tier: Optional[str] = None,
        status: Optional[str] = None,
        has_fines: Optional[bool] = None,
    ) -> List[Member]:
        results = list(self.engine.members.values())

        if tier and tier.strip():
            t_clean = tier.strip().lower()
            results = [m for m in results if m.tier.lower() == t_clean]

        if status and status.strip():
            s_clean = status.strip().lower()
            results = [m for m in results if m.status.lower() == s_clean]

        if has_fines is not None:
            if has_fines:
                results = [m for m in results if m.total_fines_due > 0]
            else:
                results = [m for m in results if m.total_fines_due == 0]

        if keyword and keyword.strip():
            kw = keyword.strip().lower()
            results = [
                m for m in results
                if kw in m.name.lower()
                or kw in m.id.lower()
                or kw in m.email.lower()
                or kw in m.phone.lower()
            ]

        results.sort(key=lambda x: x.name.lower())
        return results

    def search_issues(
        self,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        member_id: Optional[str] = None,
        book_id: Optional[str] = None,
    ) -> List[IssueRecord]:
        results = list(self.engine.issues.values())

        if status and status.strip():
            st_clean = status.strip().lower()
            results = [i for i in results if i.status.lower() == st_clean]

        if member_id and member_id.strip():
            m_id = member_id.strip().upper()
            results = [i for i in results if i.member_id.upper() == m_id]

        if book_id and book_id.strip():
            b_id = book_id.strip().upper()
            results = [i for i in results if i.book_id.upper() == b_id]

        if keyword and keyword.strip():
            kw = keyword.strip().lower()
            matched = []
            for i in results:
                book = self.engine.books.get(i.book_id)
                member = self.engine.members.get(i.member_id)
                b_title = book.title.lower() if book else ""
                m_name = member.name.lower() if member else ""
                if (
                    kw in i.id.lower()
                    or kw in i.book_id.lower()
                    or kw in i.member_id.lower()
                    or kw in b_title
                    or kw in m_name
                    or kw in i.notes.lower()
                ):
                    matched.append(i)
            results = matched

        results.sort(key=lambda x: x.issue_date, reverse=True)
        return results
