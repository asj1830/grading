import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
CSV_PATH = PROJECT_DIR / "data" / "scr.csv"
DB_PATH = PROJECT_DIR / "stat2030.db"
SOURCE_COLUMNS = ["sid", "name", "dept", "mid", "fin", "absent", "hw"]
DB_COLUMNS = SOURCE_COLUMNS + ["att", "total", "rank", "grade"]


def attendance_score(absent: int) -> int:
    """Return the attendance points for an absence count."""
    if absent <= 1:
        return 10
    if absent <= 3:
        return 8
    if absent <= 5:
        return 6
    return 0


def calculate_results(source: pd.DataFrame) -> pd.DataFrame:
    """Calculate scores, competition ranks, and quota-constrained grades."""
    missing = set(SOURCE_COLUMNS) - set(source.columns)
    if missing:
        raise ValueError(f"CSV에 필수 컬럼이 없습니다: {', '.join(sorted(missing))}")

    result = source[SOURCE_COLUMNS].copy()
    for column in ("mid", "fin", "absent", "hw"):
        result[column] = pd.to_numeric(result[column], errors="raise")
    result["sid"] = result["sid"].astype(str).str.strip()
    result["att"] = result["absent"].map(attendance_score)
    result["total"] = result["mid"] + result["fin"] + result["att"] + result["hw"]
    # Competition ranking gives tied totals the same rank (1, 1, 3, ...).
    result["rank"] = result["total"].rank(method="min", ascending=False).astype(int)

    # Stable input order breaks grade-boundary ties. Allocate quota seats from
    # the full class, skipping forced-F students, so eligible students fill the
    # grade bands while A/B/C cumulative counts remain within class caps.
    ordered = result.sort_values("total", ascending=False, kind="mergesort")
    eligible = ordered.index[(ordered["att"] != 0) & (ordered["hw"] != 0)].tolist()
    size = len(result)
    a_limit = int(size * 0.30)
    ab_limit = int(size * 0.70)
    abc_limit = int(size * 0.95)
    result["grade"] = "F"
    result.loc[eligible[:a_limit], "grade"] = "A"
    result.loc[eligible[a_limit:ab_limit], "grade"] = "B"
    result.loc[eligible[ab_limit:abc_limit], "grade"] = "C"
    return result[DB_COLUMNS].sort_values("rank", kind="mergesort").reset_index(drop=True)


def load_calculated_csv(csv_path: Path = CSV_PATH) -> pd.DataFrame:
    """Read the real input CSV and derive all gradebook fields."""
    return calculate_results(pd.read_csv(csv_path))


def initialize_database(db_path: Path = DB_PATH, csv_path: Path = CSV_PATH) -> None:
    """Create the database once from CSV; keep an existing populated table."""
    with sqlite3.connect(db_path) as connection:
        row = connection.execute(
            "SELECT type FROM sqlite_master WHERE name='students'"
        ).fetchone()
        if row and row[0] == "table":
            return
        frame = load_calculated_csv(csv_path)
        frame.to_sql("students", connection, if_exists="fail", index=False)
        connection.execute("CREATE INDEX idx_students_sid_name ON students(sid, name)")


def fetch_students(db_path: Path = DB_PATH) -> pd.DataFrame:
    """Fetch all stored gradebook records."""
    initialize_database(db_path)
    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query("SELECT * FROM students ORDER BY rank, sid", connection)


def find_students(
    sid: str = "", name: str = "", db_path: Path = DB_PATH
) -> pd.DataFrame:
    """Find students by either identifier, combining both when provided."""
    sid = str(sid).strip()
    name = str(name).strip()
    if not sid and not name:
        return pd.DataFrame()

    initialize_database(db_path)
    conditions = []
    params = []
    if sid:
        conditions.append("sid = ?")
        params.append(sid)
    if name:
        conditions.append("TRIM(name) = ?")
        params.append(name)
    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(
            f"SELECT * FROM students WHERE {' AND '.join(conditions)} ORDER BY sid",
            connection,
            params=params,
        )


def grade_distribution(frame: pd.DataFrame) -> pd.DataFrame:
    """Return grade counts and percentages in a stable display order."""
    counts = frame["grade"].value_counts().reindex(["A", "B", "C", "F"], fill_value=0)
    total = len(frame)
    percentages = counts.div(total).mul(100).round(1) if total else counts.astype(float)
    return pd.DataFrame(
        {"grade": counts.index, "count": counts.values, "percentage": percentages.values}
    )


def exception_failures(frame: pd.DataFrame) -> pd.DataFrame:
    """Return students receiving F specifically due to attendance or homework."""
    return frame.loc[(frame["att"] == 0) | (frame["hw"] == 0), DB_COLUMNS].copy()
