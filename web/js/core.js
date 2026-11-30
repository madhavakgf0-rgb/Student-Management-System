/* Pure business logic, validation, and calculations for the Student Management System.
   Works in both browser (<script>) and Node.js (require) for automated testing. */

(function (root) {
  "use strict";

  const LOW_ATTENDANCE_THRESHOLD = 75;
  const PASS_PERCENTAGE_THRESHOLD = 40;
  const ATTENDANCE_STATUSES = ["Present", "Absent", "Late"];

  const GRADE_SCALE = [
    { cutoff: 90, letter: "A+", points: 4.0 },
    { cutoff: 80, letter: "A", points: 3.7 },
    { cutoff: 70, letter: "B+", points: 3.3 },
    { cutoff: 60, letter: "B", points: 3.0 },
    { cutoff: 50, letter: "C", points: 2.0 },
    { cutoff: 40, letter: "D", points: 1.0 },
    { cutoff: 0, letter: "F", points: 0.0 },
  ];

  function round2(value) {
    return Math.round(value * 100) / 100;
  }

  function calculateGrade(percentage) {
    for (const row of GRADE_SCALE) {
      if (percentage >= row.cutoff) {
        return { letter: row.letter, points: row.points };
      }
    }
    return { letter: "F", points: 0.0 };
  }

  function validateStudentInput(input, existingStudents, editingId) {
    const rollNo = String(input.rollNo || "").trim().toUpperCase();
    const name = String(input.name || "").trim();
    const department = String(input.department || "").trim();
    const semester = Number(input.semester);
    const email = String(input.email || "").trim();
    const phone = String(input.phone || "").trim();

    const idLabel = department.toUpperCase() === "CSE-AIML" ? "USN Number" : "USN / Roll Number";

    if (!/^[A-Z0-9-]{2,15}$/.test(rollNo)) {
      return { ok: false, error: `${idLabel} must be 2–15 letters, numbers, or hyphens.` };
    }
    if (name.length < 2) {
      return { ok: false, error: "Full Name must be at least 2 characters." };
    }
    if (department.length < 2) {
      return { ok: false, error: "Department must be at least 2 characters." };
    }
    if (!Number.isInteger(semester) || semester < 1 || semester > 12) {
      return { ok: false, error: "Semester must be a whole number between 1 and 12." };
    }
    if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      return { ok: false, error: "Please enter a valid email address." };
    }
    if (phone && !/^[0-9+\-\s]{7,15}$/.test(phone)) {
      return { ok: false, error: "Phone number must be 7–15 digits." };
    }

    const duplicate = (existingStudents || []).find(
      (s) => s.rollNo.toUpperCase() === rollNo && s.id !== editingId
    );
    if (duplicate) {
      return { ok: false, error: `${idLabel} "${rollNo}" already exists.` };
    }

    return {
      ok: true,
      value: { rollNo, name, department, semester, email, phone },
    };
  }

  function validateAttendanceInput(dateStr, subject) {
    const cleanDate = String(dateStr || "").trim();
    const cleanSubject = String(subject || "").trim();

    if (!/^\d{4}-\d{2}-\d{2}$/.test(cleanDate)) {
      return { ok: false, error: "Please choose a valid date (YYYY-MM-DD)." };
    }
    if (!cleanSubject) {
      return { ok: false, error: "Subject cannot be empty." };
    }
    return { ok: true, value: { date: cleanDate, subject: cleanSubject } };
  }

  function validateResultInput(input) {
    const studentId = String(input.studentId || "").trim();
    const examName = String(input.examName || "").trim();
    const subject = String(input.subject || "").trim();
    const marksObtained = Number(input.marksObtained);
    const maxMarks = Number(input.maxMarks);

    if (!studentId) {
      return { ok: false, error: "Please select a student." };
    }
    if (examName.length < 2) {
      return { ok: false, error: "Exam name must be at least 2 characters." };
    }
    if (subject.length < 2) {
      return { ok: false, error: "Subject must be at least 2 characters." };
    }
    if (!Number.isFinite(maxMarks) || maxMarks <= 0) {
      return { ok: false, error: "Max marks must be greater than 0." };
    }
    if (!Number.isFinite(marksObtained) || marksObtained < 0 || marksObtained > maxMarks) {
      return { ok: false, error: `Marks obtained must be between 0 and ${maxMarks}.` };
    }

    return {
      ok: true,
      value: { studentId, examName, subject, marksObtained, maxMarks },
    };
  }

  function computeAttendanceSummaries(students, attendanceRecords) {
    return students
      .slice()
      .sort((a, b) => a.rollNo.localeCompare(b.rollNo))
      .map((student) => {
        const logs = attendanceRecords.filter((r) => r.studentId === student.id);
        const totalClasses = logs.length;
        const presentCount = logs.filter((r) => r.status === "Present").length;
        const lateCount = logs.filter((r) => r.status === "Late").length;
        const absentCount = logs.filter((r) => r.status === "Absent").length;
        const attended = presentCount + lateCount;
        const percentage = totalClasses > 0 ? round2((attended / totalClasses) * 100) : 100;
        const isLowAttendance = totalClasses > 0 && percentage < LOW_ATTENDANCE_THRESHOLD;

        return {
          studentId: student.id,
          rollNo: student.rollNo,
          name: student.name,
          department: student.department,
          totalClasses,
          presentCount,
          lateCount,
          absentCount,
          attendedCount: attended,
          attendancePercentage: percentage,
          isLowAttendance,
        };
      });
  }

  function enrichResult(result, student) {
    const pct = result.maxMarks > 0 ? round2((result.marksObtained / result.maxMarks) * 100) : 0;
    const grade = calculateGrade(pct);
    return {
      ...result,
      rollNo: student ? student.rollNo : "?",
      studentName: student ? student.name : "Unknown",
      percentage: pct,
      grade: grade.letter,
      gradePoints: grade.points,
      passed: pct >= PASS_PERCENTAGE_THRESHOLD,
    };
  }

  function computeReportCard(student, results, attendanceRecords) {
    const studentResults = results
      .filter((r) => r.studentId === student.id)
      .map((r) => enrichResult(r, student));
    const [attendanceSummary] = computeAttendanceSummaries([student], attendanceRecords);

    if (studentResults.length === 0) {
      return {
        student,
        results: [],
        attendanceSummary,
        totalObtained: 0,
        totalMax: 0,
        overallPercentage: 0,
        overallGrade: "N/A",
        gpa: 0,
        overallStatus: "NO RESULTS",
      };
    }

    const totalObtained = round2(studentResults.reduce((sum, r) => sum + r.marksObtained, 0));
    const totalMax = round2(studentResults.reduce((sum, r) => sum + r.maxMarks, 0));
    const overallPercentage = totalMax > 0 ? round2((totalObtained / totalMax) * 100) : 0;
    const overallGrade = calculateGrade(overallPercentage).letter;
    const gpa = round2(
      studentResults.reduce((sum, r) => sum + r.gradePoints, 0) / studentResults.length
    );
    const overallStatus = studentResults.every((r) => r.passed) ? "PASS" : "FAIL";

    return {
      student,
      results: studentResults,
      attendanceSummary,
      totalObtained,
      totalMax,
      overallPercentage,
      overallGrade,
      gpa,
      overallStatus,
    };
  }

  function computeDashboardStats(students, attendanceRecords, results) {
    const departments = new Set(students.map((s) => s.department.toLowerCase()));
    const summaries = computeAttendanceSummaries(students, attendanceRecords);
    const tracked = summaries.filter((s) => s.totalClasses > 0);
    const avgAttendance =
      tracked.length > 0
        ? round2(tracked.reduce((sum, s) => sum + s.attendancePercentage, 0) / tracked.length)
        : 0;
    const lowAttendanceStudents = tracked.filter((s) => s.isLowAttendance);

    const studentMap = new Map(students.map((s) => [s.id, s]));
    const enrichedResults = results.map((r) => enrichResult(r, studentMap.get(r.studentId)));
    const avgScore =
      enrichedResults.length > 0
        ? round2(enrichedResults.reduce((sum, r) => sum + r.percentage, 0) / enrichedResults.length)
        : 0;
    const passRate =
      enrichedResults.length > 0
        ? round2(
            (enrichedResults.filter((r) => r.passed).length / enrichedResults.length) * 100
          )
        : 0;

    return {
      totalStudents: students.length,
      departments: departments.size,
      avgAttendance,
      lowAttendanceCount: lowAttendanceStudents.length,
      lowAttendanceStudents,
      avgScore,
      passRate,
    };
  }

  function csvEscape(value) {
    const str = String(value ?? "");
    return /[",\n]/.test(str) ? `"${str.replace(/"/g, '""')}"` : str;
  }

  function buildStudentsCsv(students) {
    const rows = [["USN / Roll No", "Name", "Department", "Semester", "Email", "Phone"]];
    for (const s of students) {
      rows.push([s.rollNo, s.name, s.department, s.semester, s.email, s.phone]);
    }
    return rows.map((r) => r.map(csvEscape).join(",")).join("\n");
  }

  function buildReportCardCsv(card) {
    const idLabel =
      card.student.department.toUpperCase() === "CSE-AIML" ? "USN Number" : "USN / Roll No";
    const rows = [
      ["Student Report Card"],
      [idLabel, card.student.rollNo],
      ["Name", card.student.name],
      ["Department", card.student.department],
      ["Semester", card.student.semester],
      ["Attendance %", `${card.attendanceSummary.attendancePercentage}%`],
      [],
      ["Exam", "Subject", "Marks Obtained", "Max Marks", "Percentage", "Grade", "Status"],
    ];
    for (const r of card.results) {
      rows.push([
        r.examName,
        r.subject,
        r.marksObtained,
        r.maxMarks,
        `${r.percentage}%`,
        r.grade,
        r.passed ? "PASS" : "FAIL",
      ]);
    }
    rows.push([]);
    rows.push([
      "Overall",
      "",
      card.totalObtained,
      card.totalMax,
      `${card.overallPercentage}%`,
      card.overallGrade,
      card.overallStatus,
    ]);
    rows.push(["GPA (4.0)", card.gpa]);
    return rows.map((r) => r.map(csvEscape).join(",")).join("\n");
  }

  function getSampleDataset(todayIso) {
    const today = todayIso || new Date().toISOString().slice(0, 10);
    const students = [
      { id: "stu-1", rollNo: "CI001", name: "Abilash", department: "CSE-AIML", semester: 4, email: "abilash@college.edu", phone: "9876543201" },
      { id: "stu-2", rollNo: "CI002", name: "Charan", department: "CSE-AIML", semester: 4, email: "charan@college.edu", phone: "9876543202" },
      { id: "stu-3", rollNo: "CI003", name: "Madhava", department: "CSE-AIML", semester: 4, email: "madhava@college.edu", phone: "9876543203" },
      { id: "stu-4", rollNo: "CI004", name: "Manu kumar", department: "CSE-AIML", semester: 4, email: "manukumar@college.edu", phone: "9876543204" },
      { id: "stu-5", rollNo: "CI005", name: "Murali krishna", department: "CSE-AIML", semester: 4, email: "muralikrishna@college.edu", phone: "9876543205" },
    ];

    const dates = ["2026-11-26", "2026-11-27", "2026-11-28", "2026-11-29", today];
    const patternByIdx = [
      ["Present", "Present", "Present", "Late", "Present"],
      ["Present", "Present", "Absent", "Present", "Present"],
      ["Present", "Present", "Present", "Present", "Present"],
      ["Absent", "Absent", "Present", "Absent", "Present"],
      ["Present", "Absent", "Absent", "Present", "Absent"],
    ];

    const attendance = [];
    students.forEach((stu, i) => {
      dates.forEach((d, j) => {
        attendance.push({
          studentId: stu.id,
          date: d,
          subject: "Machine Learning",
          status: patternByIdx[i][j],
        });
      });
    });

    const results = [
      { id: "res-1", studentId: "stu-1", examName: "Midterm", subject: "Machine Learning", marksObtained: 91, maxMarks: 100 },
      { id: "res-2", studentId: "stu-1", examName: "Midterm", subject: "Data Structures", marksObtained: 87, maxMarks: 100 },
      { id: "res-3", studentId: "stu-2", examName: "Midterm", subject: "Machine Learning", marksObtained: 82, maxMarks: 100 },
      { id: "res-4", studentId: "stu-3", examName: "Midterm", subject: "Machine Learning", marksObtained: 95, maxMarks: 100 },
      { id: "res-5", studentId: "stu-3", examName: "Midterm", subject: "Artificial Intelligence", marksObtained: 92, maxMarks: 100 },
      { id: "res-6", studentId: "stu-4", examName: "Midterm", subject: "Machine Learning", marksObtained: 68, maxMarks: 100 },
      { id: "res-7", studentId: "stu-5", examName: "Midterm", subject: "Machine Learning", marksObtained: 38, maxMarks: 100 },
    ];

    return { students, attendance, results };
  }

  const SMSCore = {
    LOW_ATTENDANCE_THRESHOLD,
    PASS_PERCENTAGE_THRESHOLD,
    ATTENDANCE_STATUSES,
    calculateGrade,
    validateStudentInput,
    validateAttendanceInput,
    validateResultInput,
    computeAttendanceSummaries,
    enrichResult,
    computeReportCard,
    computeDashboardStats,
    buildStudentsCsv,
    buildReportCardCsv,
    getSampleDataset,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = SMSCore;
  } else {
    root.SMSCore = SMSCore;
  }
})(typeof globalThis !== "undefined" ? globalThis : window);
