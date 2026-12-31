import database
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    database.DB_PATH = Path(folder) / "test.db"
    database.init_db()

    task = {
        "task": "Assignment 1",
        "module": "SC1007",
        "category": "Assignment",
        "deadline_date": "2027-01-25",
        "deadline_time": "23:59",
        "event_type": "new",
        "evidence_verified": True
    }

    # Test 1: Original deadline
    database.save_analysis("Original announcement", [task])

    records = database.get_all_deadlines()
    assert len(records) == 1
    deadline_id = records[0]["id"]
    print("PASS: Original deadline saved")

    # Test 2: Deadline extension
    updated = task.copy()
    updated["deadline_date"] = "2027-01-30"
    updated["event_type"] = "updated"

    database.save_analysis("Extension announcement", [updated])

    records = database.get_all_deadlines()
    assert len(records) == 1
    assert records[0]["deadline_date"] == "2027-01-30"
    print("PASS: Existing deadline updated")

    # Test 3: Repeated extension
    database.save_analysis("Extension reminder", [updated])

    assert len(database.get_deadline_history(deadline_id)) == 1
    print("PASS: Redundant update prevented")

    # Test 4: Invalid date
    invalid = updated.copy()
    invalid["deadline_date"] = "2027-02-30"

    database.save_analysis("Invalid announcement", [invalid])

    records = database.get_all_deadlines()
    original = next(r for r in records if r["id"] == deadline_id)

    assert original["deadline_date"] == "2027-01-30"
    assert all(r["deadline_date"] != "2027-02-30" for r in records)
    print("PASS: Invalid date rejected")

    # Remove the separate invalid-date record before cancellation
    conn = database.get_connection()
    conn.execute(
        "DELETE FROM deadlines WHERE id != ?",
        (deadline_id,)
    )
    conn.commit()
    conn.close()

    # Test 5: Cancellation
    cancelled = updated.copy()
    cancelled["event_type"] = "cancelled"

    database.save_analysis("Cancellation announcement", [cancelled])

    records = database.get_all_deadlines()
    assert records[0]["status"] == "cancelled"
    print("PASS: Cancellation successful")

    # Test 6: Change history
    history = database.get_deadline_history(deadline_id)
    assert len(history) == 2
    print("PASS: Change history preserved")

    print("\nAll deadline change tests passed!")