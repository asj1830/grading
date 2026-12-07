from pathlib import Path
import sys
import tempfile
import unittest
import sqlite3

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data_manager import (
    DB_PATH,
    CSV_PATH,
    PROJECT_DIR,
    attendance_score,
    calculate_results,
    find_students,
    grade_distribution,
)


class GradebookTests(unittest.TestCase):
    def test_data_paths_resolve_from_project_root(self):
        self.assertEqual(PROJECT_DIR, Path("/home/zhcy0519/prj/grading"))
        self.assertEqual(CSV_PATH, Path("/home/zhcy0519/prj/grading/data/scr.csv"))
        self.assertEqual(DB_PATH, Path("/home/zhcy0519/prj/grading/stat2030.db"))
        self.assertTrue(CSV_PATH.is_file())

    def test_lookup_accepts_either_identifier_or_both(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "students.db"
            with sqlite3.connect(db_path) as connection:
                pd.DataFrame([
                    {"sid": "001", "name": "홍길동", "grade": "A"},
                    {"sid": "002", "name": "홍길동", "grade": "B"},
                    {"sid": "003", "name": "김철수", "grade": "C"},
                ]).to_sql("students", connection, index=False)

            self.assertEqual(find_students(sid="003", db_path=db_path)["sid"].tolist(), ["003"])
            self.assertEqual(find_students(name="김철수", db_path=db_path)["sid"].tolist(), ["003"])
            self.assertEqual(find_students(sid="003", name="김철수", db_path=db_path)["sid"].tolist(), ["003"])
            self.assertTrue(find_students(db_path=db_path).empty)

    def test_name_only_lookup_returns_all_homonyms(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "students.db"
            with sqlite3.connect(db_path) as connection:
                pd.DataFrame([
                    {"sid": "001", "name": "홍길동", "grade": "A"},
                    {"sid": "002", "name": "홍길동", "grade": "B"},
                ]).to_sql("students", connection, index=False)

            self.assertEqual(find_students(name="홍길동", db_path=db_path)["sid"].tolist(), ["001", "002"])

    def test_grade_distribution_includes_counts_and_percentages(self):
        summary = grade_distribution(pd.DataFrame({"grade": ["A", "A", "B", "F"]}))
        self.assertEqual(summary["grade"].tolist(), ["A", "B", "C", "F"])
        self.assertEqual(summary["count"].tolist(), [2, 1, 0, 1])
        self.assertEqual(summary["percentage"].tolist(), [50.0, 25.0, 0.0, 25.0])

    def test_attendance_score_boundaries(self):
        self.assertEqual([attendance_score(value) for value in (0, 1, 2, 3, 4, 5, 6)], [10, 10, 8, 8, 6, 6, 0])

    def test_grade_quotas_and_exception_fail_override(self):
        rows = []
        for index in range(1, 41):
            rows.append({"sid": f"{index:08}", "name": f"학생{index}", "dept": "통계학과", "mid": 30, "fin": 30, "absent": 0, "hw": 10 - index // 3})
        rows[0]["absent"] = 6
        rows[1]["hw"] = 0
        result = calculate_results(pd.DataFrame(rows))
        self.assertLessEqual((result["grade"] == "A").sum(), 12)
        self.assertLessEqual(result["grade"].isin(["A", "B"]).sum(), 28)
        self.assertLessEqual(result["grade"].isin(["A", "B", "C"]).sum(), 38)
        self.assertEqual(result.loc[result["sid"] == "00000001", "grade"].iloc[0], "F")
        self.assertEqual(result.loc[result["sid"] == "00000002", "grade"].iloc[0], "F")
        self.assertEqual(result["rank"].tolist(), sorted(result["rank"].tolist()))

    def test_tie_grades_are_stable_and_quotas_do_not_exceed_limits(self):
        rows = [
            {"sid": f"{index:08}", "name": f"학생{index}", "dept": "통계학과", "mid": 30, "fin": 30, "absent": 0, "hw": 10}
            for index in range(1, 41)
        ]
        result = calculate_results(pd.DataFrame(rows))
        self.assertEqual(result["grade"].tolist()[:12], ["A"] * 12)
        self.assertEqual(result["grade"].tolist()[12:28], ["B"] * 16)
        self.assertLessEqual((result["grade"] == "A").sum(), 12)
        self.assertLessEqual(result["grade"].isin(["A", "B"]).sum(), 28)
        self.assertLessEqual(result["grade"].isin(["A", "B", "C"]).sum(), 38)

    def test_exception_f_students_are_skipped_when_assigning_rank_cutoffs(self):
        rows = [
            {"sid": f"{index:08}", "name": f"학생{index}", "dept": "통계학과", "mid": 40 - index, "fin": 40 - index, "absent": 0, "hw": 10}
            for index in range(1, 41)
        ]
        rows[0]["absent"] = 6
        result = calculate_results(pd.DataFrame(rows))
        self.assertEqual(result.loc[result["sid"] == "00000001", "grade"].iloc[0], "F")
        self.assertEqual(result.loc[result["sid"] == "00000002", "grade"].iloc[0], "A")
        self.assertEqual((result["grade"] == "A").sum(), 12)


if __name__ == "__main__":
    unittest.main()
