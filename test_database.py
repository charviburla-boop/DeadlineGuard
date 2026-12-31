
import database
from pathlib import Path
from tempfile import TemporaryDirectory


with TemporaryDirectory() as folder:

    database.DB_PATH = Path(folder) / "test.db"

    database.init_db()

    email = "Submit SC1007 Assignment 1 by 25 January 2027."

    deadlines = [
        {
            "task": "Assignment 1",
            "module": "SC1007",
            "category": "Assignment",
            "deadline_date": "2027-01-25",
            "deadline_time": "23:59",
            "action": "Submit assignment",
            "event_type": "new",
            "evidence": email,
            "evidence_verified": True
        }
    ]

    print("Before saving:", database.email_exists(email))

    database.save_analysis(email, deadlines)

    print("After saving:", database.email_exists(email))

    print("Total deadlines:", len(database.get_all_deadlines()))

    print("Total emails:", len(database.get_email_history()))

    print("Duplicate with capital letters:",
          database.email_exists(email.upper()))

    database.clear_database()

    print("After clearing:", len(database.get_all_deadlines()))
