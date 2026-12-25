BEGIN;

CREATE OR REPLACE VIEW public.vw_india_it_job_skills AS
SELECT
    j.job_id,
    js.skill_id,
    s.skill_normalized,
    s.skill_display_name,
    js.source_skill_label
FROM public.vw_india_it_jobs AS j
JOIN public.job_skills AS js
    ON js.job_id = j.job_id
JOIN public.skills AS s
    ON s.skill_id = js.skill_id;

CREATE OR REPLACE VIEW public.vw_india_it_companies AS
SELECT DISTINCT
    company_id,
    company_name,
    company_key
FROM public.vw_india_it_jobs;

CREATE OR REPLACE VIEW public.vw_india_it_locations AS
SELECT DISTINCT
    location_id,
    country_code,
    city,
    city_key,
    region,
    region_key
FROM public.vw_india_it_jobs;

CREATE OR REPLACE VIEW public.vw_india_it_roles AS
SELECT DISTINCT role_id, role AS role_label
FROM public.vw_india_it_jobs
WHERE role_id IS NOT NULL;

CREATE OR REPLACE VIEW public.vw_india_it_categories AS
SELECT DISTINCT category_id, category AS category_label
FROM public.vw_india_it_jobs
WHERE category_id IS NOT NULL;

CREATE OR REPLACE VIEW public.vw_india_it_seniority AS
SELECT DISTINCT seniority_level_id, seniority AS seniority_label
FROM public.vw_india_it_jobs
WHERE seniority_level_id IS NOT NULL;

CREATE OR REPLACE VIEW public.vw_india_it_skills AS
SELECT DISTINCT skill_id, skill_normalized, skill_display_name
FROM public.vw_india_it_job_skills;

GRANT SELECT ON
    public.vw_india_it_job_skills,
    public.vw_india_it_companies,
    public.vw_india_it_locations,
    public.vw_india_it_roles,
    public.vw_india_it_categories,
    public.vw_india_it_seniority,
    public.vw_india_it_skills
TO anon, authenticated;

COMMIT;
