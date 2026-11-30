/* UI controller for the Student Management System web app. */

(function () {
  "use strict";

  const Core = window.SMSCore;
  const Storage = window.SMSStorage;

  let state = Storage.loadState();
  const pendingAttendance = new Map(); // studentId -> status

  // -------------------------------------------------------------------
  // Helper: Safe DOM creation & Status Banner
  // -------------------------------------------------------------------
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function showStatus(message, type = "success") {
    const banner = document.getElementById("status-banner");
    banner.textContent = message;
    banner.className = `status-banner is-${type}`;
    banner.hidden = false;
    clearTimeout(showStatus._timer);
    showStatus._timer = setTimeout(() => {
      banner.hidden = true;
    }, 4500);
  }

  // -------------------------------------------------------------------
  // Accessible Validation Sync (:user-invalid + ARIA + fallback)
  // -------------------------------------------------------------------
  function initAccessibleValidation() {
    const linkError = (field, shown) => {
      const errorId = field.dataset.error;
      if (!errorId) return;
      const ids = (field.getAttribute("aria-describedby") || "")
        .split(/\s+/)
        .filter((id) => id && id !== errorId);
      if (shown) ids.push(errorId);
      if (ids.length) field.setAttribute("aria-describedby", ids.join(" "));
      else field.removeAttribute("aria-describedby");
    };

    const supportsUserInvalid = CSS.supports("selector(:user-invalid)");
    const dirty = new WeakMap();

    const syncField = (field, fromSubmitOrBlur = false) => {
      if (!field.matches?.("input, select, textarea")) return;
      let isInvalid = false;

      if (supportsUserInvalid) {
        isInvalid = field.matches(":user-invalid");
      } else {
        const info = dirty.get(field) || { touched: false };
        if (fromSubmitOrBlur) info.touched = true;
        dirty.set(field, info);
        isInvalid = info.touched && !field.validity.valid;
        field.classList.toggle("user-invalid-fallback", isInvalid);
        field.classList.toggle("user-valid-fallback", info.touched && field.validity.valid);
      }

      field.setAttribute("aria-invalid", isInvalid ? "true" : "false");
      linkError(field, isInvalid);
    };

    document.querySelectorAll("input, select, textarea").forEach((f) => {
      f.setAttribute("aria-invalid", "false");
    });

    document.addEventListener("blur", (e) => syncField(e.target, true), true);
    document.addEventListener("change", (e) => syncField(e.target, true), true);
    document.addEventListener("input", (e) => {
      if (e.target.hasAttribute("aria-invalid")) syncField(e.target, false);
    });
    document.addEventListener(
      "invalid",
      (e) => {
        syncField(e.target, true);
      },
      true
    );
    document.addEventListener(
      "reset",
      (e) => {
        setTimeout(() => {
          [...(e.target.elements || [])].forEach((ctrl) => {
            dirty.delete(ctrl);
            ctrl.classList.remove("user-invalid-fallback", "user-valid-fallback");
            if (ctrl.matches?.("input, select, textarea")) {
              ctrl.setAttribute("aria-invalid", "false");
              linkError(ctrl, false);
            }
          });
        });
      },
      true
    );
  }

  // -------------------------------------------------------------------
  // Native <dialog> Confirmation Modal
  // -------------------------------------------------------------------
  function openConfirmDialog(title, message, confirmLabel = "Delete") {
    return new Promise((resolve) => {
      const dialog = document.getElementById("confirm-dialog");
      document.getElementById("confirm-title").textContent = title;
      document.getElementById("confirm-message").textContent = message;
      document.getElementById("confirm-ok-btn").textContent = confirmLabel;

      const onClose = () => {
        const confirmed = dialog.returnValue === "confirm";
        dialog.returnValue = "";
        dialog.removeEventListener("close", onClose);
        resolve(confirmed);
      };

      dialog.addEventListener("close", onClose);
      dialog.showModal();
    });
  }

  // -------------------------------------------------------------------
  // Tabs Navigation
  // -------------------------------------------------------------------
  function initTabs() {
    const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
    const panels = Array.from(document.querySelectorAll('[role="tabpanel"]'));

    const activateTab = (tab) => {
      const targetPanelId = tab.dataset.panel;
      tabs.forEach((t) => {
        const selected = t === tab;
        t.setAttribute("aria-selected", selected ? "true" : "false");
        t.tabIndex = selected ? 0 : -1;
      });
      panels.forEach((p) => {
        const active = p.id === targetPanelId;
        p.hidden = !active;
        if (active) p.setAttribute("tabindex", "0");
        else p.removeAttribute("tabindex");
      });
      tab.scrollIntoView({ block: "nearest", inline: "nearest" });
    };

    tabs.forEach((tab, idx) => {
      tab.tabIndex = idx === 0 ? 0 : -1;
      tab.addEventListener("click", () => activateTab(tab));
      tab.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight") {
          const next = tabs[(idx + 1) % tabs.length];
          next.focus();
          activateTab(next);
        } else if (e.key === "ArrowLeft") {
          const prev = tabs[(idx - 1 + tabs.length) % tabs.length];
          prev.focus();
          activateTab(prev);
        }
      });
    });
  }

  // -------------------------------------------------------------------
  // Renderers
  // -------------------------------------------------------------------
  function renderDashboard() {
    const stats = Core.computeDashboardStats(state.students, state.attendance, state.results);
    document.getElementById("stat-total-students").textContent = stats.totalStudents;
    document.getElementById("stat-departments").textContent = stats.departments;
    document.getElementById("stat-avg-attendance").textContent = `${stats.avgAttendance}%`;
    document.getElementById("stat-low-attendance").textContent = stats.lowAttendanceCount;
    document.getElementById("stat-avg-score").textContent = `${stats.avgScore}%`;
    document.getElementById("stat-pass-rate").textContent = `${stats.passRate}%`;

    const tbody = document.getElementById("low-att-tbody");
    tbody.replaceChildren();
    if (stats.lowAttendanceStudents.length === 0) {
      const tr = el("tr");
      const td = el("td", "muted", "No low-attendance alerts right now.");
      td.colSpan = 7;
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }

    for (const item of stats.lowAttendanceStudents) {
      const tr = el("tr");
      tr.appendChild(el("th", null, item.rollNo));
      tr.appendChild(el("td", null, item.name));
      tr.appendChild(el("td", null, item.department));
      tr.appendChild(el("td", null, item.totalClasses));
      tr.appendChild(el("td", null, item.attendedCount));
      tr.appendChild(el("td", null, item.absentCount));
      const pctTd = el("td");
      pctTd.appendChild(el("span", "badge badge-warn", `${item.attendancePercentage}%`));
      tr.appendChild(pctTd);
      tbody.appendChild(tr);
    }
  }

  function renderStudents() {
    // Update department filter options
    const deptSelect = document.getElementById("stu-dept-filter");
    const currentDept = deptSelect.value || "All";
    const departments = Array.from(new Set(state.students.map((s) => s.department))).sort();
    deptSelect.replaceChildren(el("option", null, "All Departments"));
    deptSelect.firstElementChild.value = "All";
    for (const dept of departments) {
      const opt = el("option", null, dept);
      opt.value = dept;
      deptSelect.appendChild(opt);
    }
    deptSelect.value = departments.includes(currentDept) ? currentDept : "All";

    // Filter students
    const query = document.getElementById("stu-search").value.trim().toLowerCase();
    const deptFilter = deptSelect.value;
    const isAimLOnly =
      deptFilter.toUpperCase() === "CSE-AIML" ||
      (state.students.length > 0 &&
        state.students.every((s) => s.department.toUpperCase() === "CSE-AIML"));
    const idColLabel = isAimLOnly ? "USN Number" : "USN / Roll No";
    document.getElementById("students-id-col").textContent = idColLabel;
    document.getElementById("students-table").style.setProperty("--label-1", `'${idColLabel}'`);

    const filtered = state.students
      .filter((s) => {
        const matchesQuery =
          !query ||
          s.rollNo.toLowerCase().includes(query) ||
          s.name.toLowerCase().includes(query) ||
          s.department.toLowerCase().includes(query) ||
          s.email.toLowerCase().includes(query);
        const matchesDept = deptFilter === "All" || s.department === deptFilter;
        return matchesQuery && matchesDept;
      })
      .sort((a, b) => a.rollNo.localeCompare(b.rollNo));

    const tbody = document.getElementById("students-tbody");
    tbody.replaceChildren();
    if (filtered.length === 0) {
      const tr = el("tr");
      const td = el("td", "muted", "No students found. Add a student above or load sample data.");
      td.colSpan = 7;
      tr.appendChild(td);
      tbody.appendChild(tr);
    } else {
      for (const s of filtered) {
        const tr = el("tr");
        tr.appendChild(el("th", null, s.rollNo));
        tr.appendChild(el("td", null, s.name));
        tr.appendChild(el("td", null, s.department));
        tr.appendChild(el("td", null, s.semester));
        tr.appendChild(el("td", null, s.email || "—"));
        tr.appendChild(el("td", null, s.phone || "—"));

        const actionTd = el("td");
        const group = el("div", "action-group");
        const editBtn = el("button", "btn btn-secondary btn-sm", "Edit");
        editBtn.type = "button";
        editBtn.addEventListener("click", () => startEditStudent(s));

        const delBtn = el("button", "btn btn-danger btn-sm", "Delete");
        delBtn.type = "button";
        delBtn.addEventListener("click", () => handleDeleteStudent(s));

        group.append(editBtn, delBtn);
        actionTd.appendChild(group);
        tr.appendChild(actionTd);
        tbody.appendChild(tr);
      }
    }

    // Sync Results student dropdown
    const resSelect = document.getElementById("res-student");
    const prevSelected = resSelect.value;
    resSelect.replaceChildren();
    const placeholder = el("option", null, "-- Select Student --");
    placeholder.value = "";
    resSelect.appendChild(placeholder);

    const sortedAll = state.students.slice().sort((a, b) => a.rollNo.localeCompare(b.rollNo));
    for (const s of sortedAll) {
      const opt = el("option", null, `${s.rollNo} - ${s.name}`);
      opt.value = s.id;
      resSelect.appendChild(opt);
    }
    if (sortedAll.some((s) => s.id === prevSelected)) {
      resSelect.value = prevSelected;
    } else if (sortedAll.length > 0) {
      resSelect.value = sortedAll[0].id;
    }
  }

  function renderAttendance() {
    const dateVal = document.getElementById("att-date").value;
    const subjectVal = document.getElementById("att-subject").value.trim() || "Core";

    const existingMap = new Map();
    for (const rec of state.attendance) {
      if (rec.date === dateVal && rec.subject.toLowerCase() === subjectVal.toLowerCase()) {
        existingMap.set(rec.studentId, rec.status);
      }
    }

    const markTbody = document.getElementById("att-mark-tbody");
    markTbody.replaceChildren();
    pendingAttendance.clear();

    const sortedStudents = state.students.slice().sort((a, b) => a.rollNo.localeCompare(b.rollNo));
    if (sortedStudents.length === 0) {
      const tr = el("tr");
      const td = el("td", "muted", "Add students first to mark attendance.");
      td.colSpan = 4;
      tr.appendChild(td);
      markTbody.appendChild(tr);
    } else {
      for (const s of sortedStudents) {
        const initialStatus = existingMap.get(s.id) || "Present";
        pendingAttendance.set(s.id, initialStatus);

        const tr = el("tr");
        tr.appendChild(el("th", null, s.rollNo));
        tr.appendChild(el("td", null, s.name));
        tr.appendChild(el("td", null, s.department));

        const statusTd = el("td");
        const select = el("select");
        select.setAttribute("aria-label", `Attendance status for ${s.name}`);
        for (const status of Core.ATTENDANCE_STATUSES) {
          const opt = el("option", null, status);
          opt.value = status;
          select.appendChild(opt);
        }
        select.value = initialStatus;
        select.addEventListener("change", () => {
          pendingAttendance.set(s.id, select.value);
        });
        statusTd.appendChild(select);
        tr.appendChild(statusTd);
        markTbody.appendChild(tr);
      }
    }

    // Overall summary table
    const summaryTbody = document.getElementById("att-summary-tbody");
    summaryTbody.replaceChildren();
    const summaries = Core.computeAttendanceSummaries(state.students, state.attendance);
    if (summaries.length === 0) {
      const tr = el("tr");
      const td = el("td", "muted", "No attendance records yet.");
      td.colSpan = 7;
      tr.appendChild(td);
      summaryTbody.appendChild(tr);
      return;
    }

    for (const item of summaries) {
      const tr = el("tr");
      tr.appendChild(el("th", null, item.rollNo));
      tr.appendChild(el("td", null, item.name));
      tr.appendChild(el("td", null, item.totalClasses));
      tr.appendChild(el("td", null, item.attendedCount));
      tr.appendChild(el("td", null, item.absentCount));
      tr.appendChild(
        el("td", null, item.totalClasses > 0 ? `${item.attendancePercentage}%` : "N/A")
      );
      const badgeTd = el("td");
      if (item.totalClasses === 0) {
        badgeTd.appendChild(el("span", "muted", "—"));
      } else if (item.isLowAttendance) {
        badgeTd.appendChild(el("span", "badge badge-warn", "LOW"));
      } else {
        badgeTd.appendChild(el("span", "badge badge-pass", "OK"));
      }
      tr.appendChild(badgeTd);
      summaryTbody.appendChild(tr);
    }
  }

  function renderResultsAndReportCard() {
    const studentMap = new Map(state.students.map((s) => [s.id, s]));
    const tbody = document.getElementById("results-tbody");
    tbody.replaceChildren();

    const enriched = state.results
      .map((r) => Core.enrichResult(r, studentMap.get(r.studentId)))
      .sort((a, b) => a.rollNo.localeCompare(b.rollNo) || a.subject.localeCompare(b.subject));

    if (enriched.length === 0) {
      const tr = el("tr");
      const td = el("td", "muted", "No exam results recorded yet.");
      td.colSpan = 8;
      tr.appendChild(td);
      tbody.appendChild(tr);
    } else {
      for (const r of enriched) {
        const tr = el("tr");
        tr.appendChild(el("th", null, r.rollNo));
        tr.appendChild(el("td", null, r.studentName));
        tr.appendChild(el("td", null, r.examName));
        tr.appendChild(el("td", null, r.subject));
        tr.appendChild(el("td", null, `${r.marksObtained}/${r.maxMarks}`));
        tr.appendChild(el("td", null, `${r.percentage}%`));

        const gradeTd = el("td");
        gradeTd.appendChild(
          el("span", `badge ${r.passed ? "badge-pass" : "badge-fail"}`, r.grade)
        );
        tr.appendChild(gradeTd);

        const actionTd = el("td");
        const delBtn = el("button", "btn btn-danger btn-sm", "Delete");
        delBtn.type = "button";
        delBtn.addEventListener("click", () => handleDeleteResult(r));
        actionTd.appendChild(delBtn);
        tr.appendChild(actionTd);
        tbody.appendChild(tr);
      }
    }

    // Report card panel
    const cardBox = document.getElementById("report-card-view");
    cardBox.replaceChildren();
    const selectedId = document.getElementById("res-student").value;
    const student = studentMap.get(selectedId);
    if (!student) {
      cardBox.appendChild(
        el("p", "muted", "Select a student above to view their complete report card.")
      );
      return;
    }

    const card = Core.computeReportCard(student, state.results, state.attendance);
    const meta = el("div", "report-meta");
    meta.appendChild(el("strong", null, `${card.student.name} (${card.student.rollNo})`));
    meta.appendChild(
      el("span", "muted", `${card.student.department} • Semester ${card.student.semester}`)
    );
    meta.appendChild(
      el(
        "span",
        "muted",
        `Attendance: ${card.attendanceSummary.attendancePercentage}% (${card.attendanceSummary.attendedCount}/${card.attendanceSummary.totalClasses} classes)`
      )
    );
    cardBox.appendChild(meta);

    if (card.results.length === 0) {
      cardBox.appendChild(el("p", "muted", "No exam results recorded for this student yet."));
      return;
    }

    for (const r of card.results) {
      const row = el("div");
      row.style.display = "flex";
      row.style.justifyContent = "space-between";
      row.style.gap = "0.5rem";
      row.appendChild(el("span", null, `${r.subject} (${r.examName})`));
      const right = el(
        "strong",
        null,
        `${r.marksObtained}/${r.maxMarks} (${r.percentage}% • ${r.grade})`
      );
      row.appendChild(right);
      cardBox.appendChild(row);
    }

    const summary = el("div", "report-summary");
    summary.appendChild(el("div", null, `Total: ${card.totalObtained}/${card.totalMax}`));
    summary.appendChild(el("div", null, `Overall: ${card.overallPercentage}% (${card.overallGrade})`));
    summary.appendChild(el("div", null, `GPA (4.0): ${card.gpa}`));
    const statusWrap = el("div");
    statusWrap.appendChild(
      el(
        "span",
        `badge ${card.overallStatus === "PASS" ? "badge-pass" : "badge-fail"}`,
        card.overallStatus
      )
    );
    summary.appendChild(statusWrap);
    cardBox.appendChild(summary);
  }

  function renderAll() {
    renderDashboard();
    renderStudents();
    renderAttendance();
    renderResultsAndReportCard();
  }

  // -------------------------------------------------------------------
  // Event Handlers
  // -------------------------------------------------------------------
  function startEditStudent(student) {
    document.getElementById("student-edit-id").value = student.id;
    document.getElementById("stu-roll").value = student.rollNo;
    document.getElementById("stu-name").value = student.name;
    document.getElementById("stu-dept").value = student.department;
    document.getElementById("stu-sem").value = String(student.semester);
    document.getElementById("stu-email").value = student.email;
    document.getElementById("stu-phone").value = student.phone;

    document.getElementById("student-form-title").textContent = `Edit Student (${student.rollNo})`;
    document.getElementById("btn-save-student").textContent = "Update Student";
    document.getElementById("btn-cancel-edit").hidden = false;
    syncIdFieldLabel();
    document.getElementById("stu-roll").focus();
  }

  function clearStudentForm() {
    document.getElementById("student-form").reset();
    document.getElementById("student-edit-id").value = "";
    document.getElementById("stu-sem").value = "1";
    document.getElementById("student-form-title").textContent = "Add New Student";
    document.getElementById("btn-save-student").textContent = "Add Student";
    document.getElementById("btn-cancel-edit").hidden = true;
    syncIdFieldLabel();
  }

  function handleStudentSubmit(e) {
    e.preventDefault();
    const form = e.currentTarget;
    if (!form.checkValidity()) {
      const firstInvalid = form.querySelector(":invalid");
      if (firstInvalid) firstInvalid.focus();
      return;
    }

    const editingId = document.getElementById("student-edit-id").value || null;
    const raw = {
      rollNo: document.getElementById("stu-roll").value,
      name: document.getElementById("stu-name").value,
      department: document.getElementById("stu-dept").value,
      semester: document.getElementById("stu-sem").value,
      email: document.getElementById("stu-email").value,
      phone: document.getElementById("stu-phone").value,
    };

    const result = Core.validateStudentInput(raw, state.students, editingId);
    if (!result.ok) {
      showStatus(result.error, "error");
      return;
    }

    if (editingId) {
      state.students = state.students.map((s) =>
        s.id === editingId ? { ...s, ...result.value } : s
      );
      showStatus(`Updated student ${result.value.rollNo}.`);
    } else {
      const id = `stu-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
      state.students.push({ id, ...result.value });
      showStatus(`Added student ${result.value.rollNo} (${result.value.name}).`);
    }

    Storage.saveState(state);
    clearStudentForm();
    renderAll();
  }

  async function handleDeleteStudent(student) {
    const ok = await openConfirmDialog(
      "Delete Student?",
      `Remove ${student.name} (${student.rollNo}) and all their attendance and exam records?`
    );
    if (!ok) return;

    state.students = state.students.filter((s) => s.id !== student.id);
    state.attendance = state.attendance.filter((a) => a.studentId !== student.id);
    state.results = state.results.filter((r) => r.studentId !== student.id);
    Storage.saveState(state);
    if (document.getElementById("student-edit-id").value === student.id) {
      clearStudentForm();
    }
    renderAll();
    showStatus(`Deleted student ${student.rollNo}.`);
  }

  function handleSaveAttendance() {
    if (state.students.length === 0) {
      showStatus("Add students before marking attendance.", "error");
      return;
    }

    const dateInput = document.getElementById("att-date");
    const subjectInput = document.getElementById("att-subject");
    const check = Core.validateAttendanceInput(dateInput.value, subjectInput.value);
    if (!check.ok) {
      showStatus(check.error, "error");
      return;
    }

    const { date, subject } = check.value;
    // Remove previous entries for same date + subject, then append current
    state.attendance = state.attendance.filter(
      (a) => !(a.date === date && a.subject.toLowerCase() === subject.toLowerCase())
    );
    for (const [studentId, status] of pendingAttendance.entries()) {
      state.attendance.push({ studentId, date, subject, status });
    }

    Storage.saveState(state);
    renderAll();
    showStatus(`Saved attendance for ${pendingAttendance.size} student(s) on ${date} (${subject}).`);
  }

  function handleMarkAllPresent() {
    for (const key of pendingAttendance.keys()) {
      pendingAttendance.set(key, "Present");
    }
    document.querySelectorAll("#att-mark-tbody select").forEach((sel) => {
      sel.value = "Present";
    });
    showStatus("Marked all students Present (click Save Attendance to store).");
  }

  function handleResultSubmit(e) {
    e.preventDefault();
    const form = e.currentTarget;
    if (!form.checkValidity()) {
      const firstInvalid = form.querySelector(":invalid");
      if (firstInvalid) firstInvalid.focus();
      return;
    }

    const raw = {
      studentId: document.getElementById("res-student").value,
      examName: document.getElementById("res-exam").value,
      subject: document.getElementById("res-subject").value,
      marksObtained: document.getElementById("res-marks").value,
      maxMarks: document.getElementById("res-max").value,
    };

    const check = Core.validateResultInput(raw);
    if (!check.ok) {
      showStatus(check.error, "error");
      return;
    }

    const val = check.value;
    const existingIdx = state.results.findIndex(
      (r) =>
        r.studentId === val.studentId &&
        r.examName.toLowerCase() === val.examName.toLowerCase() &&
        r.subject.toLowerCase() === val.subject.toLowerCase()
    );

    if (existingIdx >= 0) {
      state.results[existingIdx] = { ...state.results[existingIdx], ...val };
      showStatus(`Updated result for ${val.subject} (${val.examName}).`);
    } else {
      const id = `res-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
      state.results.push({ id, ...val });
      showStatus(`Saved result for ${val.subject} (${val.examName}).`);
    }

    Storage.saveState(state);
    document.getElementById("res-subject").value = "";
    document.getElementById("res-marks").value = "";
    renderAll();
  }

  async function handleDeleteResult(result) {
    const ok = await openConfirmDialog(
      "Delete Result?",
      `Remove ${result.subject} (${result.examName}) marks for ${result.studentName}?`
    );
    if (!ok) return;

    state.results = state.results.filter((r) => r.id !== result.id);
    Storage.saveState(state);
    renderAll();
    showStatus("Result deleted.");
  }

  function handleSeedData() {
    if (state.students.length > 0) {
      showStatus("Sample data not loaded because students already exist. Use Reset All first.", "error");
      return;
    }
    state = Core.getSampleDataset(new Date().toISOString().slice(0, 10));
    Storage.saveState(state);
    renderAll();
    showStatus("Loaded 5 sample students with attendance and exam results.");
  }

  async function handleResetData() {
    const ok = await openConfirmDialog(
      "Reset All Data?",
      "This will permanently delete all students, attendance records, and results from this browser.",
      "Reset All"
    );
    if (!ok) return;
    state = Storage.clearState();
    clearStudentForm();
    renderAll();
    showStatus("All data cleared.");
  }

  function handleExportStudents() {
    if (state.students.length === 0) {
      showStatus("No students to export.", "error");
      return;
    }
    Storage.downloadCsv("students.csv", Core.buildStudentsCsv(state.students));
    showStatus("Exported students.csv.");
  }

  function handleExportReportCard() {
    const studentId = document.getElementById("res-student").value;
    const student = state.students.find((s) => s.id === studentId);
    if (!student) {
      showStatus("Select a student first.", "error");
      return;
    }
    const card = Core.computeReportCard(student, state.results, state.attendance);
    Storage.downloadCsv(`report_card_${student.rollNo}.csv`, Core.buildReportCardCsv(card));
    showStatus(`Exported report_card_${student.rollNo}.csv.`);
  }

  function syncIdFieldLabel() {
    const dept = document.getElementById("stu-dept").value.trim().toUpperCase();
    const isUsn = dept === "CSE-AIML";
    const label = document.getElementById("stu-roll-label");
    label.replaceChildren(
      document.createTextNode(isUsn ? "USN Number " : "USN / Roll Number "),
      (() => {
        const star = document.createElement("span");
        star.setAttribute("aria-hidden", "true");
        star.textContent = "*";
        return star;
      })()
    );
    document.getElementById("stu-roll-hint").textContent = isUsn
      ? "Format: CI001 to CI005 (CSE-AIML USN)"
      : "Format: Letters & digits, e.g. CI001";
    document.getElementById("stu-roll").placeholder = isUsn ? "CI001" : "CI001 / CS101";
    document.getElementById("stu-roll-error").innerHTML =
      '<span role="img" aria-label="Error">❌</span> ' +
      (isUsn
        ? "Enter a valid USN Number (e.g. CI001)."
        : "Enter a valid USN / Roll Number (2–15 letters or digits).");
  }

  // -------------------------------------------------------------------
  // Bootstrapping
  // -------------------------------------------------------------------
  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("att-date").value = new Date().toISOString().slice(0, 10);

    initTabs();
    initAccessibleValidation();

    document.getElementById("stu-dept").addEventListener("input", syncIdFieldLabel);
    document.getElementById("stu-dept").addEventListener("change", syncIdFieldLabel);
    document.getElementById("student-form").addEventListener("submit", handleStudentSubmit);
    document.getElementById("btn-clear-student").addEventListener("click", clearStudentForm);
    document.getElementById("btn-cancel-edit").addEventListener("click", clearStudentForm);
    document.getElementById("stu-search").addEventListener("input", renderStudents);
    document.getElementById("stu-dept-filter").addEventListener("change", renderStudents);

    document.getElementById("btn-load-attendance").addEventListener("click", renderAttendance);
    document.getElementById("btn-mark-all-present").addEventListener("click", handleMarkAllPresent);
    document.getElementById("btn-save-attendance").addEventListener("click", handleSaveAttendance);

    document.getElementById("result-form").addEventListener("submit", handleResultSubmit);
    document.getElementById("res-student").addEventListener("change", renderResultsAndReportCard);

    document.getElementById("btn-seed-data").addEventListener("click", handleSeedData);
    document.getElementById("btn-reset-data").addEventListener("click", handleResetData);
    document.getElementById("btn-export-students").addEventListener("click", handleExportStudents);
    document
      .getElementById("btn-export-report-card")
      .addEventListener("click", handleExportReportCard);

    renderAll();
  });
})();
