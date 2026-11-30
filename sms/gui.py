"""Tkinter desktop GUI for the Student Management System."""

from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

from sms.models import ATTENDANCE_STATUSES, Student
from sms.services import StudentManagementService, ValidationError


class StudentManagementApp(tk.Tk):
    """Desktop application managing student records, attendance, and results."""

    def __init__(self, service: StudentManagementService | None = None) -> None:
        super().__init__()
        self.service = service or StudentManagementService()
        self.title("Student Management System")
        self.geometry("1120x720")
        self.minsize(960, 620)
        self.configure(bg="#f4f6f9")

        self.selected_student_id: int | None = None
        self.selected_result_id: int | None = None
        self.student_lookup: dict[str, Student] = {}
        self.pending_attendance: dict[int, str] = {}

        self._configure_styles()
        self._build_layout()
        self.refresh_all()

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure("TFrame", background="#f4f6f9")
        style.configure("Card.TFrame", background="#ffffff", relief="solid", borderwidth=1)
        style.configure("TLabel", background="#f4f6f9", foreground="#1e293b", font=("Segoe UI", 10))
        style.configure(
            "Header.TLabel",
            background="#1e293b",
            foreground="#ffffff",
            font=("Segoe UI", 15, "bold"),
            padding=(16, 12),
        )
        style.configure(
            "CardTitle.TLabel",
            background="#ffffff",
            foreground="#64748b",
            font=("Segoe UI", 9, "bold"),
        )
        style.configure(
            "CardValue.TLabel",
            background="#ffffff",
            foreground="#0f172a",
            font=("Segoe UI", 18, "bold"),
        )
        style.configure("Section.TLabel", font=("Segoe UI", 11, "bold"), foreground="#0f172a")
        style.configure("TButton", font=("Segoe UI", 9, "bold"), padding=(10, 5))
        style.configure("Treeview", font=("Segoe UI", 9), rowheight=26)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def _build_layout(self) -> None:
        header = ttk.Label(
            self,
            text="Student Management System — Records, Attendance & Results",
            style="Header.TLabel",
            anchor="w",
        )
        header.pack(fill="x")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=10)

        self.dashboard_tab = ttk.Frame(self.notebook, padding=12)
        self.students_tab = ttk.Frame(self.notebook, padding=12)
        self.attendance_tab = ttk.Frame(self.notebook, padding=12)
        self.results_tab = ttk.Frame(self.notebook, padding=12)

        self.notebook.add(self.dashboard_tab, text="  Dashboard  ")
        self.notebook.add(self.students_tab, text="  Students  ")
        self.notebook.add(self.attendance_tab, text="  Attendance  ")
        self.notebook.add(self.results_tab, text="  Results & Report Cards  ")

        self._build_dashboard_tab()
        self._build_students_tab()
        self._build_attendance_tab()
        self._build_results_tab()

    # ------------------------------------------------------------------
    # Dashboard Tab
    # ------------------------------------------------------------------
    def _build_dashboard_tab(self) -> None:
        cards_frame = ttk.Frame(self.dashboard_tab)
        cards_frame.pack(fill="x", pady=(0, 14))

        self.stat_vars: dict[str, tk.StringVar] = {}
        card_defs = [
            ("total_students", "Total Students"),
            ("departments", "Departments"),
            ("avg_attendance", "Avg Attendance"),
            ("low_attendance_count", "Low Attendance (<75%)"),
            ("avg_score", "Avg Exam Score"),
            ("pass_rate", "Subject Pass Rate"),
        ]
        for idx, (key, title) in enumerate(card_defs):
            cards_frame.columnconfigure(idx, weight=1)
            card = ttk.Frame(cards_frame, style="Card.TFrame", padding=12)
            card.grid(row=0, column=idx, sticky="nsew", padx=4)
            ttk.Label(card, text=title, style="CardTitle.TLabel").pack(anchor="w")
            var = tk.StringVar(value="0")
            self.stat_vars[key] = var
            ttk.Label(card, textvariable=var, style="CardValue.TLabel").pack(
                anchor="w", pady=(4, 0)
            )

        actions = ttk.Frame(self.dashboard_tab)
        actions.pack(fill="x", pady=(0, 12))
        ttk.Button(actions, text="Refresh Dashboard", command=self.refresh_all).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(actions, text="Load Sample Data", command=self._handle_seed_data).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(actions, text="Export Students CSV", command=self._handle_export_students).pack(
            side="left"
        )

        ttk.Label(
            self.dashboard_tab,
            text="Low Attendance Alerts (Below 75%)",
            style="Section.TLabel",
        ).pack(anchor="w", pady=(6, 6))

        cols = ("roll_no", "name", "department", "total", "present", "absent", "pct")
        self.low_att_tree = ttk.Treeview(
            self.dashboard_tab, columns=cols, show="headings", height=12
        )
        headings = {
            "roll_no": ("Roll No", 100),
            "name": ("Student Name", 220),
            "department": ("Department", 180),
            "total": ("Total Classes", 110),
            "present": ("Present+Late", 110),
            "absent": ("Absent", 90),
            "pct": ("Attendance %", 120),
        }
        for col, (text, width) in headings.items():
            self.low_att_tree.heading(col, text=text)
            self.low_att_tree.column(col, width=width, anchor="center" if col != "name" else "w")
        self.low_att_tree.pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    # Students Tab
    # ------------------------------------------------------------------
    def _build_students_tab(self) -> None:
        top_pane = ttk.Frame(self.students_tab)
        top_pane.pack(fill="x", pady=(0, 10))

        form = ttk.LabelFrame(top_pane, text="Student Details", padding=10)
        form.pack(fill="x")

        self.stu_roll_var = tk.StringVar()
        self.stu_name_var = tk.StringVar()
        self.stu_dept_var = tk.StringVar()
        self.stu_sem_var = tk.StringVar(value="1")
        self.stu_email_var = tk.StringVar()
        self.stu_phone_var = tk.StringVar()

        fields = [
            ("Roll No*", self.stu_roll_var, 0, 0),
            ("Full Name*", self.stu_name_var, 0, 2),
            ("Department*", self.stu_dept_var, 0, 4),
            ("Semester (1-12)*", self.stu_sem_var, 1, 0),
            ("Email", self.stu_email_var, 1, 2),
            ("Phone", self.stu_phone_var, 1, 4),
        ]
        for label, var, row, col in fields:
            ttk.Label(form, text=label).grid(row=row, column=col, sticky="w", padx=6, pady=4)
            ttk.Entry(form, textvariable=var, width=24).grid(
                row=row, column=col + 1, sticky="ew", padx=6, pady=4
            )
        for c in (1, 3, 5):
            form.columnconfigure(c, weight=1)

        btn_row = ttk.Frame(form)
        btn_row.grid(row=2, column=0, columnspan=6, sticky="w", pady=(8, 2))
        ttk.Button(btn_row, text="Add Student", command=self._handle_add_student).pack(
            side="left", padx=(0, 6)
        )
        ttk.Button(btn_row, text="Update Selected", command=self._handle_update_student).pack(
            side="left", padx=(0, 6)
        )
        ttk.Button(btn_row, text="Delete Selected", command=self._handle_delete_student).pack(
            side="left", padx=(0, 6)
        )
        ttk.Button(btn_row, text="Clear Form", command=self._clear_student_form).pack(side="left")

        filter_bar = ttk.Frame(self.students_tab)
        filter_bar.pack(fill="x", pady=(4, 8))
        ttk.Label(filter_bar, text="Search:").pack(side="left", padx=(0, 6))
        self.stu_search_var = tk.StringVar()
        search_entry = ttk.Entry(filter_bar, textvariable=self.stu_search_var, width=30)
        search_entry.pack(side="left", padx=(0, 12))
        search_entry.bind("<KeyRelease>", lambda _e: self.refresh_students())

        ttk.Label(filter_bar, text="Department:").pack(side="left", padx=(0, 6))
        self.stu_dept_filter_var = tk.StringVar(value="All")
        self.stu_dept_filter_cb = ttk.Combobox(
            filter_bar, textvariable=self.stu_dept_filter_var, state="readonly", width=22
        )
        self.stu_dept_filter_cb.pack(side="left", padx=(0, 8))
        self.stu_dept_filter_cb.bind("<<ComboboxSelected>>", lambda _e: self.refresh_students())

        cols = ("id", "roll_no", "name", "department", "semester", "email", "phone")
        self.students_tree = ttk.Treeview(
            self.students_tab, columns=cols, show="headings", selectmode="browse"
        )
        col_cfg = {
            "id": ("ID", 50, "center"),
            "roll_no": ("Roll No", 100, "center"),
            "name": ("Name", 200, "w"),
            "department": ("Department", 170, "w"),
            "semester": ("Sem", 60, "center"),
            "email": ("Email", 210, "w"),
            "phone": ("Phone", 130, "center"),
        }
        for c, (text, w, anchor) in col_cfg.items():
            self.students_tree.heading(c, text=text)
            self.students_tree.column(c, width=w, anchor=anchor)
        self.students_tree.pack(fill="both", expand=True)
        self.students_tree.bind("<<TreeviewSelect>>", self._on_student_select)

    # ------------------------------------------------------------------
    # Attendance Tab
    # ------------------------------------------------------------------
    def _build_attendance_tab(self) -> None:
        controls = ttk.Frame(self.attendance_tab)
        controls.pack(fill="x", pady=(0, 10))

        self.att_date_var = tk.StringVar(value=date.today().isoformat())
        self.att_subject_var = tk.StringVar(value="Core")

        ttk.Label(controls, text="Date (YYYY-MM-DD):").pack(side="left", padx=(0, 6))
        ttk.Entry(controls, textvariable=self.att_date_var, width=14).pack(
            side="left", padx=(0, 12)
        )
        ttk.Label(controls, text="Subject:").pack(side="left", padx=(0, 6))
        ttk.Entry(controls, textvariable=self.att_subject_var, width=18).pack(
            side="left", padx=(0, 12)
        )
        ttk.Button(controls, text="Load Date/Subject", command=self.refresh_attendance).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(controls, text="Mark All Present", command=self._mark_all_present).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(controls, text="Save Attendance", command=self._save_attendance).pack(
            side="left"
        )

        split = ttk.PanedWindow(self.attendance_tab, orient="horizontal")
        split.pack(fill="both", expand=True)

        left_frame = ttk.LabelFrame(split, text="Daily Marking", padding=8)
        right_frame = ttk.LabelFrame(split, text="Overall Attendance Summary", padding=8)
        split.add(left_frame, weight=1)
        split.add(right_frame, weight=1)

        quick_btns = ttk.Frame(left_frame)
        quick_btns.pack(fill="x", pady=(0, 6))
        for status in ATTENDANCE_STATUSES:
            ttk.Button(
                quick_btns,
                text=f"Set {status}",
                command=lambda s=status: self._set_selected_attendance_status(s),
            ).pack(side="left", padx=(0, 6))

        self.att_mark_tree = ttk.Treeview(
            left_frame,
            columns=("id", "roll_no", "name", "department", "status"),
            show="headings",
            selectmode="extended",
        )
        for col, text, w in [
            ("id", "ID", 45),
            ("roll_no", "Roll No", 90),
            ("name", "Name", 160),
            ("department", "Department", 120),
            ("status", "Status", 90),
        ]:
            self.att_mark_tree.heading(col, text=text)
            self.att_mark_tree.column(col, width=w, anchor="center" if col != "name" else "w")
        self.att_mark_tree.pack(fill="both", expand=True)

        self.att_summary_tree = ttk.Treeview(
            right_frame,
            columns=("roll_no", "name", "total", "present", "absent", "pct", "alert"),
            show="headings",
        )
        for col, text, w in [
            ("roll_no", "Roll No", 80),
            ("name", "Name", 140),
            ("total", "Total", 55),
            ("present", "Pres+Late", 75),
            ("absent", "Absent", 60),
            ("pct", "%", 65),
            ("alert", "Alert", 65),
        ]:
            self.att_summary_tree.heading(col, text=text)
            self.att_summary_tree.column(col, width=w, anchor="center" if col != "name" else "w")
        self.att_summary_tree.pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    # Results & Report Cards Tab
    # ------------------------------------------------------------------
    def _build_results_tab(self) -> None:
        form = ttk.LabelFrame(self.results_tab, text="Add / Update Subject Result", padding=10)
        form.pack(fill="x", pady=(0, 10))

        self.res_student_var = tk.StringVar()
        self.res_exam_var = tk.StringVar(value="Midterm")
        self.res_subject_var = tk.StringVar()
        self.res_marks_var = tk.StringVar()
        self.res_max_var = tk.StringVar(value="100")

        ttk.Label(form, text="Student*").grid(row=0, column=0, sticky="w", padx=6, pady=4)
        self.res_student_cb = ttk.Combobox(
            form, textvariable=self.res_student_var, state="readonly", width=28
        )
        self.res_student_cb.grid(row=0, column=1, sticky="ew", padx=6, pady=4)
        self.res_student_cb.bind("<<ComboboxSelected>>", lambda _e: self.refresh_report_card())

        ttk.Label(form, text="Exam Name*").grid(row=0, column=2, sticky="w", padx=6, pady=4)
        ttk.Entry(form, textvariable=self.res_exam_var, width=18).grid(
            row=0, column=3, sticky="ew", padx=6, pady=4
        )

        ttk.Label(form, text="Subject*").grid(row=0, column=4, sticky="w", padx=6, pady=4)
        ttk.Entry(form, textvariable=self.res_subject_var, width=22).grid(
            row=0, column=5, sticky="ew", padx=6, pady=4
        )

        ttk.Label(form, text="Marks Obtained*").grid(row=1, column=0, sticky="w", padx=6, pady=4)
        ttk.Entry(form, textvariable=self.res_marks_var, width=16).grid(
            row=1, column=1, sticky="ew", padx=6, pady=4
        )

        ttk.Label(form, text="Max Marks*").grid(row=1, column=2, sticky="w", padx=6, pady=4)
        ttk.Entry(form, textvariable=self.res_max_var, width=16).grid(
            row=1, column=3, sticky="ew", padx=6, pady=4
        )

        btn_box = ttk.Frame(form)
        btn_box.grid(row=1, column=4, columnspan=2, sticky="w", padx=6, pady=4)
        ttk.Button(btn_box, text="Save Result", command=self._handle_save_result).pack(
            side="left", padx=(0, 6)
        )
        ttk.Button(btn_box, text="Delete Selected", command=self._handle_delete_result).pack(
            side="left", padx=(0, 6)
        )
        ttk.Button(
            btn_box, text="Export Report Card CSV", command=self._handle_export_report_card
        ).pack(side="left")

        for c in (1, 3, 5):
            form.columnconfigure(c, weight=1)

        split = ttk.PanedWindow(self.results_tab, orient="horizontal")
        split.pack(fill="both", expand=True)

        all_res_frame = ttk.LabelFrame(split, text="All Recorded Results", padding=8)
        card_frame = ttk.LabelFrame(split, text="Selected Student Report Card", padding=8)
        split.add(all_res_frame, weight=3)
        split.add(card_frame, weight=2)

        self.results_tree = ttk.Treeview(
            all_res_frame,
            columns=("id", "roll_no", "name", "exam", "subject", "marks", "pct", "grade", "status"),
            show="headings",
            selectmode="browse",
        )
        for col, text, w in [
            ("id", "ID", 40),
            ("roll_no", "Roll No", 80),
            ("name", "Student", 130),
            ("exam", "Exam", 80),
            ("subject", "Subject", 120),
            ("marks", "Marks", 85),
            ("pct", "%", 65),
            ("grade", "Grade", 55),
            ("status", "Status", 65),
        ]:
            self.results_tree.heading(col, text=text)
            self.results_tree.column(
                col, width=w, anchor="center" if col not in ("name", "subject") else "w"
            )
        self.results_tree.pack(fill="both", expand=True)
        self.results_tree.bind("<<TreeviewSelect>>", self._on_result_select)

        self.report_card_text = tk.Text(
            card_frame,
            wrap="word",
            font=("Consolas", 10),
            bg="#ffffff",
            fg="#0f172a",
            relief="flat",
            padx=10,
            pady=10,
            state="disabled",
        )
        self.report_card_text.pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    # Refreshers
    # ------------------------------------------------------------------
    def refresh_all(self) -> None:
        self.refresh_students()
        self.refresh_attendance()
        self.refresh_results()
        self.refresh_dashboard()

    def refresh_dashboard(self) -> None:
        stats = self.service.get_dashboard_stats()
        self.stat_vars["total_students"].set(str(stats["total_students"]))
        self.stat_vars["departments"].set(str(stats["departments"]))
        self.stat_vars["avg_attendance"].set(f"{stats['avg_attendance']:.1f}%")
        self.stat_vars["low_attendance_count"].set(str(stats["low_attendance_count"]))
        self.stat_vars["avg_score"].set(f"{stats['avg_score']:.1f}%")
        self.stat_vars["pass_rate"].set(f"{stats['pass_rate']:.1f}%")

        for item in self.low_att_tree.get_children():
            self.low_att_tree.delete(item)
        for s in stats["low_attendance_students"]:
            self.low_att_tree.insert(
                "",
                "end",
                values=(
                    s.roll_no,
                    s.student_name,
                    s.department,
                    s.total_classes,
                    s.present_count + s.late_count,
                    s.absent_count,
                    f"{s.attendance_percentage:.1f}%",
                ),
            )

    def refresh_students(self) -> None:
        departments = ["All"] + self.service.list_departments()
        self.stu_dept_filter_cb["values"] = departments
        if self.stu_dept_filter_var.get() not in departments:
            self.stu_dept_filter_var.set("All")

        students = self.service.list_students(
            query=self.stu_search_var.get(),
            department=self.stu_dept_filter_var.get(),
        )
        for item in self.students_tree.get_children():
            self.students_tree.delete(item)
        for s in students:
            self.students_tree.insert(
                "",
                "end",
                values=(s.id, s.roll_no, s.name, s.department, s.semester, s.email, s.phone),
            )

        # Keep student combobox in Results tab synced with full roster
        all_students = self.service.list_students()
        self.student_lookup = {f"{s.roll_no} - {s.name}": s for s in all_students}
        labels = list(self.student_lookup.keys())
        self.res_student_cb["values"] = labels
        if labels and self.res_student_var.get() not in self.student_lookup:
            self.res_student_var.set(labels[0])
        elif not labels:
            self.res_student_var.set("")

    def refresh_attendance(self) -> None:
        students = self.service.list_students()
        existing: dict[int, str] = {}
        try:
            records = self.service.list_attendance(
                attendance_date=self.att_date_var.get(),
                subject=self.att_subject_var.get(),
            )
            existing = {r.student_id: r.status for r in records}
        except ValidationError:
            pass

        self.pending_attendance = {s.id: existing.get(s.id, "Present") for s in students}
        for item in self.att_mark_tree.get_children():
            self.att_mark_tree.delete(item)
        for s in students:
            self.att_mark_tree.insert(
                "",
                "end",
                iid=str(s.id),
                values=(s.id, s.roll_no, s.name, s.department, self.pending_attendance[s.id]),
            )

        for item in self.att_summary_tree.get_children():
            self.att_summary_tree.delete(item)
        for summary in self.service.get_attendance_summary():
            pct_str = f"{summary.attendance_percentage:.1f}%" if summary.total_classes else "N/A"
            alert = "LOW" if summary.is_low_attendance else "OK"
            self.att_summary_tree.insert(
                "",
                "end",
                values=(
                    summary.roll_no,
                    summary.student_name,
                    summary.total_classes,
                    summary.present_count + summary.late_count,
                    summary.absent_count,
                    pct_str,
                    alert,
                ),
            )

    def refresh_results(self) -> None:
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        for r in self.service.list_results():
            self.results_tree.insert(
                "",
                "end",
                values=(
                    r.id,
                    r.roll_no,
                    r.student_name,
                    r.exam_name,
                    r.subject,
                    f"{r.marks_obtained:g}/{r.max_marks:g}",
                    f"{r.percentage:.1f}%",
                    r.grade,
                    "PASS" if r.passed else "FAIL",
                ),
            )
        self.refresh_report_card()

    def refresh_report_card(self) -> None:
        label = self.res_student_var.get()
        student = self.student_lookup.get(label)
        self.report_card_text.configure(state="normal")
        self.report_card_text.delete("1.0", "end")

        if not student:
            self.report_card_text.insert("end", "Select a student to view their report card.")
            self.report_card_text.configure(state="disabled")
            return

        card = self.service.get_report_card(student.id)
        lines = [
            f"REPORT CARD: {card.student.name} ({card.student.roll_no})",
            f"Department : {card.student.department} | Semester {card.student.semester}",
            f"Attendance : {card.attendance_summary.attendance_percentage:.1f}% "
            f"({card.attendance_summary.present_count + card.attendance_summary.late_count}/"
            f"{card.attendance_summary.total_classes} classes)",
            "-" * 54,
        ]
        if not card.results:
            lines.append("No exam results recorded yet.")
        else:
            lines.append(f"{'Exam':<10} {'Subject':<18} {'Marks':<10} {'%':<7} {'Grd'}")
            lines.append("-" * 54)
            for r in card.results:
                marks_str = f"{r.marks_obtained:g}/{r.max_marks:g}"
                lines.append(
                    f"{r.exam_name[:10]:<10} {r.subject[:18]:<18} {marks_str:<10} "
                    f"{r.percentage:<6.1f} {r.grade}"
                )
            lines.extend(
                [
                    "-" * 54,
                    f"Total Marks : {card.total_obtained:g} / {card.total_max:g}",
                    f"Percentage  : {card.overall_percentage:.2f}%",
                    f"Overall Grd : {card.overall_grade}  |  GPA (4.0): {card.gpa:.2f}",
                    f"Final Status: {card.overall_status}",
                ]
            )
        self.report_card_text.insert("end", "\n".join(lines))
        self.report_card_text.configure(state="disabled")

    # ------------------------------------------------------------------
    # Event Handlers
    # ------------------------------------------------------------------
    def _on_student_select(self, _event: object) -> None:
        selection = self.students_tree.selection()
        if not selection:
            return
        values = self.students_tree.item(selection[0], "values")
        self.selected_student_id = int(values[0])
        self.stu_roll_var.set(values[1])
        self.stu_name_var.set(values[2])
        self.stu_dept_var.set(values[3])
        self.stu_sem_var.set(str(values[4]))
        self.stu_email_var.set(values[5])
        self.stu_phone_var.set(values[6])

    def _clear_student_form(self) -> None:
        self.selected_student_id = None
        self.stu_roll_var.set("")
        self.stu_name_var.set("")
        self.stu_dept_var.set("")
        self.stu_sem_var.set("1")
        self.stu_email_var.set("")
        self.stu_phone_var.set("")
        self.students_tree.selection_remove(self.students_tree.selection())

    def _handle_add_student(self) -> None:
        try:
            sem = int(self.stu_sem_var.get())
            self.service.add_student(
                roll_no=self.stu_roll_var.get(),
                name=self.stu_name_var.get(),
                department=self.stu_dept_var.get(),
                semester=sem,
                email=self.stu_email_var.get(),
                phone=self.stu_phone_var.get(),
            )
            self._clear_student_form()
            self.refresh_all()
        except (ValidationError, ValueError) as exc:
            messagebox.showerror("Validation Error", str(exc))

    def _handle_update_student(self) -> None:
        if self.selected_student_id is None:
            messagebox.showwarning("No Selection", "Select a student from the table first.")
            return
        try:
            sem = int(self.stu_sem_var.get())
            self.service.update_student(
                student_id=self.selected_student_id,
                roll_no=self.stu_roll_var.get(),
                name=self.stu_name_var.get(),
                department=self.stu_dept_var.get(),
                semester=sem,
                email=self.stu_email_var.get(),
                phone=self.stu_phone_var.get(),
            )
            self._clear_student_form()
            self.refresh_all()
        except (ValidationError, ValueError) as exc:
            messagebox.showerror("Validation Error", str(exc))

    def _handle_delete_student(self) -> None:
        if self.selected_student_id is None:
            messagebox.showwarning("No Selection", "Select a student to delete.")
            return
        if not messagebox.askyesno(
            "Confirm Delete",
            "Delete this student and all their attendance and result records?",
        ):
            return
        try:
            self.service.delete_student(self.selected_student_id)
            self._clear_student_form()
            self.refresh_all()
        except ValidationError as exc:
            messagebox.showerror("Error", str(exc))

    def _set_selected_attendance_status(self, status: str) -> None:
        selected = self.att_mark_tree.selection()
        if not selected:
            messagebox.showinfo("Select Rows", "Select one or more students in the Daily Marking list.")
            return
        for iid in selected:
            sid = int(iid)
            self.pending_attendance[sid] = status
            vals = list(self.att_mark_tree.item(iid, "values"))
            vals[4] = status
            self.att_mark_tree.item(iid, values=vals)

    def _mark_all_present(self) -> None:
        for iid in self.att_mark_tree.get_children():
            sid = int(iid)
            self.pending_attendance[sid] = "Present"
            vals = list(self.att_mark_tree.item(iid, "values"))
            vals[4] = "Present"
            self.att_mark_tree.item(iid, values=vals)

    def _save_attendance(self) -> None:
        if not self.pending_attendance:
            messagebox.showinfo("No Students", "Add students before marking attendance.")
            return
        try:
            count = self.service.mark_bulk_attendance(
                list(self.pending_attendance.items()),
                attendance_date=self.att_date_var.get(),
                subject=self.att_subject_var.get(),
            )
            self.refresh_all()
            messagebox.showinfo("Saved", f"Saved attendance for {count} student(s).")
        except ValidationError as exc:
            messagebox.showerror("Validation Error", str(exc))

    def _on_result_select(self, _event: object) -> None:
        sel = self.results_tree.selection()
        if not sel:
            self.selected_result_id = None
            return
        values = self.results_tree.item(sel[0], "values")
        self.selected_result_id = int(values[0])

    def _handle_save_result(self) -> None:
        student = self.student_lookup.get(self.res_student_var.get())
        if not student:
            messagebox.showwarning("No Student", "Please select a student.")
            return
        try:
            marks = float(self.res_marks_var.get())
            max_marks = float(self.res_max_var.get())
            self.service.add_or_update_result(
                student_id=student.id,
                subject=self.res_subject_var.get(),
                marks_obtained=marks,
                max_marks=max_marks,
                exam_name=self.res_exam_var.get(),
            )
            self.res_subject_var.set("")
            self.res_marks_var.set("")
            self.refresh_all()
        except (ValidationError, ValueError) as exc:
            messagebox.showerror("Validation Error", str(exc))

    def _handle_delete_result(self) -> None:
        if self.selected_result_id is None:
            messagebox.showwarning("No Selection", "Select a result row to delete.")
            return
        try:
            self.service.delete_result(self.selected_result_id)
            self.selected_result_id = None
            self.refresh_all()
        except ValidationError as exc:
            messagebox.showerror("Error", str(exc))

    def _handle_seed_data(self) -> None:
        inserted = self.service.seed_sample_data()
        if inserted:
            self.refresh_all()
            messagebox.showinfo("Sample Data", "Loaded 5 sample students with attendance & results.")
        else:
            messagebox.showinfo("Sample Data", "Database already contains student records.")

    def _handle_export_students(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="students.csv",
        )
        if path:
            self.service.export_students_csv(path)
            messagebox.showinfo("Exported", f"Students exported to {path}")

    def _handle_export_report_card(self) -> None:
        student = self.student_lookup.get(self.res_student_var.get())
        if not student:
            messagebox.showwarning("No Student", "Select a student first.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"report_card_{student.roll_no}.csv",
        )
        if path:
            self.service.export_report_card_csv(student.id, path)
            messagebox.showinfo("Exported", f"Report card exported to {path}")


def launch_gui(service: StudentManagementService | None = None) -> None:
    app = StudentManagementApp(service=service)
    app.mainloop()
