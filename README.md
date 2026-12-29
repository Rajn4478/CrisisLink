[README.md](https://github.com/user-attachments/files/36981690/README.md)# CrisisLink – Local Running Prototype

This is a beginner-friendly local prototype for the CrisisLink academic project.

## Included
- Python + FastAPI backend
- SQLite local database (no PostgreSQL setup needed)
- Browser dashboard (HTML, CSS, JavaScript)
- Basic keyword-based emergency category suggestion
- Exact duplicate report check
- Human review actions: Needs Review, Corroborated, Verified, Disputed, Rejected
- Sample dashboard counters

## Run on Windows
1. Install Python 3.10 or newer and select **Add Python to PATH**.
2. Extract this ZIP.
3. Double-click `run_windows.bat`.
4. Wait for package installation and server start.
5. Open `http://127.0.0.1:8000` in Chrome.

## Manual run in VS Code terminal
```bash
py -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
python app.py
```

## Important project note
This is a working academic MVP, not a production emergency-response system.
The current classifier is a transparent keyword-based baseline, not a trained Transformer/DistilBERT model.
SQLite is used for easy local setup instead of PostgreSQL/PostGIS.
The map is represented by a location text field; geocoding and GIS integration are not included yet.
Do not use this prototype for real emergency decisions. It does not contact emergency services or dispatch responders.

API docs: `http://127.0.0.1:8000/docs`

