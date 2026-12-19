import sqlite3
from pathlib import Path


STUDENT_RECORDS = (
    ("STU-2026-001", "Maya Chen", "maya.chen@student.example.invalid"),
    ("STU-2026-002", "Leo Martin", "leo.martin@student.example.invalid"),
    ("STU-2026-003", "Amina Yusuf", "amina.yusuf@student.example.invalid"),
    ("STU-2026-004", "Noah Patel", "noah.patel@student.example.invalid"),
    ("STU-2026-005", "Zoe Williams", "zoe.williams@student.example.invalid"),
    ("STU-2026-006", "Omar Haddad", "omar.haddad@student.example.invalid"),
    ("STU-2026-007", "Sofia Reyes", "sofia.reyes@student.example.invalid"),
    ("STU-2026-008", "Ethan Brooks", "ethan.brooks@student.example.invalid"),
    ("STU-2026-009", "Lina Park", "lina.park@student.example.invalid"),
    ("STU-2026-010", "Daniel Okafor", "daniel.okafor@student.example.invalid"),
)

FACULTY_RECORDS = (
    ("Dr. Alex Morgan", "100 Demo Way, Sample City", "alex.morgan@faculty.example.invalid"),
    ("Prof. Jordan Lee", "200 Example Road, Sample City", "jordan.lee@faculty.example.invalid"),
    ("Dr. Samira Nasser", "300 Test Avenue, Sample City", "samira.nasser@faculty.example.invalid"),
)


def initialize_database(db_path: str | Path) -> sqlite3.Connection:
    """Create the independent student and faculty tables."""
    database_path = str(db_path)
    if database_path != ":memory:":
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            registration_no TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS faculty (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            address TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        )
        """
    )
    connection.commit()
    return connection


def seed_sample_data(conn: sqlite3.Connection) -> None:
    """Insert fictional demo records once, preserving existing records."""
    conn.executemany(
        """
        INSERT OR IGNORE INTO students (registration_no, name, email)
        VALUES (?, ?, ?)
        """,
        STUDENT_RECORDS,
    )
    conn.executemany(
        """
        INSERT OR IGNORE INTO faculty (name, address, email)
        VALUES (?, ?, ?)
        """,
        FACULTY_RECORDS,
    )
    conn.commit()


def search_student(
    conn: sqlite3.Connection,
    registration_no: str,
) -> dict[str, str] | None:
    """Return one student by registration number, or None when absent."""
    row = conn.execute(
        """
        SELECT registration_no, name, email
        FROM students
        WHERE registration_no = ?
        """,
        (registration_no,),
    ).fetchone()
    return dict(row) if row is not None else None
