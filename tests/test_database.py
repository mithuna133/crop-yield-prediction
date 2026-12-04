"""Tests for SQLite schema, password hashing, and prediction history isolation."""

import os
import tempfile

from backend.auth import hash_password, verify_password
from backend.database import (
    create_user,
    delete_prediction_by_id,
    get_connection,
    get_prediction_by_id,
    get_user_by_email,
    init_db,
    list_predictions_for_user,
    save_prediction,
)


def test_database_tables_and_user_isolation():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        init_db(db_path)

        conn = get_connection(db_path)
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        conn.close()
        assert {"users", "prediction_history"}.issubset(tables)

        pw_hash = hash_password("secret123")
        assert pw_hash != "secret123"
        assert verify_password("secret123", pw_hash)
        assert not verify_password("wrong", pw_hash)

        user_a = create_user("Ramesh", "ramesh@example.com", pw_hash, db_path)
        user_b = create_user("Suresh", "suresh@example.com", pw_hash, db_path)

        fetched = get_user_by_email("ramesh@example.com", db_path)
        assert fetched["id"] == user_a["id"]

        saved = save_prediction(
            user_id=user_a["id"],
            crop="Ragi",
            location="MANDYA, Karnataka",
            season="Kharif",
            input_data={"rainfall_mm": 450.0},
            predicted_yield=1.85,
            area_hectares=1.2,
            expected_production=2.22,
            db_path=db_path,
        )

        assert len(list_predictions_for_user(user_a["id"], db_path=db_path)) == 1
        assert len(list_predictions_for_user(user_b["id"], db_path=db_path)) == 0

        # User B cannot view or delete User A's record
        assert get_prediction_by_id(saved["id"], user_b["id"], db_path=db_path) is None
        assert not delete_prediction_by_id(saved["id"], user_b["id"], db_path=db_path)

        # User A can view and delete their own record
        assert get_prediction_by_id(saved["id"], user_a["id"], db_path=db_path) is not None
        assert delete_prediction_by_id(saved["id"], user_a["id"], db_path=db_path)
        assert len(list_predictions_for_user(user_a["id"], db_path=db_path)) == 0
