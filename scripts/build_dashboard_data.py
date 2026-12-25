from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
JOBS_FILE = PROCESSED_DIR / "india_jobs.parquet"
SKILLS_FILE = PROCESSED_DIR / "india_job_skills.parquet"
REPORT_FILE = PROCESSED_DIR / "quality_report.json"
OUTPUT_FILE = (
    PROJECT_ROOT
    / "web-app"
    / "src"
    / "lib"
    / "dashboard-data.json"
)
EXPLORER_FILE = (
    PROJECT_ROOT
    / "web-app"
    / "src"
    / "lib"
    / "job-explorer-data.json"
)

CATEGORY_SCOPE = {"Software & IT", "Data & AI", "Information Security"}
ROLE_SCOPE = {"software-eng", "data", "devops-cloud", "it-support", "security"}
MIN_INDIA_SALARY_USD = 1_200
MAX_INDIA_SALARY_USD = 500_000


def _count_rows(frame: pd.DataFrame, column: str, limit: int) -> list[dict[str, object]]:
    counts = frame[column].value_counts().head(limit)
    return [
        {"label": str(label), "count": int(count)}
        for label, count in counts.items()
    ]


def _top_cities(jobs: pd.DataFrame, limit: int = 8) -> list[dict[str, object]]:
    listed = jobs.loc[jobs["city_key"].notna()].copy()
    if listed.empty:
        return []

    grouped = (
        listed.groupby("city_key", dropna=False)
        .agg(
            count=("source_row_number", "size"),
            label=("city", lambda values: values.value_counts().index[0]),
        )
        .sort_values(["count", "label"], ascending=[False, True])
        .head(limit)
    )
    return [
        {"label": str(row.label), "count": int(row.count)}
        for row in grouped.itertuples()
    ]


def _recent_postings(jobs: pd.DataFrame, skills: pd.DataFrame) -> list[dict[str, object]]:
    recent = jobs.sort_values(
        ["posted_date", "source_row_number"], ascending=[False, False]
    ).head(8)
    skill_lookup = (
        skills.groupby("source_row_number")["skill_raw"]
        .apply(lambda values: list(values.head(3)))
        .to_dict()
    )

    postings: list[dict[str, object]] = []
    for row in recent.itertuples(index=False):
        postings.append(
            {
                "postedDate": row.posted_date.date().isoformat(),
                "title": row.title,
                "company": row.company or "Company not listed",
                "city": row.city if pd.notna(row.city) else "Location not listed",
                "role": row.role if pd.notna(row.role) else None,
                "seniority": row.seniority if pd.notna(row.seniority) else None,
                "workMode": row.remote if pd.notna(row.remote) else None,
                "experienceYears": (
                    int(row.experience_years)
                    if pd.notna(row.experience_years)
                    else None
                ),
                "annualSalaryUsd": (
                    int(row.salary_annual_usd)
                    if pd.notna(row.salary_annual_usd)
                    else None
                ),
                "skills": skill_lookup.get(int(row.source_row_number), []),
            }
        )
    return postings


def _role_label(role: str) -> str:
    return {
        "software-eng": "Software engineering",
        "data": "Data",
        "devops-cloud": "DevOps & cloud",
        "it-support": "IT support",
        "security": "Security",
    }.get(role, role.replace("-", " ").title())


def _salary_summary(
    jobs: pd.DataFrame, group_column: str, label_column: str, limit: int
) -> list[dict[str, object]]:
    eligible = jobs.loc[
        jobs["salary_annual_usd"].between(
            MIN_INDIA_SALARY_USD, MAX_INDIA_SALARY_USD
        )
        & jobs[group_column].notna()
    ]
    if eligible.empty:
        return []

    summary = (
        eligible.groupby(group_column)
        .agg(
            count=("source_row_number", "nunique"),
            median=("salary_annual_usd", "median"),
        )
        .sort_values(["count", "median"], ascending=[False, False])
        .head(limit)
    )
    labels = (
        {key: key for key in summary.index}
        if group_column == label_column
        else eligible.drop_duplicates(group_column)
        .set_index(group_column)[label_column]
        .to_dict()
    )
    result = []
    for key, row in summary.iterrows():
        label = _role_label(str(key)) if group_column == "role" else labels[key]
        result.append(
            {
                "label": str(label),
                "count": int(row["count"]),
                "medianAnnualSalaryUsd": int(round(row["median"])),
            }
        )
    return result


def _role_skill_demand(
    jobs: pd.DataFrame, skills: pd.DataFrame, limit: int = 8
) -> list[dict[str, object]]:
    joined = skills.merge(
        jobs[["source_row_number", "role"]].drop_duplicates(),
        on="source_row_number",
        how="inner",
    )
    result = []
    for role, role_skills in joined.groupby("role", dropna=True):
        counts = (
            role_skills.groupby("skill_normalized")["source_row_number"]
            .nunique()
            .sort_values(ascending=False)
            .head(limit)
        )
        result.append(
            {
                "role": str(role),
                "label": _role_label(str(role)),
                "skills": [
                    {"label": str(skill), "count": int(count)}
                    for skill, count in counts.items()
                ],
            }
        )
    return sorted(result, key=lambda row: row["label"])


def build_job_explorer_data() -> list[dict[str, object]]:
    for path in (JOBS_FILE, SKILLS_FILE):
        if not path.is_file():
            raise FileNotFoundError(
                f"Required processed data is missing: {path}. "
                "Run scripts/prepare_dataset.py first."
            )

    jobs = pd.read_parquet(JOBS_FILE)
    skills = pd.read_parquet(SKILLS_FILE)
    in_scope = (
        jobs["category"].isin(CATEGORY_SCOPE)
        | jobs["role"].isin(ROLE_SCOPE)
    )
    it_jobs = jobs.loc[in_scope].copy()
    it_row_numbers = set(it_jobs["source_row_number"].astype(int))
    it_skills = skills.loc[
        skills["source_row_number"].isin(it_row_numbers)
    ]
    skill_lookup = (
        it_skills.groupby("source_row_number")["skill_normalized"]
        .apply(lambda values: sorted(set(values)))
        .to_dict()
    )

    postings = []
    for row in it_jobs.itertuples(index=False):
        salary = row.salary_annual_usd
        if pd.isna(salary) or not (
            MIN_INDIA_SALARY_USD <= salary <= MAX_INDIA_SALARY_USD
        ):
            salary = None
        postings.append(
            {
                "id": int(row.source_row_number),
                "postedDate": row.posted_date.date().isoformat(),
                "title": str(row.title),
                "company": (
                    str(row.company) if pd.notna(row.company) else None
                ),
                "role": str(row.role) if pd.notna(row.role) else None,
                "category": str(row.category) if pd.notna(row.category) else None,
                "city": str(row.city) if pd.notna(row.city) else None,
                "region": str(row.region) if pd.notna(row.region) else None,
                "seniority": (
                    str(row.seniority) if pd.notna(row.seniority) else None
                ),
                "workMode": str(row.remote) if pd.notna(row.remote) else None,
                "experienceYears": (
                    int(row.experience_years)
                    if pd.notna(row.experience_years)
                    else None
                ),
                "annualSalaryUsd": int(salary) if salary is not None else None,
                "skills": skill_lookup.get(int(row.source_row_number), []),
            }
        )
    return postings


def build_dashboard_data() -> dict[str, object]:
    for path in (JOBS_FILE, SKILLS_FILE, REPORT_FILE):
        if not path.is_file():
            raise FileNotFoundError(
                f"Required processed data is missing: {path}. "
                "Run scripts/prepare_dataset.py first."
            )

    jobs = pd.read_parquet(JOBS_FILE)
    skills = pd.read_parquet(SKILLS_FILE)
    report = json.loads(REPORT_FILE.read_text(encoding="utf-8"))

    in_scope = (
        jobs["category"].isin(CATEGORY_SCOPE)
        | jobs["role"].isin(ROLE_SCOPE)
    )
    it_jobs = jobs.loc[in_scope].copy()
    if it_jobs.empty:
        raise ValueError("The configured India IT scope returned no postings")

    it_row_numbers = set(it_jobs["source_row_number"].astype(int))
    it_skills = skills.loc[
        skills["source_row_number"].isin(it_row_numbers)
    ].copy()

    bounded_salary = it_jobs["salary_annual_usd"].between(
        MIN_INDIA_SALARY_USD, MAX_INDIA_SALARY_USD
    )
    salary_values = it_jobs.loc[bounded_salary, "salary_annual_usd"].dropna()
    company_keys = it_jobs[["company_key", "company_domain"]].copy()
    company_keys["company_domain_key"] = (
        company_keys["company_domain"].fillna("").str.strip().str.lower()
    )

    listed_locations = it_jobs.loc[it_jobs["city_key"].notna()][
        ["city_key", "region_key"]
    ].drop_duplicates()
    monthly_counts = (
        it_jobs.assign(month=it_jobs["posted_date"].dt.to_period("M").astype(str))
        .groupby("month")
        .size()
        .sort_index()
    )
    skill_counts = (
        it_skills.groupby("skill_normalized")["source_row_number"]
        .nunique()
        .sort_values(ascending=False)
        .head(12)
    )
    skill_display = (
        it_skills.drop_duplicates("skill_normalized")
        .set_index("skill_normalized")["skill_raw"]
        .to_dict()
    )
    top_skills = [
        {
            "label": str(skill_display[skill]),
            "count": int(count),
        }
        for skill, count in skill_counts.items()
    ]

    work_mode = it_jobs["remote"].value_counts(dropna=False)
    remote_count = int(work_mode.get("remote", 0))
    hybrid_count = int(work_mode.get("hybrid", 0))
    onsite_count = int(work_mode.get("onsite", 0))
    unknown_work_mode_count = int(it_jobs["remote"].isna().sum())
    entry_or_intern_count = int(it_jobs["seniority"].isin(["entry", "intern"]).sum())
    disclosed_salary_count = int(it_jobs["salary_annual_usd"].notna().sum())

    date_range = report["india_date_range"]
    return {
        "source": {
            "name": "Fliar Research Job Postings 2026",
            "url": "https://huggingface.co/datasets/fliarbi/job-postings-2026",
            "license": "CC BY-NC 4.0",
            "sourceRows": int(report["source_rows"]),
            "indiaRows": int(report["india_rows"]),
            "sample": True,
            "sourceHash": report["source_sha256"],
            "lastPostedDate": it_jobs["posted_date"].max().date().isoformat(),
            "coverageStart": date_range["min"],
            "coverageEnd": date_range["max"],
        },
        "scope": {
            "totalPostings": int(len(it_jobs)),
            "companyCount": int(
                company_keys.drop_duplicates(
                    ["company_key", "company_domain_key"]
                ).shape[0]
            ),
            "cityLocationCount": int(len(listed_locations)),
            "disclosedSalaryCount": disclosed_salary_count,
            "salaryEligibleCount": int(bounded_salary.sum()),
            "salaryOutOfBoundsCount": int(
                (
                    it_jobs["salary_annual_usd"].notna()
                    & ~bounded_salary.fillna(False)
                ).sum()
            ),
            "medianAnnualSalaryUsd": (
                float(salary_values.median()) if not salary_values.empty else None
            ),
            "remoteCount": remote_count,
            "hybridCount": hybrid_count,
            "onsiteCount": onsite_count,
            "unknownWorkModeCount": unknown_work_mode_count,
            "entryOrInternCount": entry_or_intern_count,
            "experienceMissingCount": int(it_jobs["experience_years"].isna().sum()),
            "salaryDisclosurePercent": round(
                100 * disclosed_salary_count / len(it_jobs), 2
            ),
            "remotePercentOfAllPostings": round(
                100 * remote_count / len(it_jobs), 2
            ),
            "entryOrInternPercentOfAllPostings": round(
                100 * entry_or_intern_count / len(it_jobs), 2
            ),
        },
        "monthlyPostings": [
            {"month": str(month), "count": int(count)}
            for month, count in monthly_counts.items()
        ],
        "topSkills": top_skills,
        "topCities": _top_cities(it_jobs),
        "topRoles": _count_rows(
            it_jobs.assign(role=it_jobs["role"].fillna("Unclassified")),
            "role",
            7,
        ),
        "salaryByRole": _salary_summary(
            it_jobs, "role", "role", 7
        ),
        "salaryByCity": _salary_summary(
            it_jobs.loc[it_jobs["city_key"].notna()].assign(
                city_group=it_jobs.loc[it_jobs["city_key"].notna(), "city_key"]
            ),
            "city_group",
            "city",
            7,
        ),
        "roleSkillDemand": _role_skill_demand(it_jobs, it_skills),
        "recentPostings": _recent_postings(it_jobs, it_skills),
        "notes": {
            "itScope": (
                "Category is Software & IT, Data & AI, or Information Security; "
                "or role is software-eng, data, devops-cloud, it-support, or security."
            ),
            "salary": (
                "Salary is annualized USD. Median includes values within source "
                "India bounds of USD 1,200–500,000; source annualization may "
                "still be inaccurate."
            ),
            "workMode": (
                "Remote percentage uses all scoped postings. Unspecified work "
                "mode is counted separately, so the remote share is a lower bound."
            ),
            "entryOrIntern": (
                "Entry/intern are source labels only, not a validated fresher "
                "classification."
            ),
            "monthly": (
                "This company-based sample has uneven collection coverage over "
                "time; monthly counts are not hiring estimates."
            ),
        },
    }


def main() -> None:
    dashboard_data = build_dashboard_data()
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(
        json.dumps(dashboard_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    explorer_data = build_job_explorer_data()
    EXPLORER_FILE.write_text(
        json.dumps(explorer_data, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    scope = dashboard_data["scope"]
    print(f"Dashboard postings: {scope['totalPostings']:,}")
    print(f"Companies: {scope['companyCount']:,}")
    print(f"City locations: {scope['cityLocationCount']:,}")
    print(f"Dashboard data: {OUTPUT_FILE}")
    print(f"Explorer postings: {len(explorer_data):,}")
    print(f"Explorer data: {EXPLORER_FILE}")


if __name__ == "__main__":
    main()
