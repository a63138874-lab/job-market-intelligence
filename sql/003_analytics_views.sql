BEGIN;

CREATE OR REPLACE VIEW public.vw_fliar_current_source AS
SELECT
    data_source_id,
    source_name,
    source_sha256,
    source_record_count,
    imported_record_count,
    is_sample
FROM public.data_sources
WHERE source_name = 'Fliar Research Job Postings 2026'
ORDER BY created_at DESC, data_source_id DESC
LIMIT 1;

CREATE OR REPLACE VIEW public.vw_india_it_jobs AS
SELECT
    j.job_id,
    j.data_source_id,
    j.source_row_number,
    j.source_posting_id,
    j.posted_date,
    j.company_id,
    c.company_name,
    j.source_company_name,
    c.company_key,
    j.source_company_domain AS company_domain,
    j.source_profile_url AS company_profile_url,
    j.location_id,
    l.country_code,
    l.city_name AS city,
    l.city_key,
    l.region_name AS region,
    l.region_key,
    j.source_city,
    j.source_region,
    j.title,
    j.title_key,
    j.role_id,
    j.category_id,
    j.seniority_level_id,
    r.role_label AS role,
    cat.category_label AS category,
    sl.seniority_label AS seniority,
    j.work_mode,
    j.experience_years,
    j.education,
    j.source_skills AS source_skills,
    sd.annual_salary_usd,
    CASE
        WHEN sd.annual_salary_usd IS NULL THEN NULL
        ELSE sd.annual_salary_usd BETWEEN 1200 AND 500000
    END AS salary_in_source_bounds
FROM public.jobs AS j
JOIN public.vw_fliar_current_source AS current_source
    ON current_source.data_source_id = j.data_source_id
JOIN public.locations AS l
    ON l.location_id = j.location_id
JOIN public.companies AS c
    ON c.company_id = j.company_id
LEFT JOIN public.job_roles AS r
    ON r.role_id = j.role_id
LEFT JOIN public.job_categories AS cat
    ON cat.category_id = j.category_id
LEFT JOIN public.seniority_levels AS sl
    ON sl.seniority_level_id = j.seniority_level_id
LEFT JOIN public.salary_details AS sd
    ON sd.job_id = j.job_id
WHERE l.country_code = 'IN'
  AND (
      cat.category_label IN ('Software & IT', 'Data & AI', 'Information Security')
      OR r.role_label IN (
          'software-eng',
          'data',
          'devops-cloud',
          'it-support',
          'security'
      )
  );

CREATE OR REPLACE VIEW public.vw_market_overview AS
SELECT
    COUNT(*) AS total_it_postings,
    COUNT(DISTINCT company_id) AS unique_companies,
    COUNT(DISTINCT location_id)
        FILTER (WHERE city_key IS NOT NULL AND city_key <> '')
        AS cities_with_listed_city,
    COUNT(*) FILTER (WHERE annual_salary_usd IS NOT NULL)
        AS salary_disclosed_postings,
    COUNT(*) FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS salary_in_source_bounds_postings,
    COUNT(*) FILTER (
        WHERE annual_salary_usd IS NOT NULL
          AND salary_in_source_bounds IS NOT TRUE
    ) AS salary_outside_source_bounds_postings,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE annual_salary_usd IS NOT NULL)
        / NULLIF(COUNT(*), 0),
        2
    ) AS salary_disclosure_percentage,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY annual_salary_usd)
        FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS median_disclosed_annual_salary_usd,
    COUNT(*) FILTER (WHERE work_mode = 'remote') AS remote_postings,
    COUNT(*) FILTER (WHERE work_mode = 'hybrid') AS hybrid_postings,
    COUNT(*) FILTER (WHERE work_mode = 'onsite') AS onsite_postings,
    COUNT(*) FILTER (WHERE work_mode IS NULL) AS work_mode_unspecified_postings,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE work_mode = 'remote')
        / NULLIF(COUNT(*), 0),
        2
    ) AS remote_percentage_of_all_postings,
    COUNT(*) FILTER (WHERE seniority IN ('entry', 'intern'))
        AS entry_or_intern_postings,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE seniority IN ('entry', 'intern'))
        / NULLIF(COUNT(*), 0),
        2
    ) AS entry_or_intern_percentage_of_all_postings
FROM public.vw_india_it_jobs;

CREATE OR REPLACE VIEW public.vw_company_job_market AS
SELECT
    company_id,
    company_name,
    company_key,
    COUNT(*) AS it_postings,
    COUNT(DISTINCT location_id)
        FILTER (WHERE city_key IS NOT NULL AND city_key <> '')
        AS cities_with_listed_city,
    COUNT(*) FILTER (WHERE work_mode = 'remote') AS remote_postings,
    COUNT(*) FILTER (WHERE work_mode = 'hybrid') AS hybrid_postings,
    COUNT(*) FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS salary_eligible_postings,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY annual_salary_usd)
        FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS median_annual_salary_usd
FROM public.vw_india_it_jobs
GROUP BY company_id, company_name, company_key;

CREATE OR REPLACE VIEW public.vw_role_demand AS
SELECT
    role_id,
    role,
    COUNT(*) AS it_postings,
    COUNT(DISTINCT company_id) AS unique_companies,
    COUNT(*) FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS salary_eligible_postings,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY annual_salary_usd)
        FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS median_annual_salary_usd
FROM public.vw_india_it_jobs
WHERE role_id IS NOT NULL
GROUP BY role_id, role;

CREATE OR REPLACE VIEW public.vw_monthly_postings AS
SELECT
    DATE_TRUNC('month', posted_date)::DATE AS posting_month,
    COUNT(*) AS it_postings,
    COUNT(DISTINCT company_id) AS unique_companies,
    COUNT(*) FILTER (WHERE work_mode = 'remote') AS remote_postings,
    COUNT(*) FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS salary_in_source_bounds_postings,
    'Collection coverage varies by month; counts are not hiring estimates.'
        AS interpretation_note
FROM public.vw_india_it_jobs
GROUP BY DATE_TRUNC('month', posted_date)::DATE;

CREATE OR REPLACE VIEW public.vw_skill_demand AS
WITH total_jobs AS (
    SELECT COUNT(*) AS job_count
    FROM public.vw_india_it_jobs
),
skill_counts AS (
    SELECT
        s.skill_id,
        s.skill_display_name,
        COUNT(DISTINCT j.job_id) AS job_count,
        COUNT(DISTINCT j.company_id) AS company_count,
        COUNT(DISTINCT j.job_id)
            FILTER (WHERE j.salary_in_source_bounds IS TRUE)
            AS salary_eligible_job_count,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY j.annual_salary_usd)
            FILTER (WHERE j.salary_in_source_bounds IS TRUE)
            AS median_annual_salary_usd
    FROM public.vw_india_it_jobs AS j
    JOIN public.job_skills AS js
        ON js.job_id = j.job_id
    JOIN public.skills AS s
        ON s.skill_id = js.skill_id
    GROUP BY s.skill_id, s.skill_display_name
)
SELECT
    skill_id,
    skill_display_name,
    job_count,
    company_count,
    salary_eligible_job_count,
    median_annual_salary_usd,
    ROUND(100.0 * job_count / NULLIF(total_jobs.job_count, 0), 2)
        AS percentage_of_it_postings
FROM skill_counts
CROSS JOIN total_jobs;

CREATE OR REPLACE VIEW public.vw_skill_demand_by_role AS
WITH role_totals AS (
    SELECT role_id, role, COUNT(*) AS role_posting_count
    FROM public.vw_india_it_jobs
    WHERE role_id IS NOT NULL
    GROUP BY role_id, role
),
role_skill_counts AS (
    SELECT
        j.role_id,
        j.role,
        s.skill_id,
        s.skill_display_name,
        COUNT(DISTINCT j.job_id) AS job_count
    FROM public.vw_india_it_jobs AS j
    JOIN public.job_skills AS js
        ON js.job_id = j.job_id
    JOIN public.skills AS s
        ON s.skill_id = js.skill_id
    WHERE j.role_id IS NOT NULL
    GROUP BY j.role_id, j.role, s.skill_id, s.skill_display_name
)
SELECT
    counts.role_id,
    counts.role,
    counts.skill_id,
    counts.skill_display_name,
    counts.job_count,
    totals.role_posting_count,
    ROUND(
        100.0 * counts.job_count / NULLIF(totals.role_posting_count, 0),
        2
    ) AS percentage_of_role_postings
FROM role_skill_counts AS counts
JOIN role_totals AS totals
    ON totals.role_id = counts.role_id;

CREATE OR REPLACE VIEW public.vw_skill_pairs AS
SELECT
    first_skill.skill_id AS first_skill_id,
    first_skill.skill_display_name AS first_skill,
    second_skill.skill_id AS second_skill_id,
    second_skill.skill_display_name AS second_skill,
    COUNT(DISTINCT j.job_id) AS jobs_with_both_skills
FROM public.vw_india_it_jobs AS j
JOIN public.job_skills AS first_job_skill
    ON first_job_skill.job_id = j.job_id
JOIN public.job_skills AS second_job_skill
    ON second_job_skill.job_id = j.job_id
   AND first_job_skill.skill_id < second_job_skill.skill_id
JOIN public.skills AS first_skill
    ON first_skill.skill_id = first_job_skill.skill_id
JOIN public.skills AS second_skill
    ON second_skill.skill_id = second_job_skill.skill_id
GROUP BY
    first_skill.skill_id,
    first_skill.skill_display_name,
    second_skill.skill_id,
    second_skill.skill_display_name;

CREATE OR REPLACE VIEW public.vw_city_job_market AS
SELECT
    location_id,
    city,
    city_key,
    region,
    region_key,
    COUNT(*) AS it_postings,
    COUNT(DISTINCT company_id) AS unique_companies,
    COUNT(*) FILTER (WHERE work_mode = 'remote') AS remote_postings,
    COUNT(*) FILTER (WHERE work_mode = 'hybrid') AS hybrid_postings,
    COUNT(*) FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS salary_eligible_postings,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY annual_salary_usd)
        FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS median_annual_salary_usd
FROM public.vw_india_it_jobs
WHERE city_key IS NOT NULL
  AND city_key <> ''
GROUP BY location_id, city, city_key, region, region_key;

CREATE OR REPLACE VIEW public.vw_city_skill_demand AS
SELECT
    j.location_id,
    j.city,
    j.region,
    s.skill_id,
    s.skill_display_name,
    COUNT(DISTINCT j.job_id) AS job_count
FROM public.vw_india_it_jobs AS j
JOIN public.job_skills AS js
    ON js.job_id = j.job_id
JOIN public.skills AS s
    ON s.skill_id = js.skill_id
WHERE j.city_key IS NOT NULL
  AND j.city_key <> ''
GROUP BY
    j.location_id,
    j.city,
    j.region,
    s.skill_id,
    s.skill_display_name;

CREATE OR REPLACE VIEW public.vw_salary_by_role AS
SELECT
    role_id,
    role,
    COUNT(*) AS it_postings,
    COUNT(*) FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS salary_eligible_postings,
    PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY annual_salary_usd)
        FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS p25_annual_salary_usd,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY annual_salary_usd)
        FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS median_annual_salary_usd,
    PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY annual_salary_usd)
        FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS p75_annual_salary_usd
FROM public.vw_india_it_jobs
WHERE role_id IS NOT NULL
GROUP BY role_id, role;

CREATE OR REPLACE VIEW public.vw_salary_by_city AS
SELECT
    location_id,
    city,
    region,
    COUNT(*) AS it_postings,
    COUNT(*) FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS salary_eligible_postings,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY annual_salary_usd)
        FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS median_annual_salary_usd
FROM public.vw_india_it_jobs
WHERE city_key IS NOT NULL
  AND city_key <> ''
GROUP BY location_id, city, region;

CREATE OR REPLACE VIEW public.vw_salary_by_seniority AS
SELECT
    seniority,
    COUNT(*) AS it_postings,
    COUNT(*) FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS salary_eligible_postings,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY annual_salary_usd)
        FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS median_annual_salary_usd
FROM public.vw_india_it_jobs
GROUP BY seniority;

CREATE OR REPLACE VIEW public.vw_salary_by_experience AS
SELECT
    experience_years,
    COUNT(*) AS it_postings,
    COUNT(*) FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS salary_eligible_postings,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY annual_salary_usd)
        FILTER (WHERE salary_in_source_bounds IS TRUE)
        AS median_annual_salary_usd
FROM public.vw_india_it_jobs
WHERE experience_years IS NOT NULL
GROUP BY experience_years;

CREATE OR REPLACE VIEW public.vw_experience_demand AS
SELECT
    seniority,
    COUNT(*) AS it_postings,
    COUNT(*) FILTER (WHERE experience_years IS NOT NULL)
        AS postings_with_experience_years,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY experience_years)
        FILTER (WHERE experience_years IS NOT NULL)
        AS median_experience_years,
    COUNT(*) FILTER (WHERE seniority IN ('entry', 'intern'))
        AS entry_or_intern_postings
FROM public.vw_india_it_jobs
GROUP BY seniority;

CREATE OR REPLACE VIEW public.vw_work_mode_demand AS
SELECT
    COALESCE(work_mode, 'unknown') AS work_mode,
    COUNT(*) AS it_postings,
    ROUND(
        100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS percentage_of_it_postings
FROM public.vw_india_it_jobs
GROUP BY COALESCE(work_mode, 'unknown');

CREATE OR REPLACE VIEW public.vw_job_explorer AS
SELECT
    j.job_id,
    j.source_posting_id,
    j.posted_date,
    j.title,
    j.company_name,
    j.source_company_name,
    j.company_domain,
    j.company_profile_url,
    j.city,
    j.region,
    j.role,
    j.category,
    j.seniority,
    j.work_mode,
    j.experience_years,
    j.education,
    j.annual_salary_usd,
    j.salary_in_source_bounds,
    COALESCE(skill_list.skills, ARRAY[]::TEXT[]) AS skills
FROM public.vw_india_it_jobs AS j
LEFT JOIN LATERAL (
    SELECT ARRAY_AGG(s.skill_display_name ORDER BY s.skill_display_name) AS skills
    FROM public.job_skills AS js
    JOIN public.skills AS s
        ON s.skill_id = js.skill_id
    WHERE js.job_id = j.job_id
) AS skill_list ON TRUE;

GRANT SELECT ON
    public.vw_fliar_current_source,
    public.vw_india_it_jobs,
    public.vw_market_overview,
    public.vw_company_job_market,
    public.vw_role_demand,
    public.vw_monthly_postings,
    public.vw_skill_demand,
    public.vw_skill_demand_by_role,
    public.vw_skill_pairs,
    public.vw_city_job_market,
    public.vw_city_skill_demand,
    public.vw_salary_by_role,
    public.vw_salary_by_city,
    public.vw_salary_by_seniority,
    public.vw_salary_by_experience,
    public.vw_experience_demand,
    public.vw_work_mode_demand,
    public.vw_job_explorer
TO anon, authenticated;

COMMIT;
