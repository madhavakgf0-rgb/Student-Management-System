import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const Core = require("../js/core.js");

test("calculateGrade returns expected letter grades and GPA points", () => {
  assert.deepEqual(Core.calculateGrade(95), { letter: "A+", points: 4.0 });
  assert.deepEqual(Core.calculateGrade(82), { letter: "A", points: 3.7 });
  assert.deepEqual(Core.calculateGrade(40), { letter: "D", points: 1.0 });
  assert.deepEqual(Core.calculateGrade(39), { letter: "F", points: 0.0 });
});

test("validateStudentInput enforces required fields and duplicate roll numbers", () => {
  const existing = [{ id: "stu-1", rollNo: "CS101", name: "Aarav", department: "CS", semester: 4 }];

  const dup = Core.validateStudentInput(
    { rollNo: "cs101", name: "Other", department: "CS", semester: 2 },
    existing,
    null
  );
  assert.equal(dup.ok, false);

  const badEmail = Core.validateStudentInput(
    { rollNo: "CS102", name: "Priya", department: "CS", semester: 2, email: "not-an-email" },
    existing,
    null
  );
  assert.equal(badEmail.ok, false);

  const valid = Core.validateStudentInput(
    { rollNo: "cs102", name: "Priya", department: "CS", semester: 2, email: "p@college.edu" },
    existing,
    null
  );
  assert.equal(valid.ok, true);
  assert.equal(valid.value.rollNo, "CS102");
});

test("computeReportCard and computeDashboardStats calculate totals accurately", () => {
  const sample = Core.getSampleDataset("2026-11-30");
  const stats = Core.computeDashboardStats(sample.students, sample.attendance, sample.results);
  assert.equal(stats.totalStudents, 5);
  assert.equal(stats.departments, 1);
  assert.equal(stats.lowAttendanceCount, 2);
  assert.equal(sample.students[0].rollNo, "CI001");
  assert.equal(sample.students[0].name, "Abilash");

  const card = Core.computeReportCard(sample.students[0], sample.results, sample.attendance);
  assert.equal(card.totalObtained, 178);
  assert.equal(card.totalMax, 200);
  assert.equal(card.overallPercentage, 89);
  assert.equal(card.overallGrade, "A");
  assert.equal(card.overallStatus, "PASS");
});
