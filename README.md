# Blood Donation Camp Register (Pure Python + NiceGUI)

A 100% Python **Blood Donation Camp Register** featuring a **NiceGUI** graphical interface styled with an Apple Liquid Glass red-and-white aesthetic, an indexed **SQLite** database, a zero-dependency **Terminal CLI**, structured audit logging, an **Emergency ABO/Rh Donor Matching Engine**, and an automated unit test suite—with **no HTML files**.

## Project Files
- `gui_app.py` — Pure Python NiceGUI app (live search, defensive validation demo, ECharts analytics, and emergency donor matcher)
- `blood_register.py` — Zero-dependency Python 3.10+ Terminal CLI
- `core.py` — Eligibility rule engine, ABO/Rh compatibility matrix, analytics, and structured logging
- `repository.py` — Indexed SQLite database layer (`blood_camp.db`) + CSV/JSON import & export
- `tests/test_blood_register.py` — Automated unit test suite (9 tests)
- `sample_donors.json` & `sample_donors.csv` — 40 pre-seeded realistic volunteer records

## Quick Start

### 1. Install NiceGUI & Launch the GUI
```bash
pip install nicegui
python gui_app.py
```
This opens the app automatically at `http://127.0.0.1:8080`.

### 2. Run the Zero-Dependency Terminal CLI
```bash
python blood_register.py
```

### 3. Run the Automated Unit Tests
```bash
python -m unittest discover -s tests -v
```
