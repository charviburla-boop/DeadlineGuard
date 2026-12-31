
import sqlite3
import re
from datetime import date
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

# Generate a standardised task name
def normalise_task(task, module=None):

    task = (task or "").lower()

    if module:
        task = re.sub(
            r"\b" + re.escape(module.lower()) + r"\b",
            "",
            task
        )

    task = re.sub(r"[^a-z0-9]+", " ", task)

    return " ".join(task.split())
def is_valid_date(value):
    if not value:
        return False

    try:
        date.fromisoformat(value)
        return True
    except (ValueError, TypeError):
        return False

# Find an existing matching deadline
def find_matching_deadline(conn, item):

    module = (item.get("module") or "").strip().upper()

    task = normalise_task(
        item.get("task"),
        module
    )

    if not module or not task:
        return None

    rows = conn.execute(
        """
        SELECT * FROM deadlines
        WHERE UPPER(TRIM(module)) = ?
        """,
        (module,)
    ).fetchall()

    matches = []

    for row in rows:

        existing_task = normalise_task(
            row["task"],
            row["module"]
        )

        if existing_task == task:
            matches.append(dict(row))

    if len(matches) == 1:
        return matches[0]

    return None

# Update an existing deadline and record its history
def update_deadline(conn, existing, item, email_id):

    event_type = item.get("event_type")

    old_date = existing["deadline_date"]
    old_time = existing["deadline_time"]

    if event_type == "cancelled":

        new_date = old_date
        new_time = old_time
        status = "cancelled"

    else:

        new_date = item.get("deadline_date")
        new_time = item.get("deadline_time")
        status = existing["status"]
            # Skip updates when nothing has changed
    if (
        old_date == new_date
        and old_time == new_time
        and existing["status"] == status
    ):
        return


    # Record the change
    conn.execute(
        """
        INSERT INTO deadline_history (
            deadline_id,
            email_id,
            old_date,
            new_date,
            old_time,
            new_time,
            change_type
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            existing["id"],
            email_id,
            old_date,
            new_date,
            old_time,
            new_time,
            event_type
        )
    )

    # Update the existing deadline
    conn.execute(
        """
        UPDATE deadlines
        SET email_id = ?,
            deadline_date = ?,
            deadline_time = ?,
            action = ?,
            event_type = ?,
            evidence = ?,
            evidence_verified = ?,
            status = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (
            email_id,
            new_date,
            new_time,
            item.get("action"),
            event_type,
            item.get("evidence"),
            int(bool(item.get("evidence_verified"))),
            status,
            existing["id"]
        )
    )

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
            # Remove invalid deadline dates
            if not is_valid_date(item.get("deadline_date")):
                item["deadline_date"] = None

            existing = find_matching_deadline(conn, item)

            event_type = item.get("event_type")

            if (
                existing
                and item.get("evidence_verified")
                and (
                    event_type == "cancelled"
                    or (
                        event_type == "updated"
                        and is_valid_date(item.get("deadline_date"))
                        and existing["status"] != "cancelled"
                    )
                )
            ):

                update_deadline(
                    conn, existing, item, email_id
                )

                continue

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

# Retrieve changes made to a deadline
def get_deadline_history(deadline_id):

    conn = get_connection()

    try:

        rows = conn.execute(
            """
            SELECT * FROM deadline_history
            WHERE deadline_id = ?
            ORDER BY id
            """,
            (deadline_id,)
        ).fetchall()

        return [dict(row) for row in rows]

    finally:

        conn.close()
# Initialise database when executed directly
if __name__ == "__main__":

    init_db()

    print("DeadlineGuard database created successfully.")
