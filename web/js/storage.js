/* Browser localStorage persistence and CSV download helpers. */

(function (root) {
  "use strict";

  const STORAGE_KEY = "sms_web_data_v1";

  function getEmptyState() {
    return {
      students: [],
      attendance: [],
      results: [],
    };
  }

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return getEmptyState();
      const parsed = JSON.parse(raw);
      return {
        students: Array.isArray(parsed.students) ? parsed.students : [],
        attendance: Array.isArray(parsed.attendance) ? parsed.attendance : [],
        results: Array.isArray(parsed.results) ? parsed.results : [],
      };
    } catch (_err) {
      return getEmptyState();
    }
  }

  function saveState(state) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  }

  function clearState() {
    localStorage.removeItem(STORAGE_KEY);
    return getEmptyState();
  }

  function downloadCsv(filename, csvContent) {
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  root.SMSStorage = {
    loadState,
    saveState,
    clearState,
    downloadCsv,
  };
})(window);
