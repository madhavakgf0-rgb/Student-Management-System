"""Interactive command-line interface for the Student Management System."""

from __future__ import annotations

from datetime import date

from sms.services import StudentManagementService, ValidationError


def _prompt(text: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{text}{suffix}: ").strip()
    return value if value else default


def _print_students(service: StudentManagementService, query: str = "") -> None:
    students = service.list_students(query=query)
    if not students:
        print("No students found.")
        return
    print(f"\n{'ID':<4} {'Roll No':<10} {'Name':<22} {'Department':<18} {'Sem':<4} {'Email'}")
    print("-" * 80)
    for s in students:
        print(f"{s.id:<4} {s.roll_no:<10} {s.name:<22} {s.department:<18} {s.semester:<4} {s.email}")


def _students_menu(service: StudentManagementService) -> None:
    while True:
        print("\n--- Student Records ---")
        print("1. List / Search Students")
        print("2. Add Student")
        print("3. Update Student")
        print("4. Delete Student")
        print("0. Back")
        choice = input("Choose option: ").strip()

        try:
            if choice == "1":
                q = _prompt("Search (roll/name/dept, blank for all)")
                _print_students(service, query=q)
            elif choice == "2":
                roll = _prompt("Roll No")
                name = _prompt("Full Name")
                dept = _prompt("Department")
                sem = int(_prompt("Semester (1-12)", "1"))
                email = _prompt("Email (optional)")
                phone = _prompt("Phone (optional)")
                student = service.add_student(roll, name, dept, sem, email, phone)
                print(f"Added student: {student.roll_no} - {student.name}")
            elif choice == "3":
                roll = _prompt("Enter Roll No of student to update")
                existing = service.get_student_by_roll(roll)
                if not existing:
                    print("Student not found.")
                    continue
                new_roll = _prompt("Roll No", existing.roll_no)
                name = _prompt("Full Name", existing.name)
                dept = _prompt("Department", existing.department)
                sem = int(_prompt("Semester", str(existing.semester)))
                email = _prompt("Email", existing.email)
                phone = _prompt("Phone", existing.phone)
                updated = service.update_student(
                    existing.id, new_roll, name, dept, sem, email, phone
                )
                print(f"Updated student: {updated.roll_no} - {updated.name}")
            elif choice == "4":
                roll = _prompt("Enter Roll No of student to delete")
                existing = service.get_student_by_roll(roll)
                if not existing:
                    print("Student not found.")
                    continue
                service.delete_student(existing.id)
                print(f"Deleted {existing.roll_no} - {existing.name}.")
            elif choice == "0":
                return
            else:
                print("Invalid option.")
        except (ValidationError, ValueError) as exc:
            print(f"Error: {exc}")


def _attendance_menu(service: StudentManagementService) -> None:
    while True:
        print("\n--- Attendance Management ---")
        print("1. Mark Attendance for Date & Subject")
        print("2. View Attendance Summary")
        print("0. Back")
        choice = input("Choose option: ").strip()

        try:
            if choice == "1":
                students = service.list_students()
                if not students:
                    print("No students found. Add students first.")
                    continue
                att_date = _prompt("Date (YYYY-MM-DD)", date.today().isoformat())
                subject = _prompt("Subject", "Core")
                print("Enter P (Present), A (Absent), or L (Late) for each student:")
                status_map = {"P": "Present", "A": "Absent", "L": "Late"}
                records: list[tuple[int, str]] = []
                for s in students:
                    raw = _prompt(f"  {s.roll_no} - {s.name} [P/A/L]", "P").upper()
                    status = status_map.get(raw, raw)
                    records.append((s.id, status))
                count = service.mark_bulk_attendance(records, att_date, subject)
                print(f"Saved attendance for {count} student(s).")
            elif choice == "2":
                summaries = service.get_attendance_summary()
                if not summaries:
                    print("No students found.")
                    continue
                print(f"\n{'Roll No':<10} {'Name':<22} {'Total':<7} {'Pres+Late':<10} {'Abs':<6} {'%':<8} {'Flag'}")
                print("-" * 74)
                for a in summaries:
                    pct = f"{a.attendance_percentage:.1f}%" if a.total_classes else "N/A"
                    flag = "LOW (<75%)" if a.is_low_attendance else "OK"
                    print(
                        f"{a.roll_no:<10} {a.student_name:<22} {a.total_classes:<7} "
                        f"{a.present_count + a.late_count:<10} {a.absent_count:<6} {pct:<8} {flag}"
                    )
            elif choice == "0":
                return
            else:
                print("Invalid option.")
        except ValidationError as exc:
            print(f"Error: {exc}")


def _results_menu(service: StudentManagementService) -> None:
    while True:
        print("\n--- Results & Report Cards ---")
        print("1. Add / Update Exam Result")
        print("2. View Student Report Card")
        print("3. Export Student Report Card (CSV)")
        print("0. Back")
        choice = input("Choose option: ").strip()

        try:
            if choice == "1":
                roll = _prompt("Student Roll No")
                student = service.get_student_by_roll(roll)
                if not student:
                    print("Student not found.")
                    continue
                exam = _prompt("Exam Name", "Midterm")
                subject = _prompt("Subject")
                marks = float(_prompt("Marks Obtained"))
                max_marks = float(_prompt("Max Marks", "100"))
                rec = service.add_or_update_result(student.id, subject, marks, max_marks, exam)
                print(
                    f"Saved: {rec.subject} ({rec.exam_name}) -> "
                    f"{rec.marks_obtained}/{rec.max_marks} ({rec.percentage:.1f}%, Grade {rec.grade})"
                )
            elif choice == "2":
                roll = _prompt("Student Roll No")
                student = service.get_student_by_roll(roll)
                if not student:
                    print("Student not found.")
                    continue
                card = service.get_report_card(student.id)
                print(f"\n=== Report Card: {card.student.name} ({card.student.roll_no}) ===")
                print(
                    f"Department: {card.student.department} | Semester: {card.student.semester} | "
                    f"Attendance: {card.attendance_summary.attendance_percentage:.1f}%"
                )
                if not card.results:
                    print("No exam results recorded.")
                else:
                    print(f"{'Exam':<12} {'Subject':<20} {'Marks':<12} {'%':<8} {'Grade':<6} {'Status'}")
                    print("-" * 68)
                    for r in card.results:
                        status = "PASS" if r.passed else "FAIL"
                        print(
                            f"{r.exam_name:<12} {r.subject:<20} "
                            f"{r.marks_obtained:g}/{r.max_marks:g}".ljust(12)
                            + f" {r.percentage:<7.1f} {r.grade:<6} {status}"
                        )
                    print("-" * 68)
                    print(
                        f"Overall: {card.total_obtained:g}/{card.total_max:g} "
                        f"({card.overall_percentage:.2f}%) | Grade: {card.overall_grade} | "
                        f"GPA: {card.gpa:.2f} | Result: {card.overall_status}"
                    )
            elif choice == "3":
                roll = _prompt("Student Roll No")
                student = service.get_student_by_roll(roll)
                if not student:
                    print("Student not found.")
                    continue
                filename = _prompt("Output CSV path", f"report_card_{student.roll_no}.csv")
                out = service.export_report_card_csv(student.id, filename)
                print(f"Exported report card to {out}")
            elif choice == "0":
                return
            else:
                print("Invalid option.")
        except (ValidationError, ValueError) as exc:
            print(f"Error: {exc}")


def run_cli(service: StudentManagementService) -> None:
    """Run the interactive terminal menu loop."""
    while True:
        print("\n=== Student Management System (CLI) ===")
        print("1. Student Records")
        print("2. Attendance Management")
        print("3. Results & Report Cards")
        print("4. Dashboard Summary")
        print("5. Load Sample Data")
        print("0. Exit")
        choice = input("Choose option: ").strip()

        if choice == "1":
            _students_menu(service)
        elif choice == "2":
            _attendance_menu(service)
        elif choice == "3":
            _results_menu(service)
        elif choice == "4":
            stats = service.get_dashboard_stats()
            print("\n--- Dashboard Summary ---")
            print(f"Total Students      : {stats['total_students']}")
            print(f"Departments         : {stats['departments']}")
            print(f"Avg Attendance      : {stats['avg_attendance']:.1f}%")
            print(f"Low Attendance (<75): {stats['low_attendance_count']}")
            print(f"Avg Exam Score      : {stats['avg_score']:.1f}%")
            print(f"Subject Pass Rate   : {stats['pass_rate']:.1f}%")
        elif choice == "5":
            if service.seed_sample_data():
                print("Sample data loaded (5 students with attendance and results).")
            else:
                print("Database already has students; skipped seeding.")
        elif choice == "0":
            print("Goodbye.")
            return
        else:
            print("Invalid option.")
