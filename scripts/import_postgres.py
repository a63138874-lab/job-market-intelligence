from __future__ import annotations

import json
import os
from pathlib import Path

import psycopg


PROJECT_ROOT = Path(__file__).resolve().parents[1]
QUALITY_REPORT = PROJECT_ROOT / "data" / "processed" / "quality_report.json"
JOBS_CSV = PROJECT_ROOT / "data" / "excel" / "india_jobs.csv"
SKILLS_CSV = PROJECT_ROOT / "data" / "excel" / "india_job_skills.csv"

JOB_COLUMNS = (
    "source_row_number",
    "posting_id",
    "posted_date",
    "title",
    "company",
    "role",
    "seniority",
    "category",
    "city",
    "region",
    "country",
    "remote",
    "experience_years",
    "education",
    "skills",
    "salary_annual_usd",
    "company_domain",
    "fliar_profile_url",
    "title_key",
    "company_key",
    "city_key",
    "region_key",
)
SKILL_COLUMNS = (
    "source_row_number",
    "posting_id",
    "skill_raw",
    "skill_normalized",
)

CREATE_STAGING_TABLES = """
CREATE TEMP TABLE stage_jobs (
    source_row_number TEXT,
    posting_id TEXT,
    posted_date TEXT,
    title TEXT,
    company TEXT,
    role TEXT,
    seniority TEXT,
    category TEXT,
    city TEXT,
    region TEXT,
    country TEXT,
    remote TEXT,
    experience_years TEXT,
    education TEXT,
    skills TEXT,
    salary_annual_usd TEXT,
    company_domain TEXT,
    fliar_profile_url TEXT,
    title_key TEXT,
    company_key TEXT,
    city_key TEXT,
    region_key TEXT
) ON COMMIT DROP;

CREATE TEMP TABLE stage_skills (
    source_row_number TEXT,
    posting_id TEXT,
    skill_raw TEXT,
    skill_normalized TEXT
) ON COMMIT DROP;
"""

UPSERT_SOURCE = """
INSERT INTO public.data_sources (
    source_name,
    source_url,
    license_code,
    license_url,
    source_file_name,
    source_sha256,
    coverage_start,
    coverage_end,
    is_sample,
    source_record_count,
    imported_record_count,
    notes
)
VALUES (
    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
)
ON CONFLICT (source_sha256) DO UPDATE
SET imported_record_count = EXCLUDED.imported_record_count
RETURNING data_source_id;
"""

INSERT_COMPANIES = """
WITH company_rows AS (
    SELECT
        country,
        company,
        company_key,
        company_domain,
        COALESCE(LOWER(BTRIM(company_domain)), '') AS company_domain_key
    FROM stage_jobs
    WHERE company IS NOT NULL
      AND company_key IS NOT NULL
),
unique_companies AS (
    SELECT DISTINCT ON (country, company_key, company_domain_key)
        country,
        company,
        company_key,
        company_domain,
        company_domain_key
    FROM company_rows
    ORDER BY country, company_key, company_domain_key, company
)
INSERT INTO public.companies (
    country_code, company_name, company_key, company_domain, company_domain_key
)
SELECT country, company, company_key, company_domain, company_domain_key
FROM unique_companies
ON CONFLICT (country_code, company_key, company_domain_key) DO NOTHING;
"""

INSERT_LOCATIONS = """
WITH location_rows AS (
    SELECT
        country,
        city,
        region,
        COALESCE(city_key, '') AS city_key,
        COALESCE(region_key, '') AS region_key
    FROM stage_jobs
    WHERE country IS NOT NULL
),
unique_locations AS (
    SELECT DISTINCT ON (country, region_key, city_key)
        country, city, region, city_key, region_key
    FROM location_rows
    ORDER BY country, region_key, city_key, city NULLS LAST, region NULLS LAST
)
INSERT INTO public.locations (
    country_code, city_name, city_key, region_name, region_key
)
SELECT country, city, city_key, region, region_key
FROM unique_locations
ON CONFLICT (country_code, region_key, city_key) DO NOTHING;
"""

INSERT_LABELS = """
INSERT INTO public.job_roles (role_label)
SELECT DISTINCT role
FROM stage_jobs
WHERE NULLIF(role, '') IS NOT NULL
ON CONFLICT (role_label) DO NOTHING;

INSERT INTO public.job_categories (category_label)
SELECT DISTINCT category
FROM stage_jobs
WHERE NULLIF(category, '') IS NOT NULL
ON CONFLICT (category_label) DO NOTHING;

INSERT INTO public.seniority_levels (seniority_label)
SELECT DISTINCT seniority
FROM stage_jobs
WHERE NULLIF(seniority, '') IS NOT NULL
ON CONFLICT (seniority_label) DO NOTHING;
"""

INSERT_SKILLS = """
INSERT INTO public.skills (skill_normalized, skill_display_name)
SELECT skill_normalized, MIN(skill_raw)
FROM stage_skills
WHERE NULLIF(skill_normalized, '') IS NOT NULL
GROUP BY skill_normalized
ON CONFLICT (skill_normalized) DO NOTHING;
"""

UPSERT_JOBS = """
INSERT INTO public.jobs (
    data_source_id,
    source_row_number,
    source_posting_id,
    posted_date,
    company_id,
    source_company_name,
    location_id,
    source_city,
    source_region,
    title,
    title_key,
    role_id,
    category_id,
    seniority_level_id,
    work_mode,
    experience_years,
    education,
    source_skills,
    source_company_domain,
    source_profile_url
)
SELECT
    %s,
    s.source_row_number::INTEGER,
    s.posting_id,
    s.posted_date::DATE,
    c.company_id,
    s.company,
    l.location_id,
    s.city,
    s.region,
    s.title,
    s.title_key,
    r.role_id,
    cat.category_id,
    seniority.seniority_level_id,
    NULLIF(s.remote, ''),
    NULLIF(s.experience_years, '')::SMALLINT,
    NULLIF(s.education, ''),
    NULLIF(s.skills, ''),
    NULLIF(s.company_domain, ''),
    NULLIF(s.fliar_profile_url, '')
FROM stage_jobs AS s
JOIN public.companies AS c
    ON c.country_code = s.country
   AND c.company_key = s.company_key
   AND c.company_domain_key =
       COALESCE(LOWER(BTRIM(s.company_domain)), '')
JOIN public.locations AS l
    ON l.country_code = s.country
   AND l.city_key = COALESCE(s.city_key, '')
   AND l.region_key = COALESCE(s.region_key, '')
LEFT JOIN public.job_roles AS r
    ON r.role_label = NULLIF(s.role, '')
LEFT JOIN public.job_categories AS cat
    ON cat.category_label = NULLIF(s.category, '')
LEFT JOIN public.seniority_levels AS seniority
    ON seniority.seniority_label = NULLIF(s.seniority, '')
ON CONFLICT (data_source_id, source_row_number) DO UPDATE
SET source_posting_id = EXCLUDED.source_posting_id,
    posted_date = EXCLUDED.posted_date,
    company_id = EXCLUDED.company_id,
    source_company_name = EXCLUDED.source_company_name,
    location_id = EXCLUDED.location_id,
    source_city = EXCLUDED.source_city,
    source_region = EXCLUDED.source_region,
    title = EXCLUDED.title,
    title_key = EXCLUDED.title_key,
    role_id = EXCLUDED.role_id,
    category_id = EXCLUDED.category_id,
    seniority_level_id = EXCLUDED.seniority_level_id,
    work_mode = EXCLUDED.work_mode,
    experience_years = EXCLUDED.experience_years,
    education = EXCLUDED.education,
    source_skills = EXCLUDED.source_skills,
    source_company_domain = EXCLUDED.source_company_domain,
    source_profile_url = EXCLUDED.source_profile_url;
"""

UPSERT_SALARIES = """
INSERT INTO public.salary_details (job_id, annual_salary_usd)
SELECT
    j.job_id,
    NULLIF(s.salary_annual_usd, '')::NUMERIC(12, 2)
FROM stage_jobs AS s
JOIN public.jobs AS j
    ON j.data_source_id = %s
   AND j.source_row_number = s.source_row_number::INTEGER
ON CONFLICT (job_id) DO UPDATE
SET annual_salary_usd = EXCLUDED.annual_salary_usd;
"""

UPSERT_JOB_SKILLS = """
INSERT INTO public.job_skills (job_id, skill_id, source_skill_label)
SELECT
    j.job_id,
    sk.skill_id,
    st.skill_raw
FROM stage_skills AS st
JOIN public.jobs AS j
    ON j.data_source_id = %s
   AND j.source_row_number = st.source_row_number::INTEGER
JOIN public.skills AS sk
    ON sk.skill_normalized = st.skill_normalized
ON CONFLICT (job_id, skill_id) DO UPDATE
SET source_skill_label = EXCLUDED.source_skill_label;
"""


def _copy_csv(
    cursor: psycopg.Cursor,
    table_name: str,
    columns: tuple[str, ...],
    path: Path,
) -> None:
    column_list = ", ".join(columns)
    copy_sql = (
        f"COPY {table_name} ({column_list}) "
        "FROM STDIN WITH (FORMAT CSV, HEADER TRUE, NULL '')"
    )
    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        with cursor.copy(copy_sql) as copy:
            while chunk := csv_file.read(1024 * 1024):
                copy.write(chunk)


def run_import() -> None:
    database_url = os.environ.get("SUPABASE_DB_URL")
    if not database_url:
        raise SystemExit(
            "SUPABASE_DB_URL is not set. Configure it locally; do not put "
            "database credentials in source files or chat."
        )

    for path in (QUALITY_REPORT, JOBS_CSV, SKILLS_CSV):
        if not path.is_file():
            raise FileNotFoundError(f"Required import file not found: {path}")

    report = json.loads(QUALITY_REPORT.read_text(encoding="utf-8"))
    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT to_regclass('public.data_sources')")
            if cursor.fetchone()[0] is None:
                raise RuntimeError(
                    "Database schema is missing. Run sql/001_schema.sql in "
                    "the Supabase SQL Editor first."
                )

            cursor.execute(CREATE_STAGING_TABLES)
            _copy_csv(cursor, "stage_jobs", JOB_COLUMNS, JOBS_CSV)
            _copy_csv(cursor, "stage_skills", SKILL_COLUMNS, SKILLS_CSV)

            cursor.execute(
                """
                SELECT
                    COUNT(*),
                    COUNT(DISTINCT source_row_number),
                    COUNT(*) FILTER (WHERE country IS DISTINCT FROM 'IN'),
                    COUNT(*) FILTER (WHERE source_row_number IS NULL)
                FROM stage_jobs
                """
            )
            staged_rows, distinct_row_numbers, non_india_rows, missing_row_numbers = (
                cursor.fetchone()
            )
            if staged_rows != report["india_rows"]:
                raise ValueError(
                    f"Jobs CSV has {staged_rows} rows; quality report expects "
                    f"{report['india_rows']}"
                )
            if distinct_row_numbers != staged_rows or missing_row_numbers:
                raise ValueError("Jobs CSV has missing or repeated source row numbers")
            if non_india_rows:
                raise ValueError(
                    f"Jobs CSV contains {non_india_rows} rows outside country IN"
                )

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM stage_skills AS s
                LEFT JOIN stage_jobs AS j
                    ON j.source_row_number = s.source_row_number
                WHERE j.source_row_number IS NULL
                   OR s.skill_normalized IS NULL
                   OR s.skill_normalized = ''
                """
            )
            invalid_skill_rows = cursor.fetchone()[0]
            if invalid_skill_rows:
                raise ValueError(
                    f"Skills CSV has {invalid_skill_rows} invalid or orphaned rows"
                )

            cursor.execute(
                UPSERT_SOURCE,
                (
                    "Fliar Research Job Postings 2026",
                    "https://huggingface.co/datasets/fliarbi/job-postings-2026",
                    "CC BY-NC 4.0",
                    "https://creativecommons.org/licenses/by-nc/4.0/",
                    report["source_file"],
                    report["source_sha256"],
                    "2026-01-01",
                    "2026-06-30",
                    True,
                    report["source_rows"],
                    report["india_rows"],
                    "Company-based sample; Indian rows selected by country code IN.",
                ),
            )
            data_source_id = cursor.fetchone()[0]

            cursor.execute(INSERT_COMPANIES)
            cursor.execute(INSERT_LOCATIONS)
            cursor.execute(INSERT_LABELS)
            cursor.execute(INSERT_SKILLS)
            cursor.execute(UPSERT_JOBS, (data_source_id,))
            cursor.execute(UPSERT_SALARIES, (data_source_id,))
            cursor.execute(UPSERT_JOB_SKILLS, (data_source_id,))

            cursor.execute(
                """
                SELECT
                    COUNT(*),
                    COUNT(*) FILTER (WHERE sd.annual_salary_usd IS NOT NULL),
                    COUNT(*) FILTER (WHERE sd.annual_salary_usd IS NULL)
                FROM public.jobs AS j
                LEFT JOIN public.salary_details AS sd ON sd.job_id = j.job_id
                WHERE j.data_source_id = %s
                """,
                (data_source_id,),
            )
            jobs_count, disclosed_count, missing_salary_count = cursor.fetchone()

            cursor.execute(
                "SELECT COUNT(*) FROM public.job_skills AS js "
                "JOIN public.jobs AS j ON j.job_id = js.job_id "
                "WHERE j.data_source_id = %s",
                (data_source_id,),
            )
            job_skill_count = cursor.fetchone()[0]

    print(f"Imported jobs: {jobs_count:,}")
    print(f"Jobs with disclosed salary: {disclosed_count:,}")
    print(f"Jobs with missing salary: {missing_salary_count:,}")
    print(f"Job-skill relationships: {job_skill_count:,}")


if __name__ == "__main__":
    run_import()
