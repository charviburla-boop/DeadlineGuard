
import sqlite3
import hashlib
from pathlib import Path


# Database file location
DB_PATH = Path(__file__).parent / "deadlineguard.db"


# Connect to the database
def get_connection():

    conn = sqlite3.connect(DB_PATH)

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# Create database tables
def init_db():

    conn = get_connection()

    try:

        conn.executescript("""

        CREATE TABLE IF NOT EXISTS emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            email_hash TEXT NOT NULL UNIQUE,
            analysed_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS deadlines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_id INTEGER NOT NULL,
            task TEXT NOT NULL,
            module TEXT,
            category TEXT,
            deadline_date TEXT,
            deadline_time TEXT,
            action TEXT,
            event_type TEXT DEFAULT 'new',
            evidence TEXT,
            evidence_verified INTEGER DEFAULT 0,
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (email_id)
                REFERENCES emails(id)
        );

        CREATE TABLE IF NOT EXISTS deadline_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            deadline_id INTEGER NOT NULL,
            email_id INTEGER NOT NULL,
            old_date TEXT,
            new_date TEXT,
            old_time TEXT,
            new_time TEXT,
            change_type TEXT NOT NULL,
            changed_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (deadline_id)
                REFERENCES deadlines(id),

            FOREIGN KEY (email_id)
                REFERENCES emails(id)
        );

        """)

        conn.commit()

    finally:

        conn.close()


# Generate a fingerprint for duplicate detection
def generate_email_hash(email):

    normalised = " ".join(email.lower().split())

    return hashlib.sha256(
        normalised.encode("utf-8")
    ).hexdigest()


# Check whether an email already exists
def email_exists(email):

    conn = get_connection()

    try:

        row = conn.execute(
            "SELECT id FROM emails WHERE email_hash = ?",
            (generate_email_hash(email),)
        ).fetchone()

        return row is not None

    finally:

        conn.close()


# Save an email and its extracted deadlines
def save_analysis(email, deadlines):

    conn = get_connection()

    try:

        cursor = conn.execute(
            """
            INSERT INTO emails (content, email_hash)
            VALUES (?, ?)
            """,
            (email, generate_email_hash(email))
        )

        email_id = cursor.lastrowid

        for item in deadlines:

            status = (
                "cancelled"
                if item.get("event_type") == "cancelled"
                else "pending"
            )

            conn.execute(
                """
                INSERT INTO deadlines (
                    email_id,
                    task,
                    module,
                    category,
                    deadline_date,
                    deadline_time,
                    action,
                    event_type,
                    evidence,
                    evidence_verified,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    email_id,
                    item.get("task") or "Unnamed task",
                    item.get("module"),
                    item.get("category"),
                    item.get("deadline_date"),
                    item.get("deadline_time"),
                    item.get("action"),
                    item.get("event_type") or "new",
                    item.get("evidence"),
                    int(bool(item.get("evidence_verified"))),
                    status
                )
            )

        conn.commit()

        return email_id

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# Retrieve all deadline records
def get_all_deadlines():

    conn = get_connection()

    try:

        rows = conn.execute(
            """
            SELECT * FROM deadlines
            ORDER BY deadline_date IS NULL,
                     deadline_date,
                     deadline_time
            """
        ).fetchall()

        return [dict(row) for row in rows]

    finally:

        conn.close()


# Retrieve previously analysed emails
def get_email_history():

    conn = get_connection()

    try:

        rows = conn.execute(
            """
            SELECT emails.*,
                   COUNT(deadlines.id) AS deadline_count
            FROM emails
            LEFT JOIN deadlines
                ON emails.id = deadlines.email_id
            GROUP BY emails.id
            ORDER BY emails.id DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]

    finally:

        conn.close()


# Clear stored emails and deadlines
def clear_database():

    conn = get_connection()

    try:

        conn.execute("DELETE FROM deadline_history")

        conn.execute("DELETE FROM deadlines")

        conn.execute("DELETE FROM emails")

        conn.commit()

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()

# Initialise database when executed directly
if __name__ == "__main__":

    init_db()

    print("DeadlineGuard database created successfully.")
