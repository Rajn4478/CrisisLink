from datetime import datetime, timezone
from typing import Optional
import sqlite3, re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE = Path(__file__).resolve().parent
DB = BASE / "crisislink.db"

app = FastAPI(title="CrisisLink", version="1.0.0",
              description="Local academic prototype for emergency information management")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

CATEGORIES = {
    "Fire": ["fire", "burning", "smoke", "flames"],
    "Flood": ["flood", "waterlogging", "water rising", "submerged"],
    "Medical": ["injured", "medical", "ambulance", "bleeding", "unconscious"],
    "Rescue": ["trapped", "rescue", "stuck", "stranded", "help"],
    "Road Blockage": ["blocked road", "road blocked", "traffic blocked", "bridge damaged"],
    "Infrastructure Damage": ["building collapsed", "crack", "damage", "power line"]
}

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS reports(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            source TEXT NOT NULL,
            location TEXT,
            category TEXT NOT NULL,
            urgency TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Needs Review',
            confidence REAL NOT NULL,
            created_at TEXT NOT NULL,
            reviewer_note TEXT DEFAULT ''
        )
        """)

def analyse(message: str):
    text = message.lower()
    matches = []
    for category, words in CATEGORIES.items():
        score = sum(1 for word in words if word in text)
        if score:
            matches.append((score, category))
    if not matches:
        return "Other / Unclassified", 0.35
    matches.sort(reverse=True)
    score, category = matches[0]
    confidence = min(0.95, 0.55 + score * 0.12)
    return category, round(confidence, 2)

def urgency_for(category, message):
    t = message.lower()
    high_words = ["trapped", "critical", "severely injured", "collapsed", "urgent", "people inside"]
    if any(w in t for w in high_words) or category in ["Fire", "Rescue"]:
        return "High"
    if category in ["Flood", "Medical", "Infrastructure Damage"]:
        return "Medium"
    return "Needs Assessment"

class ReportIn(BaseModel):
    message: str = Field(min_length=5, max_length=3000)
    source: str = Field(default="Citizen Portal", min_length=2, max_length=120)
    location: Optional[str] = Field(default="", max_length=250)

class ReviewIn(BaseModel):
    action: str
    note: str = ""

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")

@app.get("/api/reports")
def list_reports():
    with connect() as con:
        rows = con.execute("SELECT * FROM reports ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]

@app.get("/api/stats")
def stats():
    with connect() as con:
        total = con.execute("SELECT COUNT(*) n FROM reports").fetchone()["n"]
        needs = con.execute("SELECT COUNT(*) n FROM reports WHERE status='Needs Review'").fetchone()["n"]
        corroborated = con.execute("SELECT COUNT(*) n FROM reports WHERE status='Corroborated'").fetchone()["n"]
        disputed = con.execute("SELECT COUNT(*) n FROM reports WHERE status='Disputed'").fetchone()["n"]
        verified = con.execute("SELECT COUNT(*) n FROM reports WHERE status='Verified'").fetchone()["n"]
    return {"new_reports": total, "needs_review": needs, "corroborated": corroborated,
            "disputed": disputed, "verified": verified}

@app.post("/api/reports")
def create_report(payload: ReportIn):
    category, confidence = analyse(payload.message)
    urgency = urgency_for(category, payload.message)
    now = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    with connect() as con:
        # Exact duplicate check: do not silently delete; return existing record.
        existing = con.execute(
            "SELECT * FROM reports WHERE lower(trim(message))=lower(trim(?)) AND lower(trim(source))=lower(trim(?))",
            (payload.message, payload.source)
        ).fetchone()
        if existing:
            return {"duplicate": True, "report": dict(existing)}
        cur = con.execute(
            """INSERT INTO reports(message,source,location,category,urgency,status,confidence,created_at)
               VALUES(?,?,?,?,?,'Needs Review',?,?)""",
            (payload.message, payload.source, payload.location or "", category, urgency, confidence, now)
        )
        row = con.execute("SELECT * FROM reports WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"duplicate": False, "report": dict(row)}

@app.post("/api/reports/{report_id}/review")
def review_report(report_id: int, payload: ReviewIn):
    allowed = {"corroborate": "Corroborated", "verify": "Verified",
               "dispute": "Disputed", "reject": "Rejected", "review": "Needs Review"}
    if payload.action not in allowed:
        raise HTTPException(400, "Action must be corroborate, verify, dispute, reject or review")
    with connect() as con:
        row = con.execute("SELECT id FROM reports WHERE id=?", (report_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Report not found")
        con.execute("UPDATE reports SET status=?, reviewer_note=? WHERE id=?",
                    (allowed[payload.action], payload.note, report_id))
        updated = con.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    return dict(updated)

@app.delete("/api/reports")
def clear_reports():
    with connect() as con:
        con.execute("DELETE FROM reports")
    return {"message": "Demo reports cleared"}

if __name__ == "__main__":
    import uvicorn
    import os
    uvicorn.run("app:app", host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
