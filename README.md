# Student Management System

A Python Desktop (Tkinter) and CLI application with SQLite persistence for managing **student records**, **daily attendance**, and **exam results & report cards**.

## Features

- **Dashboard**: Live overview of total students, departments, average attendance, low-attendance alerts (`< 75%`), average exam score, and pass rate.
- **Student Records**: Add, update, delete, search, and filter students by department, plus CSV export.
- **Attendance Tracking**: Bulk daily attendance marking (`Present`, `Absent`, `Late`) by date and subject, plus per-student attendance percentage and low-attendance flagging.
- **Results & Report Cards**: Record subject marks by exam, automatically compute percentages, letter grades (`A+` to `F`), 4.0-scale GPA, pass/fail status, and export formatted report cards to CSV.
- **Dual Interface**: Runs as a **Tkinter Desktop GUI** by default or as an **Interactive CLI** (`--cli`), with zero third-party dependencies (Python standard library only).

## Project Structure

```text
.
├── web/                 # Responsive Web App (HTML, CSS, JavaScript + localStorage)
│   ├── index.html       # Semantic UI with 4 tabs & confirmation dialog
│   ├── css/styles.css   # Responsive layout & container-query tables
│   ├── js/
│   │   ├── core.js      # Validation, grading, report card & stats logic
│   │   ├── storage.js   # localStorage persistence & CSV export
│   │   └── app.js       # DOM rendering, events & accessible validation
│   └── tests/core.test.mjs
├── main.py              # Python Desktop/CLI entrypoint (--cli, --seed, --db)
├── sms/                 # Python SQLite + Tkinter GUI + CLI package
└── tests/
    └── test_sms.py      # Python unit tests
```

## Quick Start

### Option A: Responsive Web App (HTML/CSS/JS)
Open [web/index.html](web/index.html) directly in your browser, or serve it locally:
```bash
python -m http.server 8080 --directory web
```
Then visit `http://localhost:8080` and click **Load Sample Data**.

Run the JavaScript unit tests:
```bash
node --test web/tests/core.test.mjs
```

### Option B: Python Desktop GUI / CLI

### 1. Launch the Desktop GUI (with sample data)
```bash
python main.py --seed
```

### 2. Launch the Interactive CLI
```bash
python main.py --cli --seed
```

### 3. Run Unit Tests
```bash
python -m unittest discover -s tests -v
```
