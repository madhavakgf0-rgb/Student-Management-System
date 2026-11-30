"""Data models and grading utilities for the Student Management System."""

from __future__ import annotations

from dataclasses import dataclass

GRADE_SCALE: list[tuple[float, str, float]] = [
    (90.0, "A+", 4.0),
    (80.0, "A", 3.7),
    (70.0, "B+", 3.3),
    (60.0, "B", 3.0),
    (50.0, "C", 2.0),
    (40.0, "D", 1.0),
    (0.0, "F", 0.0),
]

ATTENDANCE_STATUSES = ("Present", "Absent", "Late")
LOW_ATTENDANCE_THRESHOLD = 75.0
PASS_PERCENTAGE_THRESHOLD = 40.0


def calculate_grade(percentage: float) -> tuple[str, float]:
    """Return (letter_grade, grade_points_4_scale) for a given percentage."""
    for cutoff, letter, points in GRADE_SCALE:
        if percentage >= cutoff:
            return letter, points
    return "F", 0.0


@dataclass(frozen=True)
class Student:
    id: int
    roll_no: str
    name: str
    email: str
    phone: str
    department: str
    semester: int
    created_at: str


@dataclass(frozen=True)
class AttendanceRecord:
    id: int
    student_id: int
    roll_no: str
    student_name: str
    date: str
    subject: str
    status: str


@dataclass(frozen=True)
class AttendanceSummary:
    student_id: int
    roll_no: str
    student_name: str
    department: str
    total_classes: int
    present_count: int
    late_count: int
    absent_count: int
    attendance_percentage: float
    is_low_attendance: bool


@dataclass(frozen=True)
class ResultRecord:
    id: int
    student_id: int
    roll_no: str
    student_name: str
    subject: str
    exam_name: str
    marks_obtained: float
    max_marks: float
    percentage: float
    grade: str
    grade_points: float
    passed: bool


@dataclass(frozen=True)
class ReportCard:
    student: Student
    results: list[ResultRecord]
    attendance_summary: AttendanceSummary
    total_obtained: float
    total_max: float
    overall_percentage: float
    overall_grade: str
    gpa: float
    overall_status: str
