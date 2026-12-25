import unittest

from scripts.build_dashboard_data import (
    build_dashboard_data,
    build_job_explorer_data,
)


class DashboardDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dashboard = build_dashboard_data()
        cls.explorer = build_job_explorer_data()

    def test_dashboard_scope_matches_documented_sample(self):
        scope = self.dashboard["scope"]

        self.assertEqual(scope["totalPostings"], 8936)
        self.assertEqual(scope["companyCount"], 2637)
        self.assertEqual(scope["salaryEligibleCount"], 185)

    def test_salary_and_work_mode_disclosure_are_not_fabricated(self):
        scope = self.dashboard["scope"]

        self.assertEqual(scope["disclosedSalaryCount"], 185)
        self.assertEqual(scope["unknownWorkModeCount"], 8847)
        self.assertEqual(scope["onsiteCount"], 0)
        self.assertEqual(scope["medianAnnualSalaryUsd"], 18000)

    def test_monthly_totals_and_skill_counts_are_consistent(self):
        self.assertEqual(
            sum(item["count"] for item in self.dashboard["monthlyPostings"]),
            self.dashboard["scope"]["totalPostings"],
        )
        self.assertEqual(self.dashboard["topSkills"][0]["label"], "python")
        self.assertEqual(self.dashboard["topSkills"][0]["count"], 1681)

    def test_salary_and_role_skill_summaries_use_disclosed_records(self):
        salaries = self.dashboard["salaryByRole"]
        role_skills = self.dashboard["roleSkillDemand"]

        self.assertTrue(salaries)
        self.assertTrue(
            all(
                1_200 <= item["medianAnnualSalaryUsd"] <= 500_000
                and item["count"] > 0
                for item in salaries
            )
        )
        self.assertTrue(role_skills)
        self.assertTrue(all(len(item["skills"]) <= 8 for item in role_skills))
        self.assertTrue(all(skill["count"] > 0 for item in role_skills for skill in item["skills"]))

    def test_explorer_contains_all_scoped_source_rows_and_preserves_missing_salary(self):
        scope = self.dashboard["scope"]

        self.assertEqual(len(self.explorer), scope["totalPostings"])
        self.assertEqual(
            sum(job["annualSalaryUsd"] is not None for job in self.explorer),
            scope["salaryEligibleCount"],
        )
        self.assertEqual(
            len({job["id"] for job in self.explorer}),
            len(self.explorer),
        )
        self.assertTrue(all(job["title"] for job in self.explorer))


if __name__ == "__main__":
    unittest.main()
