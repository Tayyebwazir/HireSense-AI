"""
IntelliHire - Database layer (SQLite)
Handles all persistence for Jobs, Candidates, and Interviews.
"""
import sqlite3
import json
import uuid
import datetime as dt
from contextlib import contextmanager

from config import DB_PATH


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                required_skills TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                name TEXT,
                email TEXT,
                phone TEXT,
                resume_path TEXT,
                parsed_data TEXT,
                score REAL,
                score_breakdown TEXT,
                score_reason TEXT,
                status TEXT DEFAULT 'Screened',
                interview_token TEXT UNIQUE,
                created_at TEXT NOT NULL,
                FOREIGN KEY (job_id) REFERENCES jobs (id)
            );

            CREATE TABLE IF NOT EXISTS interviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER NOT NULL,
                transcript TEXT,
                evaluation TEXT,
                report_path TEXT,
                status TEXT DEFAULT 'Pending',
                created_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY (candidate_id) REFERENCES candidates (id)
            );

            CREATE TABLE IF NOT EXISTS agent_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                total_candidates INTEGER DEFAULT 0,
                shortlisted_count INTEGER DEFAULT 0,
                skipped_count INTEGER DEFAULT 0,
                llm_reasoning TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (job_id) REFERENCES jobs (id)
            );

            CREATE TABLE IF NOT EXISTS agent_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL,
                candidate_id INTEGER NOT NULL,
                decision TEXT NOT NULL,
                reason TEXT,
                email_sent INTEGER DEFAULT 0,
                FOREIGN KEY (run_id) REFERENCES agent_runs (id),
                FOREIGN KEY (candidate_id) REFERENCES candidates (id)
            );
            """
        )


# ---------------- Jobs ----------------

def add_job(title, description, required_skills):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO jobs (title, description, required_skills, created_at) VALUES (?, ?, ?, ?)",
            (title, description, required_skills, dt.datetime.now().isoformat()),
        )
        return cur.lastrowid


def get_jobs():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()


def get_job(job_id):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()


# ---------------- Candidates ----------------

def add_candidate(job_id, name, email, phone, resume_path, parsed_data):
    token = uuid.uuid4().hex
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO candidates
               (job_id, name, email, phone, resume_path, parsed_data, interview_token, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (job_id, name, email, phone, resume_path, json.dumps(parsed_data),
             token, dt.datetime.now().isoformat()),
        )
        return cur.lastrowid, token


def update_candidate_score(candidate_id, score, breakdown, reason):
    with get_conn() as conn:
        conn.execute(
            "UPDATE candidates SET score = ?, score_breakdown = ?, score_reason = ? WHERE id = ?",
            (score, json.dumps(breakdown), reason, candidate_id),
        )


def update_candidate_status(candidate_id, status):
    with get_conn() as conn:
        conn.execute("UPDATE candidates SET status = ? WHERE id = ?", (status, candidate_id))


def get_candidates_by_job(job_id):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM candidates WHERE job_id = ? ORDER BY score DESC", (job_id,)
        ).fetchall()


def get_all_candidates():
    with get_conn() as conn:
        return conn.execute(
            """SELECT c.*, j.title AS job_title FROM candidates c
               JOIN jobs j ON c.job_id = j.id
               ORDER BY c.created_at DESC"""
        ).fetchall()


def get_candidate(candidate_id):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()


def get_candidate_by_token(token):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM candidates WHERE interview_token = ?", (token,)).fetchone()


# ---------------- Interviews ----------------

def get_existing_interview(candidate_id):
    """Return the most recent in-progress or completed interview for a candidate."""
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM interviews WHERE candidate_id = ? ORDER BY created_at DESC LIMIT 1",
            (candidate_id,),
        ).fetchone()


def create_interview(candidate_id):

    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO interviews (candidate_id, status, created_at) VALUES (?, 'In Progress', ?)",
            (candidate_id, dt.datetime.now().isoformat()),
        )
        return cur.lastrowid


def complete_interview(interview_id, transcript, evaluation, report_path):
    with get_conn() as conn:
        conn.execute(
            """UPDATE interviews SET transcript = ?, evaluation = ?, report_path = ?,
               status = 'Completed', completed_at = ? WHERE id = ?""",
            (json.dumps(transcript), json.dumps(evaluation), report_path,
             dt.datetime.now().isoformat(), interview_id),
        )


def get_interview_by_candidate(candidate_id):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM interviews WHERE candidate_id = ? ORDER BY created_at DESC LIMIT 1",
            (candidate_id,),
        ).fetchone()


def get_all_interviews():
    with get_conn() as conn:
        return conn.execute(
            """SELECT i.*, c.name AS candidate_name, c.email, j.title AS job_title
               FROM interviews i
               JOIN candidates c ON i.candidate_id = c.id
               JOIN jobs j ON c.job_id = j.id
               ORDER BY i.created_at DESC"""
        ).fetchall()


# ---------------- Dashboard stats ----------------

def get_dashboard_stats():
    with get_conn() as conn:
        active_jobs = conn.execute("SELECT COUNT(*) c FROM jobs").fetchone()["c"]
        total_candidates = conn.execute("SELECT COUNT(*) c FROM candidates").fetchone()["c"]
        interviews_scheduled = conn.execute(
            "SELECT COUNT(*) c FROM interviews"
        ).fetchone()["c"]
        screened = conn.execute(
            "SELECT COUNT(*) c FROM candidates WHERE score IS NOT NULL"
        ).fetchone()["c"]
        screening_rate = round((screened / total_candidates) * 100, 1) if total_candidates else 0
        return {
            "active_jobs": active_jobs,
            "total_candidates": total_candidates,
            "interviews_scheduled": interviews_scheduled,
            "screening_rate": screening_rate,
        }


# ---------------- Agent Runs ----------------

def create_agent_run(job_id, total, shortlisted, skipped, reasoning):
    """Persist one agent run record and return its id."""
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO agent_runs
               (job_id, total_candidates, shortlisted_count, skipped_count, llm_reasoning, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (job_id, total, shortlisted, skipped, reasoning, dt.datetime.now().isoformat()),
        )
        return cur.lastrowid


def log_agent_decision(run_id, candidate_id, decision, reason, email_sent=False):
    """Record the agent's decision for one candidate."""
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO agent_decisions (run_id, candidate_id, decision, reason, email_sent)
               VALUES (?, ?, ?, ?, ?)""",
            (run_id, candidate_id, decision, reason, int(email_sent)),
        )


def get_agent_runs_for_job(job_id):
    """Return all agent runs for a job, newest first."""
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM agent_runs WHERE job_id = ? ORDER BY created_at DESC",
            (job_id,),
        ).fetchall()


def get_all_agent_runs():
    """Return all agent runs joined with job title, newest first."""
    with get_conn() as conn:
        return conn.execute(
            """SELECT ar.*, j.title AS job_title
               FROM agent_runs ar
               JOIN jobs j ON ar.job_id = j.id
               ORDER BY ar.created_at DESC""",
        ).fetchall()


def get_decisions_for_run(run_id):
    """Return all per-candidate decisions for a run, with candidate name + email."""
    with get_conn() as conn:
        return conn.execute(
            """SELECT ad.*, c.name AS candidate_name, c.email, c.score
               FROM agent_decisions ad
               JOIN candidates c ON ad.candidate_id = c.id
               WHERE ad.run_id = ?
               ORDER BY c.score DESC""",
            (run_id,),
        ).fetchall()

