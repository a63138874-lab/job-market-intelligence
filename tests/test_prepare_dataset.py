import unittest

import pandas as pd

from scripts.prepare_dataset import REQUIRED_COLUMNS, normalize_key, prepare_india_jobs


def make_source_row(**overrides):
    row = {column: "" for column in REQUIRED_COLUMNS}
    row.update(
        {
            "posting_id": "source-id",
            "posted_date": "2026-01-02",
            "title": " Data Engineer ",
            "company": " Example Co ",
            "country": "IN",
            "experience_years": 2,
            "salary_annual_usd": None,
            "skills": "Python| python | SQL",
        }
    )
    row.update(overrides)
    return row


class PrepareDatasetTests(unittest.TestCase):
    def test_normalize_key_only_collapses_case_and_whitespace(self):
        values = pd.Series(["  Data   Engineer ", "", None], dtype="string")

        result = normalize_key(values)

        self.assertEqual(result.iloc[0], "data engineer")
        self.assertTrue(pd.isna(result.iloc[1]))
        self.assertTrue(pd.isna(result.iloc[2]))

    def test_filters_country_and_preserves_missing_salary(self):
        raw = pd.DataFrame(
            [
                make_source_row(city=" Bengaluru "),
                make_source_row(
                    posting_id="us-id",
                    country="US",
                    city="Austin",
                    salary_annual_usd=80000,
                ),
            ]
        )

        jobs, skills = prepare_india_jobs(raw)

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs.iloc[0]["country"], "IN")
        self.assertEqual(jobs.iloc[0]["source_row_number"], 1)
        self.assertEqual(jobs.iloc[0]["city"], "Bengaluru")
        self.assertTrue(pd.isna(jobs.iloc[0]["salary_annual_usd"]))
        self.assertEqual(
            skills["skill_normalized"].tolist(),
            ["python", "sql"],
        )
        self.assertEqual(skills["source_row_number"].tolist(), [1, 1])

    def test_rejects_unexpected_country_codes(self):
        raw = pd.DataFrame([make_source_row(country="CA")])

        with self.assertRaisesRegex(ValueError, "Unexpected country codes"):
            prepare_india_jobs(raw)


if __name__ == "__main__":
    unittest.main()
