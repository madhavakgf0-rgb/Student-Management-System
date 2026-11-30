"""Business logic and data access layer for the Student Management System."""

from __future__ import annotations

import csv
import sqlite3
from datetime import date, datetime
from pathlib import Path

from sms.db import DEFAULT_DB_PATH, get_connection, init_db
from sms.models import (
    ATTENDANCE_STATUSES,
    LOW_ATTENDANCE_THRESHOLD,
    PASS_PERCENTAGE_THRESHOLD,
    AttendanceRecord,
    AttendanceSummary,
    ReportCard,
    ResultRecord,
    Student,
    calculate_grade,
)


class ValidationError(ValueError):
    """Raised when user input fails domain validation."""


def _validate_non_empty(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValidationError(f"{field_name} cannot be empty.")
    return cleaned


def _validate_date(date_str: str) -> str:
    cleaned = _validate_non_empty(date_str, "Date")
    try:
        datetime.strptime(cleaned, "%Y-%m-%d")
    except ValueError as exc:
        raise ValidationError("Date must be in YYYY-MM-DD format.") from exc
    return cleaned


def _row_to_student(row: sqlite3.Row) -> Student:
    return Student(
        id=row["id"],
        roll_no=row["roll_no"],
        name=row["name"],
        email=row["email"],
        phone=row["phone"],
        department=row["department"],
        semester=row["semester"],
        created_at=row["created_at"],
    )


def _row_to_result(row: sqlite3.Row) -> ResultRecord:
    marks = float(row["marks_obtained"])
    max_marks = float(row["max_marks"])
    pct = round((marks / max_marks) * 100.0, 2) if max_marks > 0 else 0.0
    grade, points = calculate_grade(pct)
    return ResultRecord(
        id=row["id"],
        student_id=row["student_id"],
        roll_no=row["roll_no"],
        student_name=row["student_name"],
        subject=row["subject"],
        exam_name=row["exam_name"],
        marks_obtained=marks,
        max_marks=max_marks,
        percentage=pct,
        grade=grade,
        grade_points=points,
        passed=pct >= PASS_PERCENTAGE_THRESHOLD,
    )


class StudentManagementService:
    """High-level operations for managing students, attendance, and results."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        init_db(self.db_path)

    # ------------------------------------------------------------------
    # Student Records
    # ------------------------------------------------------------------
    def add_student(
        self,
        roll_no: str,
        name: str,
        department: str,
        semester: int = 1,
        email: str = "",
        phone: str = "",
    ) -> Student:
        roll = _validate_non_empty(roll_no, "Roll number").upper()
        full_name = _validate_non_empty(name, "Student name")
        dept = _validate_non_empty(department, "Department")
        if not (1 <= int(semester) <= 12):
            raise ValidationError("Semester must be between 1 and 12.")

        try:
            with get_connection(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO students (roll_no, name, email, phone, department, semester)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (roll, full_name, email.strip(), phone.strip(), dept, int(semester)),
                )
                row = conn.execute(
                    "SELECT * FROM students WHERE id = ?", (cursor.lastrowid,)
                ).fetchone()
                return _row_to_student(row)
        except sqlite3.IntegrityError as exc:
            raise ValidationError(f"Roll number '{roll}' already exists.") from exc

    def update_student(
        self,
        student_id: int,
        roll_no: str,
        name: str,
        department: str,
        semester: int,
        email: str = "",
        phone: str = "",
    ) -> Student:
        roll = _validate_non_empty(roll_no, "Roll number").upper()
        full_name = _validate_non_empty(name, "Student name")
        dept = _validate_non_empty(department, "Department")
        if not (1 <= int(semester) <= 12):
            raise ValidationError("Semester must be between 1 and 12.")

        try:
            with get_connection(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    UPDATE students
                    SET roll_no = ?, name = ?, email = ?, phone = ?, department = ?, semester = ?
                    WHERE id = ?
                    """,
                    (roll, full_name, email.strip(), phone.strip(), dept, int(semester), student_id),
                )
                if cursor.rowcount == 0:
                    raise ValidationError(f"Student ID {student_id} not found.")
                row = conn.execute(
                    "SELECT * FROM students WHERE id = ?", (student_id,)
                ).fetchone()
                return _row_to_student(row)
        except sqlite3.IntegrityError as exc:
            raise ValidationError(f"Roll number '{roll}' already exists.") from exc

    def delete_student(self, student_id: int) -> None:
        with get_connection(self.db_path) as conn:
            cursor = conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
            if cursor.rowcount == 0:
                raise ValidationError(f"Student ID {student_id} not found.")

    def get_student(self, student_id: int) -> Student | None:
        with get_connection(self.db_path) as conn:
            row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
            return _row_to_student(row) if row else None

    def get_student_by_roll(self, roll_no: str) -> Student | None:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM students WHERE roll_no = ?", (roll_no.strip().upper(),)
            ).fetchone()
            return _row_to_student(row) if row else None

    def list_students(self, query: str = "", department: str = "") -> list[Student]:
        sql = "SELECT * FROM students WHERE 1=1"
        params: list[object] = []
        if query.strip():
            like = f"%{query.strip()}%"
            sql += " AND (roll_no LIKE ? OR name LIKE ? OR email LIKE ? OR department LIKE ?)"
            params.extend([like, like, like, like])
        if department.strip() and department.strip().lower() != "all":
            sql += " AND LOWER(department) = LOWER(?)"
            params.append(department.strip())
        sql += " ORDER BY roll_no ASC"

        with get_connection(self.db_path) as conn:
            rows = conn.execute(sql, params).fetchall()
            return [_row_to_student(r) for r in rows]

    def list_departments(self) -> list[str]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                "SELECT DISTINCT department FROM students ORDER BY department ASC"
            ).fetchall()
            return [r["department"] for r in rows]

    # ------------------------------------------------------------------
    # Attendance
    # ------------------------------------------------------------------
    def mark_attendance(
        self,
        student_id: int,
        attendance_date: str,
        status: str,
        subject: str = "General",
    ) -> None:
        valid_date = _validate_date(attendance_date)
        valid_subject = _validate_non_empty(subject, "Subject")
        normalized_status = status.strip().capitalize()
        if normalized_status not in ATTENDANCE_STATUSES:
            raise ValidationError(
                f"Invalid attendance status '{status}'. Must be one of {ATTENDANCE_STATUSES}."
            )

        with get_connection(self.db_path) as conn:
            student = conn.execute(
                "SELECT id FROM students WHERE id = ?", (student_id,)
            ).fetchone()
            if not student:
                raise ValidationError(f"Student ID {student_id} not found.")

            conn.execute(
                """
                INSERT INTO attendance (student_id, date, subject, status)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(student_id, date, subject)
                DO UPDATE SET status = excluded.status
                """,
                (student_id, valid_date, valid_subject, normalized_status),
            )

    def mark_bulk_attendance(
        self,
        records: list[tuple[int, str]],
        attendance_date: str,
        subject: str = "General",
    ) -> int:
        """Mark attendance for multiple (student_id, status) pairs in one transaction."""
        valid_date = _validate_date(attendance_date)
        valid_subject = _validate_non_empty(subject, "Subject")
        cleaned: list[tuple[int, str, str, str]] = []
        for student_id, status in records:
            normalized_status = status.strip().capitalize()
            if normalized_status not in ATTENDANCE_STATUSES:
                raise ValidationError(
                    f"Invalid attendance status '{status}' for student ID {student_id}."
                )
            cleaned.append((student_id, valid_date, valid_subject, normalized_status))

        with get_connection(self.db_path) as conn:
            conn.executemany(
                """
                INSERT INTO attendance (student_id, date, subject, status)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(student_id, date, subject)
                DO UPDATE SET status = excluded.status
                """,
                cleaned,
            )
        return len(cleaned)

    def list_attendance(
        self,
        attendance_date: str = "",
        subject: str = "",
        student_id: int | None = None,
    ) -> list[AttendanceRecord]:
        sql = """
            SELECT a.id, a.student_id, s.roll_no, s.name AS student_name,
                   a.date, a.subject, a.status
            FROM attendance a
            JOIN students s ON s.id = a.student_id
            WHERE 1=1
        """
        params: list[object] = []
        if attendance_date.strip():
            sql += " AND a.date = ?"
            params.append(_validate_date(attendance_date))
        if subject.strip():
            sql += " AND LOWER(a.subject) = LOWER(?)"
            params.append(subject.strip())
        if student_id is not None:
            sql += " AND a.student_id = ?"
            params.append(student_id)
        sql += " ORDER BY a.date DESC, s.roll_no ASC, a.subject ASC"

        with get_connection(self.db_path) as conn:
            rows = conn.execute(sql, params).fetchall()
            return [
                AttendanceRecord(
                    id=r["id"],
                    student_id=r["student_id"],
                    roll_no=r["roll_no"],
                    student_name=r["student_name"],
                    date=r["date"],
                    subject=r["subject"],
                    status=r["status"],
                )
                for r in rows
            ]

    def get_attendance_summary(self, student_id: int | None = None) -> list[AttendanceSummary]:
        sql = """
            SELECT
                s.id AS student_id,
                s.roll_no,
                s.name AS student_name,
                s.department,
                COUNT(a.id) AS total_classes,
                COALESCE(SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END), 0) AS present_count,
                COALESCE(SUM(CASE WHEN a.status = 'Late' THEN 1 ELSE 0 END), 0) AS late_count,
                COALESCE(SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END), 0) AS absent_count
            FROM students s
            LEFT JOIN attendance a ON a.student_id = s.id
        """
        params: list[object] = []
        if student_id is not None:
            sql += " WHERE s.id = ?"
            params.append(student_id)
        sql += " GROUP BY s.id ORDER BY s.roll_no ASC"

        with get_connection(self.db_path) as conn:
            rows = conn.execute(sql, params).fetchall()

        summaries: list[AttendanceSummary] = []
        for r in rows:
            total = int(r["total_classes"])
            present = int(r["present_count"])
            late = int(r["late_count"])
            absent = int(r["absent_count"])
            # Late counts as attended for attendance percentage
            attended = present + late
            pct = round((attended / total) * 100.0, 2) if total > 0 else 100.0
            is_low = total > 0 and pct < LOW_ATTENDANCE_THRESHOLD
            summaries.append(
                AttendanceSummary(
                    student_id=r["student_id"],
                    roll_no=r["roll_no"],
                    student_name=r["student_name"],
                    department=r["department"],
                    total_classes=total,
                    present_count=present,
                    late_count=late,
                    absent_count=absent,
                    attendance_percentage=pct,
                    is_low_attendance=is_low,
                )
            )
        return summaries

    # ------------------------------------------------------------------
    # Results & Report Cards
    # ------------------------------------------------------------------
    def add_or_update_result(
        self,
        student_id: int,
        subject: str,
        marks_obtained: float,
        max_marks: float = 100.0,
        exam_name: str = "Final",
    ) -> ResultRecord:
        valid_subject = _validate_non_empty(subject, "Subject")
        valid_exam = _validate_non_empty(exam_name, "Exam name")
        marks = float(marks_obtained)
        maximum = float(max_marks)
        if maximum <= 0:
            raise ValidationError("Maximum marks must be greater than 0.")
        if marks < 0 or marks > maximum:
            raise ValidationError(f"Marks obtained must be between 0 and {maximum}.")

        with get_connection(self.db_path) as conn:
            student = conn.execute(
                "SELECT id FROM students WHERE id = ?", (student_id,)
            ).fetchone()
            if not student:
                raise ValidationError(f"Student ID {student_id} not found.")

            conn.execute(
                """
                INSERT INTO results (student_id, subject, exam_name, marks_obtained, max_marks)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(student_id, subject, exam_name)
                DO UPDATE SET marks_obtained = excluded.marks_obtained,
                              max_marks = excluded.max_marks
                """,
                (student_id, valid_subject, valid_exam, marks, maximum),
            )
            row = conn.execute(
                """
                SELECT r.*, s.roll_no, s.name AS student_name
                FROM results r
                JOIN students s ON s.id = r.student_id
                WHERE r.student_id = ? AND r.subject = ? AND r.exam_name = ?
                """,
                (student_id, valid_subject, valid_exam),
            ).fetchone()
            return _row_to_result(row)

    def delete_result(self, result_id: int) -> None:
        with get_connection(self.db_path) as conn:
            cursor = conn.execute("DELETE FROM results WHERE id = ?", (result_id,))
            if cursor.rowcount == 0:
                raise ValidationError(f"Result ID {result_id} not found.")

    def list_results(
        self,
        student_id: int | None = None,
        subject: str = "",
        exam_name: str = "",
    ) -> list[ResultRecord]:
        sql = """
            SELECT r.*, s.roll_no, s.name AS student_name
            FROM results r
            JOIN students s ON s.id = r.student_id
            WHERE 1=1
        """
        params: list[object] = []
        if student_id is not None:
            sql += " AND r.student_id = ?"
            params.append(student_id)
        if subject.strip():
            sql += " AND LOWER(r.subject) = LOWER(?)"
            params.append(subject.strip())
        if exam_name.strip():
            sql += " AND LOWER(r.exam_name) = LOWER(?)"
            params.append(exam_name.strip())
        sql += " ORDER BY s.roll_no ASC, r.exam_name ASC, r.subject ASC"

        with get_connection(self.db_path) as conn:
            rows = conn.execute(sql, params).fetchall()
            return [_row_to_result(r) for r in rows]

    def get_report_card(self, student_id: int) -> ReportCard:
        student = self.get_student(student_id)
        if not student:
            raise ValidationError(f"Student ID {student_id} not found.")

        results = self.list_results(student_id=student_id)
        attendance_list = self.get_attendance_summary(student_id=student_id)
        attendance_summary = attendance_list[0]

        if not results:
            return ReportCard(
                student=student,
                results=[],
                attendance_summary=attendance_summary,
                total_obtained=0.0,
                total_max=0.0,
                overall_percentage=0.0,
                overall_grade="N/A",
                gpa=0.0,
                overall_status="NO RESULTS",
            )

        total_obtained = round(sum(r.marks_obtained for r in results), 2)
        total_max = round(sum(r.max_marks for r in results), 2)
        overall_pct = round((total_obtained / total_max) * 100.0, 2) if total_max > 0 else 0.0
        overall_grade, _ = calculate_grade(overall_pct)
        gpa = round(sum(r.grade_points for r in results) / len(results), 2)
        all_passed = all(r.passed for r in results)
        overall_status = "PASS" if all_passed else "FAIL"

        return ReportCard(
            student=student,
            results=results,
            attendance_summary=attendance_summary,
            total_obtained=total_obtained,
            total_max=total_max,
            overall_percentage=overall_pct,
            overall_grade=overall_grade,
            gpa=gpa,
            overall_status=overall_status,
        )

    # ------------------------------------------------------------------
    # Dashboard & Exports
    # ------------------------------------------------------------------
    def get_dashboard_stats(self) -> dict[str, object]:
        students = self.list_students()
        attendance_summaries = self.get_attendance_summary()
        results = self.list_results()

        tracked_attendance = [a for a in attendance_summaries if a.total_classes > 0]
        avg_attendance = (
            round(
                sum(a.attendance_percentage for a in tracked_attendance) / len(tracked_attendance),
                2,
            )
            if tracked_attendance
            else 0.0
        )
        low_attendance_students = [a for a in tracked_attendance if a.is_low_attendance]

        avg_score = (
            round(sum(r.percentage for r in results) / len(results), 2) if results else 0.0
        )
        pass_rate = (
            round((sum(1 for r in results if r.passed) / len(results)) * 100.0, 2)
            if results
            else 0.0
        )

        return {
            "total_students": len(students),
            "departments": len(self.list_departments()),
            "avg_attendance": avg_attendance,
            "low_attendance_count": len(low_attendance_students),
            "low_attendance_students": low_attendance_students,
            "total_results": len(results),
            "avg_score": avg_score,
            "pass_rate": pass_rate,
        }

    def export_students_csv(self, file_path: str | Path) -> Path:
        target = Path(file_path)
        students = self.list_students()
        with target.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Roll No", "Name", "Department", "Semester", "Email", "Phone"])
            for s in students:
                writer.writerow([s.id, s.roll_no, s.name, s.department, s.semester, s.email, s.phone])
        return target

    def export_report_card_csv(self, student_id: int, file_path: str | Path) -> Path:
        card = self.get_report_card(student_id)
        target = Path(file_path)
        with target.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Student Report Card"])
            writer.writerow(["Roll No", card.student.roll_no])
            writer.writerow(["Name", card.student.name])
            writer.writerow(["Department", card.student.department])
            writer.writerow(["Semester", card.student.semester])
            writer.writerow(
                ["Attendance %", f"{card.attendance_summary.attendance_percentage:.2f}%"]
            )
            writer.writerow([])
            writer.writerow(
                ["Exam", "Subject", "Marks Obtained", "Max Marks", "Percentage", "Grade", "Status"]
            )
            for r in card.results:
                writer.writerow(
                    [
                        r.exam_name,
                        r.subject,
                        r.marks_obtained,
                        r.max_marks,
                        f"{r.percentage:.2f}%",
                        r.grade,
                        "PASS" if r.passed else "FAIL",
                    ]
                )
            writer.writerow([])
            writer.writerow(
                [
                    "Overall",
                    "",
                    card.total_obtained,
                    card.total_max,
                    f"{card.overall_percentage:.2f}%",
                    card.overall_grade,
                    card.overall_status,
                ]
            )
            writer.writerow(["GPA (4.0 Scale)", card.gpa])
        return target

    def seed_sample_data(self) -> bool:
        """Populate sample students, attendance, and results if DB is empty.

        Returns True if sample data was inserted, False if students already existed.
        """
        if self.list_students():
            return False

        samples = [
            ("CI001", "Abilash", "CSE-AIML", 4, "abilash@college.edu", "9876543201"),
            ("CI002", "Charan", "CSE-AIML", 4, "charan@college.edu", "9876543202"),
            ("CI003", "Madhava", "CSE-AIML", 4, "madhava@college.edu", "9876543203"),
            ("CI004", "Manu kumar", "CSE-AIML", 4, "manukumar@college.edu", "9876543204"),
            ("CI005", "Murali krishna", "CSE-AIML", 4, "muralikrishna@college.edu", "9876543205"),
        ]
        created: list[Student] = [
            self.add_student(roll, name, dept, sem, email, phone)
            for roll, name, dept, sem, email, phone in samples
        ]

        today = date.today().isoformat()
        dates = ["2026-11-26", "2026-11-27", "2026-11-28", "2026-11-29", today]
        statuses_by_idx = [
            ["Present", "Present", "Present", "Late", "Present"],     # 100%
            ["Present", "Present", "Absent", "Present", "Present"],   # 80%
            ["Present", "Present", "Present", "Present", "Present"],  # 100%
            ["Absent", "Absent", "Present", "Absent", "Present"],     # 40% (Low!)
            ["Present", "Absent", "Absent", "Present", "Absent"],     # 40% (Low!)
        ]
        for idx, student in enumerate(created):
            for d, st in zip(dates, statuses_by_idx[idx]):
                self.mark_attendance(student.id, d, st, subject="Machine Learning")

        marks_data = [
            (created[0].id, [("Machine Learning", 91), ("Data Structures", 87), ("Artificial Intelligence", 89)]),
            (created[1].id, [("Machine Learning", 82), ("Data Structures", 79), ("Artificial Intelligence", 84)]),
            (created[2].id, [("Machine Learning", 95), ("Data Structures", 90), ("Artificial Intelligence", 92)]),
            (created[3].id, [("Machine Learning", 68), ("Data Structures", 64), ("Artificial Intelligence", 70)]),
            (created[4].id, [("Machine Learning", 38), ("Data Structures", 52), ("Artificial Intelligence", 61)]),
        ]
        for sid, subjects in marks_data:
            for subj, score in subjects:
                self.add_or_update_result(sid, subj, score, 100.0, "Midterm")

        return True
