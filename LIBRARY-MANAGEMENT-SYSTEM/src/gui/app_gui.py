import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from datetime import datetime, date
from pathlib import Path
from typing import Optional
from src.engine import LibraryEngine
from src.search import SearchService
from src.analytics import AnalyticsEngine
from src.exporter import MultiFormatExporter
from src.bulk_importer import BulkImporter
from src.config import BOOK_CATEGORIES, MEMBERSHIP_TIERS
from src.validators import ValidationError


class LibraryGUI:
    """Zero-dependency Tkinter Graphical Interface for CampusSolve Library."""

    def __init__(self, root: tk.Tk, engine: LibraryEngine):
        self.root = root
        self.engine = engine
        self.search = SearchService(engine)
        self.analytics = AnalyticsEngine(engine)
        self.exporter = MultiFormatExporter(engine)

        self.root.title("Library Management System")
        self.root.geometry("1370x760")
        self.root.minsize(900, 600)

        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.setup_ui()
        self.refresh_all_data()

    def setup_ui(self):
        self.root.configure(bg="#fafafa")

        title_bar = tk.Frame(self.root, bg="#fafafa", height=42)
        title_bar.pack(fill="x", side="top")
        title_bar.pack_propagate(False)

        tk.Label(
            title_bar,
            text="\u2693  Library Management System",
            font=("Segoe UI", 16),
            fg="#111111",
            bg="#fafafa",
        ).pack(side="left", padx=16)

        sidebar = tk.Frame(self.root, bg="#b8bbca", width=320)
        sidebar.pack(fill="y", side="left")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="Library Menu",
            font=("Segoe UI", 25),
            fg="#111827",
            bg="#b8bbca",
            anchor="w",
        ).pack(fill="x", padx=16, pady=(14, 14))

        menu_items = [
            ("Add Book", self.open_add_book_dialog),
            ("Register Member", self.open_add_member_dialog),
            ("Issue Book", self.open_issue_dialog),
            ("Return Book", self.open_return_dialog),
            ("Search & View Books", self.open_search_dialog),
            ("Executive Summary & Export Reports", self.export_reports),
            ("Bulk Import Books (CSV)", self.bulk_import_books),
            ("View All Issue/Return Records", self.view_issue_return_records),
            ("Save & Exit", self.save_and_exit),
        ]

        for text, command in menu_items:
            tk.Button(
                sidebar,
                text=text,
                font=("Segoe UI", 14),
                fg="#111111",
                bg="#dfe0e6",
                activebackground="#cfd1d9",
                activeforeground="#111111",
                relief="solid",
                bd=1,
                highlightthickness=0,
                cursor="hand2",
                command=command,
            ).pack(fill="x", padx=10, pady=6, ipady=7)

        content = tk.Frame(self.root, bg="#fafafa")
        content.pack(fill="both", expand=True, side="left")

        self.warning_label = tk.Label(
            content,
            text="Threshold Warning Indicators:",
            font=("Segoe UI", 14, "bold"),
            fg="#111111",
            bg="#fafafa",
            anchor="w",
        )
        self.warning_label.pack(fill="x", padx=14, pady=(10, 0))

        self.warning_frame = tk.Frame(
            content,
            bg="#ffe5e5",
            highlightbackground="#d71920",
            highlightthickness=2,
        )
        self.warning_frame.pack(fill="x", padx=14, pady=(4, 12), ipady=8)

        tk.Label(
            content,
            text="Book Inventory Overview",
            font=("Segoe UI", 24),
            fg="#111111",
            bg="#fafafa",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(6, 8))

        table_frame = tk.Frame(content, bg="#fafafa")
        table_frame.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        columns = ("Book ID", "Title", "Author", "Available Copies", "Status")
        self.tree_inventory = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
        )
        for column in columns:
            self.tree_inventory.heading(column, text=column)
        self.tree_inventory.column("Book ID", width=150, anchor="w")
        self.tree_inventory.column("Title", width=300, anchor="w")
        self.tree_inventory.column("Author", width=220, anchor="w")
        self.tree_inventory.column("Available Copies", width=150, anchor="center")
        self.tree_inventory.column("Status", width=140, anchor="w")

        y_scroll = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree_inventory.yview,
        )
        x_scroll = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=self.tree_inventory.xview,
        )
        self.tree_inventory.configure(
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set,
        )

        self.tree_inventory.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        self.style.configure(
            "Treeview",
            font=("Segoe UI", 12),
            rowheight=38,
            fieldbackground="#ffffff",
            background="#ffffff",
            foreground="#111111",
        )
        self.style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 12),
            rowheight=36,
            background="#f4f4f4",
            foreground="#111111",
        )
        self.tree_inventory.tag_configure("depleted", background="#f6b4b4")

    # ----------------- TAB 1: DASHBOARD ----------------- #

    def build_dashboard_tab(self):
        kpi_frame = tk.Frame(self.tab_dashboard, bg="#f1f5f9", pady=15)
        kpi_frame.pack(fill="x", padx=10, pady=10)

        self.cards = {}
        card_configs = [
            ("total_titles", "Total Titles", "#3b82f6"),
            ("total_copies", "Total Copies", "#6366f1"),
            ("active_loans", "Active Loans", "#eab308"),
            ("overdue_loans", "Overdue Loans", "#ef4444"),
            ("total_members", "Members", "#10b981"),
            ("unpaid_fines", "Unpaid Fines", "#8b5cf6"),
        ]

        for idx, (key, label, color) in enumerate(card_configs):
            c_box = tk.Frame(kpi_frame, bg="white", relief="ridge", bd=1, padx=15, pady=10)
            c_box.grid(row=0, column=idx, padx=8, sticky="nsew")
            kpi_frame.grid_columnconfigure(idx, weight=1)

            lbl_name = tk.Label(c_box, text=label, font=("Segoe UI", 9), fg="#64748b", bg="white")
            lbl_name.pack()

            lbl_val = tk.Label(c_box, text="0", font=("Segoe UI", 16, "bold"), fg=color, bg="white")
            lbl_val.pack()
            self.cards[key] = lbl_val

        alert_group = ttk.LabelFrame(self.tab_dashboard, text=" Critical Threshold Alerts ")
        alert_group.pack(fill="both", expand=True, padx=10, pady=10)

        self.tree_alerts = ttk.Treeview(alert_group, columns=("Level", "Category", "Message"), show="headings", height=8)
        self.tree_alerts.heading("Level", text="Level")
        self.tree_alerts.heading("Category", text="Category")
        self.tree_alerts.heading("Message", text="Alert Description")
        self.tree_alerts.column("Level", width=100)
        self.tree_alerts.column("Category", width=150)
        self.tree_alerts.column("Message", width=650)
        self.tree_alerts.pack(fill="both", expand=True, padx=10, pady=10)

    # ----------------- TAB 2: BOOKS ----------------- #

    def build_books_tab(self):
        top_bar = tk.Frame(self.tab_books, pady=8)
        top_bar.pack(fill="x", padx=10)

        tk.Label(top_bar, text="Search:").pack(side="left", padx=5)
        self.ent_book_search = ttk.Entry(top_bar, width=25)
        self.ent_book_search.pack(side="left", padx=5)
        self.ent_book_search.bind("<KeyRelease>", lambda e: self.filter_books())

        tk.Label(top_bar, text="Category:").pack(side="left", padx=10)
        self.cbo_book_cat = ttk.Combobox(top_bar, values=["All"] + BOOK_CATEGORIES, state="readonly", width=18)
        self.cbo_book_cat.current(0)
        self.cbo_book_cat.pack(side="left", padx=5)
        self.cbo_book_cat.bind("<<ComboboxSelected>>", lambda e: self.filter_books())

        btn_add = tk.Button(top_bar, text="+ Add Book", bg="#10b981", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, command=self.open_add_book_dialog)
        btn_add.pack(side="right", padx=5)

        btn_delete = tk.Button(top_bar, text="Delete Book", bg="#ef4444", fg="white", font=("Segoe UI", 9), relief="flat", padx=8, command=self.delete_selected_book)
        btn_delete.pack(side="right", padx=5)

        cols = ("ID", "ISBN", "Title", "Author", "Category", "Total", "Available", "Year")
        self.tree_books = ttk.Treeview(self.tab_books, columns=cols, show="headings")
        for c in cols:
            self.tree_books.heading(c, text=c)
            width = 70 if c in ["Total", "Available", "Year"] else (220 if c == "Title" else 110)
            self.tree_books.column(c, width=width)
        self.tree_books.pack(fill="both", expand=True, padx=10, pady=8)

    # ----------------- TAB 3: MEMBERS ----------------- #

    def build_members_tab(self):
        top_bar = tk.Frame(self.tab_members, pady=8)
        top_bar.pack(fill="x", padx=10)

        tk.Label(top_bar, text="Search Member:").pack(side="left", padx=5)
        self.ent_member_search = ttk.Entry(top_bar, width=25)
        self.ent_member_search.pack(side="left", padx=5)
        self.ent_member_search.bind("<KeyRelease>", lambda e: self.filter_members())

        btn_reg = tk.Button(top_bar, text="+ Register Member", bg="#10b981", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, command=self.open_add_member_dialog)
        btn_reg.pack(side="right", padx=5)

        btn_fine = tk.Button(top_bar, text="Pay Fine", bg="#f59e0b", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, command=self.pay_member_fine_dialog)
        btn_fine.pack(side="right", padx=5)

        cols = ("ID", "Name", "Tier", "Status", "Email", "Phone", "Fines Due ($)")
        self.tree_members = ttk.Treeview(self.tab_members, columns=cols, show="headings")
        for c in cols:
            self.tree_members.heading(c, text=c)
            width = 180 if c in ["Name", "Email"] else 90
            self.tree_members.column(c, width=width)
        self.tree_members.pack(fill="both", expand=True, padx=10, pady=8)

    # ----------------- TAB 4: CIRCULATION ----------------- #

    def build_circulation_tab(self):
        top_bar = tk.Frame(self.tab_circulation, pady=8)
        top_bar.pack(fill="x", padx=10)

        btn_issue = tk.Button(top_bar, text="Issue Book", bg="#3b82f6", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, command=self.open_issue_dialog)
        btn_issue.pack(side="left", padx=5)

        btn_return = tk.Button(top_bar, text="Return Book", bg="#10b981", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, command=self.open_return_dialog)
        btn_return.pack(side="left", padx=5)

        btn_renew = tk.Button(top_bar, text="Renew Loan", bg="#8b5cf6", fg="white", font=("Segoe UI", 9), relief="flat", padx=10, command=self.renew_selected_loan)
        btn_renew.pack(side="left", padx=5)

        cols = ("Issue ID", "Book ID", "Title", "Member ID", "Borrower", "Due Date", "Status", "Fine ($)")
        self.tree_circ = ttk.Treeview(self.tab_circulation, columns=cols, show="headings")
        for c in cols:
            self.tree_circ.heading(c, text=c)
            width = 180 if c in ["Title", "Borrower"] else 100
            self.tree_circ.column(c, width=width)
        self.tree_circ.pack(fill="both", expand=True, padx=10, pady=8)

    # ----------------- TAB 5: REPORTS & ANALYTICS ----------------- #

    def build_analytics_tab(self):
        top_bar = tk.Frame(self.tab_analytics, pady=10)
        top_bar.pack(fill="x", padx=10)

        btn_export = tk.Button(top_bar, text="📁 Export Multi-Format Reports (MD, CSV, Audit)", bg="#1e293b", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=6, command=self.export_reports)
        btn_export.pack(side="left", padx=5)

        self.txt_summary = tk.Text(self.tab_analytics, font=("Consolas", 10), wrap="word", padx=12, pady=12)
        self.txt_summary.pack(fill="both", expand=True, padx=10, pady=10)

    # ----------------- DATA POPULATION & REFRESH ----------------- #

    def refresh_all_data(self):
        self.engine.load_all()
        for item in self.tree_inventory.get_children():
            self.tree_inventory.delete(item)

        for book in sorted(self.engine.books.values(), key=lambda b: b.id):
            status = "Available" if book.available_copies > 0 else "Depleted"
            tags = () if book.available_copies > 0 else ("depleted",)
            self.tree_inventory.insert(
                "",
                "end",
                values=(book.id, book.title, book.author, book.available_copies, status),
                tags=tags,
            )

        for widget in self.warning_frame.winfo_children():
            widget.destroy()

        depleted_books = [
            book for book in self.engine.books.values()
            if book.available_copies <= 0
        ]
        if depleted_books:
            for index, book in enumerate(depleted_books):
                row = tk.Frame(self.warning_frame, bg="#ffe5e5")
                row.pack(fill="x", padx=10, pady=(2, 2))
                tk.Label(
                    row,
                    text="\u26d1",
                    font=("Segoe UI", 18, "bold"),
                    fg="#c00000",
                    bg="#ffe5e5",
                ).pack(side="left", padx=(0, 8))
                tk.Label(
                    row,
                    text=f"STOCK DEPLETED: '{book.title}' ({book.id}) has 0 available copies.",
                    font=("Segoe UI", 14),
                    fg="#111111",
                    bg="#ffe5e5",
                    anchor="w",
                ).pack(side="left")
        else:
            tk.Label(
                self.warning_frame,
                text="\u2713  No threshold warnings.",
                font=("Segoe UI", 14),
                fg="#111111",
                bg="#ffe5e5",
                anchor="w",
            ).pack(fill="x", padx=12)

    def filter_books(self):
        kw = self.ent_book_search.get().strip()
        cat = self.cbo_book_cat.get()
        category = None if cat == "All" else cat

        results = self.search.search_books(keyword=kw, category=category)
        for item in self.tree_books.get_children():
            self.tree_books.delete(item)
        for b in results:
            self.tree_books.insert("", "end", values=(b.id, b.isbn, b.title, b.author, b.category, b.total_copies, b.available_copies, b.publication_year))

    def filter_members(self):
        kw = self.ent_member_search.get().strip()
        results = self.search.search_members(keyword=kw)
        for item in self.tree_members.get_children():
            self.tree_members.delete(item)
        for m in results:
            self.tree_members.insert("", "end", values=(m.id, m.name, m.tier, m.status, m.email, m.phone, f"${m.total_fines_due:.2f}"))

    def refresh_circulation_table(self):
        for item in self.tree_circ.get_children():
            self.tree_circ.delete(item)
        for iss in sorted(self.engine.issues.values(), key=lambda x: x.issue_date, reverse=True):
            b_title = self.engine.books[iss.book_id].title if iss.book_id in self.engine.books else iss.book_id
            m_name = self.engine.members[iss.member_id].name if iss.member_id in self.engine.members else iss.member_id
            self.tree_circ.insert("", "end", values=(iss.id, iss.book_id, b_title, iss.member_id, m_name, iss.due_date, iss.status, f"${iss.fine_amount:.2f}"))

    def refresh_analytics_view(self):
        summary = self.analytics.generate_executive_summary()
        self.txt_summary.delete("1.0", "end")
        chart = self.analytics.render_ascii_bar_chart(summary["catalog"]["categories"], max_width=30)

        report = (
            f"CAMPUSSOLVE LIBRARY EXECUTIVE REPORT\n"
            f"Generated: {summary['generated_at']}\n"
            f"{'='*60}\n\n"
            f"CATALOG INVENTORY:\n"
            f"  • Total Unique Titles : {summary['catalog']['total_titles']}\n"
            f"  • Total Physical Copies: {summary['catalog']['total_copies']}\n"
            f"  • Available On Shelf  : {summary['catalog']['available_copies']}\n"
            f"  • Currently Circulating: {summary['catalog']['borrowed_copies']} ({summary['catalog']['utilization_rate_pct']}%)\n\n"
            f"CIRCULATION & FINANCES:\n"
            f"  • Active Loans        : {summary['circulation']['active_loans']}\n"
            f"  • Overdue Loans       : {summary['circulation']['overdue_loans']} ({summary['circulation']['overdue_rate_pct']}%)\n"
            f"  • Total Fines Assessed: ${summary['financial']['total_fines_assessed']:.2f}\n"
            f"  • Total Fines Collected: ${summary['financial']['total_fines_paid']:.2f}\n"
            f"  • Total Fines Due     : ${summary['financial']['total_fines_outstanding']:.2f}\n\n"
            f"CATEGORY DISTRIBUTION:\n"
            f"{chart}\n"
        )
        self.txt_summary.insert("1.0", report)

    # ----------------- ACTION DIALOGS ----------------- #

    def open_add_book_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("Add New Book")
        dlg.geometry("400x420")

        fields = [
            ("Book ID:", "BK-"),
            ("ISBN:", "978-"),
            ("Title:", ""),
            ("Author:", ""),
            ("Category:", BOOK_CATEGORIES),
            ("Total Copies:", "3"),
            ("Publisher:", "Campus Academic Press"),
            ("Year:", "2024"),
        ]

        entries = {}
        for r, (label, default_val) in enumerate(fields):
            tk.Label(dlg, text=label).grid(row=r, column=0, sticky="w", padx=15, pady=5)
            if isinstance(default_val, list):
                cb = ttk.Combobox(dlg, values=default_val, state="readonly", width=23)
                cb.current(0)
                cb.grid(row=r, column=1, padx=15, pady=5)
                entries[label] = cb
            else:
                ent = ttk.Entry(dlg, width=25)
                ent.insert(0, default_val)
                ent.grid(row=r, column=1, padx=15, pady=5)
                entries[label] = ent

        def submit():
            try:
                self.engine.add_book(
                    book_id=entries["Book ID:"].get().strip(),
                    isbn=entries["ISBN:"].get().strip(),
                    title=entries["Title:"].get().strip(),
                    author=entries["Author:"].get().strip(),
                    category=entries["Category:"].get().strip(),
                    total_copies=int(entries["Total Copies:"].get().strip()),
                    publisher=entries["Publisher:"].get().strip(),
                    publication_year=int(entries["Year:"].get().strip()),
                )
                messagebox.showinfo("Success", "Book successfully added!")
                dlg.destroy()
                self.refresh_all_data()
            except ValidationError as e:
                messagebox.showerror("Validation Error", str(e))
            except Exception as e:
                messagebox.showerror("Error", f"Could not add book: {e}")

        tk.Button(dlg, text="Save Book", bg="#10b981", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", command=submit).grid(row=len(fields), column=0, columnspan=2, pady=20)

    def delete_selected_book(self):
        selected = self.tree_inventory.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a book to delete.")
            return
        book_id = self.tree_inventory.item(selected[0], "values")[0]
        if messagebox.askyesno("Confirm Delete", f"Delete book '{book_id}' from catalog?"):
            try:
                self.engine.delete_book(book_id)
                messagebox.showinfo("Deleted", f"Book '{book_id}' removed.")
                self.refresh_all_data()
            except ValidationError as e:
                messagebox.showerror("Delete Blocked", str(e))

    def open_add_member_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("Register New Member")
        dlg.geometry("400x320")

        fields = [
            ("Member ID:", "MEM-"),
            ("Name:", ""),
            ("Email:", "@campus.edu"),
            ("Phone:", "+1-555-"),
            ("Tier:", MEMBERSHIP_TIERS),
        ]
        entries = {}
        for r, (label, default_val) in enumerate(fields):
            tk.Label(dlg, text=label).grid(row=r, column=0, sticky="w", padx=15, pady=6)
            if isinstance(default_val, list):
                cb = ttk.Combobox(dlg, values=default_val, state="readonly", width=23)
                cb.current(0)
                cb.grid(row=r, column=1, padx=15, pady=6)
                entries[label] = cb
            else:
                ent = ttk.Entry(dlg, width=25)
                ent.insert(0, default_val)
                ent.grid(row=r, column=1, padx=15, pady=6)
                entries[label] = ent

        def submit():
            try:
                self.engine.add_member(
                    member_id=entries["Member ID:"].get().strip(),
                    name=entries["Name:"].get().strip(),
                    email=entries["Email:"].get().strip(),
                    phone=entries["Phone:"].get().strip(),
                    tier=entries["Tier:"].get().strip(),
                )
                messagebox.showinfo("Success", "Member registered successfully!")
                dlg.destroy()
                self.refresh_all_data()
            except ValidationError as e:
                messagebox.showerror("Validation Error", str(e))

        tk.Button(dlg, text="Register", bg="#10b981", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", command=submit).grid(row=len(fields), column=0, columnspan=2, pady=18)

    def pay_member_fine_dialog(self):
        m_id = simpledialog.askstring(
            "Pay Fine",
            "Enter member ID:",
        )
        if not m_id:
            return
        m_id = m_id.strip().upper()
        member = self.engine.members.get(m_id)
        if not member or member.total_fines_due <= 0:
            messagebox.showinfo("Zero Fines", f"Member '{m_id}' has no unpaid fines.")
            return

        amt = simpledialog.askfloat("Pay Fines", f"Outstanding fines: ${member.total_fines_due:.2f}\nEnter amount to pay ($):")
        if amt and amt > 0:
            try:
                m, paid = self.engine.pay_fine(m_id, amt)
                messagebox.showinfo("Payment Accepted", f"Paid: ${paid:.2f}. Remaining Balance: ${m.total_fines_due:.2f}")
                self.refresh_all_data()
            except ValidationError as e:
                messagebox.showerror("Payment Error", str(e))

    def open_issue_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("Issue Book")
        dlg.geometry("380x250")

        tk.Label(dlg, text="Book ID:").grid(row=0, column=0, sticky="w", padx=15, pady=10)
        ent_b = ttk.Entry(dlg, width=25)
        ent_b.grid(row=0, column=1, padx=15, pady=10)

        tk.Label(dlg, text="Member ID:").grid(row=1, column=0, sticky="w", padx=15, pady=10)
        ent_m = ttk.Entry(dlg, width=25)
        ent_m.grid(row=1, column=1, padx=15, pady=10)

        tk.Label(dlg, text="Notes:").grid(row=2, column=0, sticky="w", padx=15, pady=10)
        ent_notes = ttk.Entry(dlg, width=25)
        ent_notes.grid(row=2, column=1, padx=15, pady=10)

        def submit():
            b_id = ent_b.get().strip().upper()
            m_id = ent_m.get().strip().upper()
            notes = ent_notes.get().strip()
            try:
                iss = self.engine.issue_book(b_id, m_id, notes=notes)
                messagebox.showinfo("Issued", f"Book issued! Due Date: {iss.due_date}")
                dlg.destroy()
                self.refresh_all_data()
            except ValidationError as e:
                messagebox.showerror("Issue Blocked", str(e))

        tk.Button(dlg, text="Confirm Issue", bg="#3b82f6", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", command=submit).grid(row=3, column=0, columnspan=2, pady=15)

    def open_return_dialog(self):
        iss_id = simpledialog.askstring("Return Book", "Enter Issue ID to return:")
        if not iss_id:
            return
        iss_id = iss_id.strip().upper()

        if iss_id not in self.engine.issues:
            messagebox.showerror("Not Found", f"Issue record '{iss_id}' does not exist.")
            return

        pay_now = messagebox.askyesno("Fine Payment", "Pay overdue fine immediately (if any)?")
        try:
            iss, fine = self.engine.return_book(iss_id, pay_fine_now=pay_now)
            messagebox.showinfo("Returned", f"Book returned! Fine incurred: ${fine:.2f}")
            self.refresh_all_data()
        except ValidationError as e:
            messagebox.showerror("Return Error", str(e))

    def renew_selected_loan(self):
        iss_id = simpledialog.askstring(
            "Renew Loan",
            "Enter active Issue ID:",
        )
        if not iss_id:
            return
        iss_id = iss_id.strip().upper()
        try:
            updated = self.engine.renew_loan(iss_id, extra_days=14)
            messagebox.showinfo("Renewed", f"Loan extended! New Due Date: {updated.due_date}")
            self.refresh_all_data()
        except ValidationError as e:
            messagebox.showerror("Renewal Blocked", str(e))

    def export_reports(self):
        paths = self.exporter.export_all()
        messagebox.showinfo(
            "Export Complete",
            f"Successfully exported reports:\n\n"
            f"1. Markdown: {paths['markdown']}\n"
            f"2. CSV: {paths['csv']}\n"
            f"3. Text Audit: {paths['audit_text']}"
        )

    def open_search_dialog(self):
        keyword = simpledialog.askstring(
            "Search & View Books",
            "Enter title, author, ID, or category:",
        )
        if keyword is None:
            return
        results = self.search.search_books(keyword=keyword.strip())
        for item in self.tree_inventory.get_children():
            self.tree_inventory.delete(item)
        for book in results:
            status = "Available" if book.available_copies > 0 else "Depleted"
            tags = () if book.available_copies > 0 else ("depleted",)
            self.tree_inventory.insert(
                "",
                "end",
                values=(book.id, book.title, book.author, book.available_copies, status),
                tags=tags,
            )

    def bulk_import_books(self):
        file_path = filedialog.askopenfilename(
            title="Select Books CSV",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not file_path:
            return
        result = BulkImporter(self.engine).import_books_csv(Path(file_path))
        self.refresh_all_data()
        if not result["success"]:
            messagebox.showerror("Import Failed", result["message"])
            return
        messagebox.showinfo(
            "Bulk Import Complete",
            f"Processed: {result['total_rows']}\n"
            f"Imported: {result['imported_count']}\n"
            f"Errors: {result['error_count']}",
        )

    def view_issue_return_records(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("All Issue/Return Records")
        dialog.geometry("950x500")

        columns = ("Txn ID", "Book", "Member", "Issued", "Due Date", "Returned", "Status")
        tree = ttk.Treeview(dialog, columns=columns, show="headings")
        for column in columns:
            tree.heading(column, text=column)
            tree.column(column, width=125 if column not in ("Book", "Member") else 170)

        for issue in sorted(
            self.engine.issues.values(),
            key=lambda record: record.issue_date,
            reverse=True,
        ):
            tree.insert(
                "",
                "end",
                values=(
                    issue.id,
                    issue.book_id,
                    issue.member_id,
                    issue.issue_date,
                    issue.due_date,
                    issue.return_date or "-",
                    issue.status,
                ),
            )

        tree.pack(fill="both", expand=True, padx=12, pady=12)

    def save_and_exit(self):
        try:
            self.engine.storage.save_books(
                list(self.engine.books.values()),
                sync_csv=True,
            )
            self.engine.storage.save_members(
                list(self.engine.members.values()),
                sync_csv=True,
            )
            self.engine.storage.save_issues(
                list(self.engine.issues.values()),
                sync_csv=True,
            )
        except Exception as error:
            messagebox.showerror("Save Failed", str(error))
            return
        messagebox.showinfo("Saved", "All changes are saved.")
        self.root.destroy()


def run_gui_app(engine: Optional[LibraryEngine] = None):
    """Launch Tkinter GUI."""
    root = tk.Tk()
    eng = engine or LibraryEngine()
    app = LibraryGUI(root, eng)
    root.mainloop()


if __name__ == "__main__":
    run_gui_app()
