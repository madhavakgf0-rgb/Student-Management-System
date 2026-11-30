"""Unit tests for the Student Management System."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sms.services import StudentManagementService, ValidationError


class StudentManagementServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp_dir.name) / "test_sms.db"
        self.service = StudentManagementService(db_path=self.db_path)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_student_crud_and_search(self) -> None:
        s1 = self.service.add_student("cs101", "Aarav Sharma", "Computer Science", 4, "a@x.com")
        self.assertEqual(s1.roll_no, "CS101")

        # Duplicate roll number should raise ValidationError
        with self.assertRaises(ValidationError):
            self.service.add_student("CS101", "Another", "Computer Science", 4)

        updated = self.service.update_student(
            s1.id, "CS101", "Aarav S.", "Computer Science", 5, "a@x.com", "999"
        )
        self.assertEqual(updated.name, "Aarav S.")
        self.assertEqual(updated.semester, 5)

        results = self.service.list_students(query="Aarav")
        self.assertEqual(len(results), 1)

        self.service.delete_student(s1.id)
        self.assertEqual(self.service.list_students(), [])

    def test_attendance_marking_and_summary(self) -> None:
        s1 = self.service.add_student("CS101", "Aarav", "CS", 2)
        s2 = self.service.add_student("CS102", "Priya", "CS", 2)

        self.service.mark_bulk_attendance(
            [(s1.id, "Present"), (s2.id, "Absent")],
            attendance_date="2026-11-29",
            subject="Math",
        )
        self.service.mark_attendance(s1.id, "2026-11-30", "Late", subject="Math")
        self.service.mark_attendance(s2.id, "2026-11-30", "Absent", subject="Math")

        summaries = {s.roll_no: s for s in self.service.get_attendance_summary()}
        self.assertEqual(summaries["CS101"].attendance_percentage, 100.0)
        self.assertFalse(summaries["CS101"].is_low_attendance)
        self.assertEqual(summaries["CS102"].attendance_percentage, 0.0)
        self.assertTrue(summaries["CS102"].is_low_attendance)

        with self.assertRaises(ValidationError):
            self.service.mark_attendance(s1.id, "30-11-2026", "Present")

    def test_results_report_card_and_csv_export(self) -> None:
        s1 = self.service.add_student("CS101", "Aarav", "CS", 4)
        self.service.mark_attendance(s1.id, "2026-11-30", "Present", "Core")

        self.service.add_or_update_result(s1.id, "DSA", 92, 100, "Midterm")
        self.service.add_or_update_result(s1.id, "DBMS", 82, 100, "Midterm")

        with self.assertRaises(ValidationError):
            self.service.add_or_update_result(s1.id, "OS", 110, 100, "Midterm")

        card = self.service.get_report_card(s1.id)
        self.assertEqual(card.total_obtained, 174.0)
        self.assertEqual(card.total_max, 200.0)
        self.assertEqual(card.overall_percentage, 87.0)
        self.assertEqual(card.overall_grade, "A")
        self.assertEqual(card.gpa, 3.85)
        self.assertEqual(card.overall_status, "PASS")

        csv_path = Path(self._tmp_dir.name) / "card.csv"
        self.service.export_report_card_csv(s1.id, csv_path)
        content = csv_path.read_text(encoding="utf-8")
        self.assertIn("CS101", content)
        self.assertIn("DSA", content)
        self.assertIn("PASS", content)

    def test_seed_sample_data_and_dashboard(self) -> None:
        self.assertTrue(self.service.seed_sample_data())
        self.assertFalse(self.service.seed_sample_data())
        stats = self.service.get_dashboard_stats()
        self.assertEqual(stats["total_students"], 5)
        self.assertEqual(stats["low_attendance_count"], 2)
        self.assertGreater(stats["avg_score"], 0.0)


if __name__ == "__main__":
    unittest.main()
