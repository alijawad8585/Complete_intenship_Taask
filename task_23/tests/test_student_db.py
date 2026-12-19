import sqlite3
import tempfile
import unittest
from pathlib import Path

from student_db import initialize_database, search_student, seed_sample_data


class StudentDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        db_path = Path(self.temp_dir.name) / "students.sqlite3"
        self.connection = initialize_database(db_path)
        self.addCleanup(self.connection.close)
        seed_sample_data(self.connection)

    def test_initialize_database_creates_independent_tables(self):
        tables = {
            row[0]
            for row in self.connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        self.assertIn("students", tables)
        self.assertIn("faculty", tables)

        student_columns = [
            row[1]
            for row in self.connection.execute("PRAGMA table_info(students)")
        ]
        faculty_columns = [
            row[1]
            for row in self.connection.execute("PRAGMA table_info(faculty)")
        ]
        self.assertEqual(student_columns, ["registration_no", "name", "email"])
        self.assertEqual(faculty_columns, ["id", "name", "address", "email"])
        self.assertEqual(
            list(self.connection.execute("PRAGMA foreign_key_list(students)")),
            [],
        )

    def test_seed_sample_data_is_idempotent(self):
        seed_sample_data(self.connection)

        student_count = self.connection.execute(
            "SELECT COUNT(*) FROM students"
        ).fetchone()[0]
        faculty_count = self.connection.execute(
            "SELECT COUNT(*) FROM faculty"
        ).fetchone()[0]

        self.assertEqual(student_count, 10)
        self.assertEqual(faculty_count, 3)
        invalid_email_count = self.connection.execute(
            "SELECT COUNT(*) FROM students WHERE email NOT LIKE '%@%.invalid'"
        ).fetchone()[0]
        self.assertEqual(invalid_email_count, 0)

    def test_search_student_returns_matching_record(self):
        self.assertEqual(
            search_student(self.connection, "STU-2026-001"),
            {
                "registration_no": "STU-2026-001",
                "name": "Maya Chen",
                "email": "maya.chen@student.example.invalid",
            },
        )

    def test_search_student_returns_none_for_unknown_registration(self):
        self.assertIsNone(search_student(self.connection, "STU-UNKNOWN"))

    def test_search_student_treats_registration_as_data(self):
        self.assertIsNone(
            search_student(self.connection, "' OR 1=1 --")
        )


if __name__ == "__main__":
    unittest.main()
