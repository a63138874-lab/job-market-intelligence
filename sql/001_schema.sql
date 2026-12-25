BEGIN;

CREATE TABLE IF NOT EXISTS public.data_sources (
    data_source_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    license_code TEXT NOT NULL,
    license_url TEXT NOT NULL,
    source_file_name TEXT NOT NULL,
    source_sha256 CHAR(64) NOT NULL UNIQUE
        CHECK (source_sha256 ~ '^[0-9a-f]{64}$'),
    coverage_start DATE NOT NULL,
    coverage_end DATE NOT NULL,
    is_sample BOOLEAN NOT NULL,
    source_record_count INTEGER NOT NULL CHECK (source_record_count >= 0),
    imported_record_count INTEGER NOT NULL CHECK (imported_record_count >= 0),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (coverage_end >= coverage_start),
    CHECK (imported_record_count <= source_record_count)
);

CREATE TABLE IF NOT EXISTS public.companies (
    company_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    country_code TEXT NOT NULL CHECK (country_code ~ '^[A-Z]{2}$'),
    company_name TEXT NOT NULL,
    company_key TEXT NOT NULL CHECK (company_key <> ''),
    company_domain TEXT,
    company_domain_key TEXT NOT NULL DEFAULT '',
    UNIQUE (country_code, company_key, company_domain_key)
);

CREATE TABLE IF NOT EXISTS public.locations (
    location_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    country_code TEXT NOT NULL CHECK (country_code ~ '^[A-Z]{2}$'),
    city_name TEXT,
    city_key TEXT NOT NULL DEFAULT '',
    region_name TEXT,
    region_key TEXT NOT NULL DEFAULT '',
    UNIQUE (country_code, region_key, city_key)
);

CREATE TABLE IF NOT EXISTS public.job_roles (
    role_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    role_label TEXT NOT NULL UNIQUE CHECK (role_label <> '')
);

CREATE TABLE IF NOT EXISTS public.job_categories (
    category_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category_label TEXT NOT NULL UNIQUE CHECK (category_label <> '')
);

CREATE TABLE IF NOT EXISTS public.seniority_levels (
    seniority_level_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    seniority_label TEXT NOT NULL UNIQUE CHECK (seniority_label <> '')
);

CREATE TABLE IF NOT EXISTS public.skills (
    skill_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    skill_normalized TEXT NOT NULL UNIQUE CHECK (skill_normalized <> ''),
    skill_display_name TEXT NOT NULL CHECK (skill_display_name <> '')
);

CREATE TABLE IF NOT EXISTS public.jobs (
    job_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    data_source_id BIGINT NOT NULL
        REFERENCES public.data_sources (data_source_id) ON DELETE CASCADE,
    source_row_number INTEGER NOT NULL CHECK (source_row_number > 0),
    source_posting_id TEXT NOT NULL,
    posted_date DATE NOT NULL,
    company_id BIGINT NOT NULL REFERENCES public.companies (company_id),
    source_company_name TEXT NOT NULL,
    location_id BIGINT NOT NULL REFERENCES public.locations (location_id),
    source_city TEXT,
    source_region TEXT,
    title TEXT NOT NULL,
    title_key TEXT NOT NULL,
    role_id BIGINT REFERENCES public.job_roles (role_id),
    category_id BIGINT REFERENCES public.job_categories (category_id),
    seniority_level_id BIGINT
        REFERENCES public.seniority_levels (seniority_level_id),
    work_mode TEXT CHECK (work_mode IN ('onsite', 'remote', 'hybrid')),
    experience_years SMALLINT
        CHECK (experience_years BETWEEN 1 AND 40),
    education TEXT,
    source_skills TEXT,
    source_company_domain TEXT,
    source_profile_url TEXT,
    UNIQUE (data_source_id, source_row_number)
);

CREATE TABLE IF NOT EXISTS public.salary_details (
    job_id BIGINT PRIMARY KEY
        REFERENCES public.jobs (job_id) ON DELETE CASCADE,
    annual_salary_usd NUMERIC(12, 2)
        CHECK (annual_salary_usd IS NULL OR annual_salary_usd >= 0),
    currency_code CHAR(3) NOT NULL DEFAULT 'USD'
        CHECK (currency_code = 'USD'),
    salary_basis TEXT NOT NULL DEFAULT 'annualized'
        CHECK (salary_basis = 'annualized')
);

CREATE TABLE IF NOT EXISTS public.job_skills (
    job_id BIGINT NOT NULL
        REFERENCES public.jobs (job_id) ON DELETE CASCADE,
    skill_id BIGINT NOT NULL REFERENCES public.skills (skill_id),
    source_skill_label TEXT NOT NULL CHECK (source_skill_label <> ''),
    PRIMARY KEY (job_id, skill_id)
);

CREATE TABLE IF NOT EXISTS public.user_profiles (
    user_id UUID PRIMARY KEY REFERENCES auth.users (id) ON DELETE CASCADE,
    display_name TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.saved_jobs (
    user_id UUID NOT NULL REFERENCES auth.users (id) ON DELETE CASCADE,
    job_id BIGINT NOT NULL REFERENCES public.jobs (job_id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, job_id)
);

CREATE TABLE IF NOT EXISTS public.user_skills (
    user_id UUID NOT NULL REFERENCES auth.users (id) ON DELETE CASCADE,
    skill_id BIGINT NOT NULL REFERENCES public.skills (skill_id),
    proficiency_level TEXT
        CHECK (proficiency_level IN ('beginner', 'intermediate', 'advanced')),
    years_experience NUMERIC(4, 1)
        CHECK (years_experience IS NULL OR years_experience >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, skill_id)
);

CREATE INDEX IF NOT EXISTS jobs_posted_date_idx
    ON public.jobs (posted_date);
CREATE INDEX IF NOT EXISTS jobs_company_id_idx
    ON public.jobs (company_id);
CREATE INDEX IF NOT EXISTS jobs_location_id_idx
    ON public.jobs (location_id);
CREATE INDEX IF NOT EXISTS jobs_role_id_idx
    ON public.jobs (role_id);
CREATE INDEX IF NOT EXISTS jobs_seniority_level_id_idx
    ON public.jobs (seniority_level_id);
CREATE INDEX IF NOT EXISTS jobs_source_posting_id_idx
    ON public.jobs (source_posting_id);
CREATE INDEX IF NOT EXISTS salary_details_disclosed_salary_idx
    ON public.salary_details (annual_salary_usd)
    WHERE annual_salary_usd IS NOT NULL;
CREATE INDEX IF NOT EXISTS job_skills_skill_id_idx
    ON public.job_skills (skill_id);

ALTER TABLE public.user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.saved_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_skills ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS user_profiles_owner_access ON public.user_profiles;
CREATE POLICY user_profiles_owner_access ON public.user_profiles
    FOR ALL TO authenticated
    USING ((SELECT auth.uid()) = user_id)
    WITH CHECK ((SELECT auth.uid()) = user_id);

DROP POLICY IF EXISTS saved_jobs_owner_access ON public.saved_jobs;
CREATE POLICY saved_jobs_owner_access ON public.saved_jobs
    FOR ALL TO authenticated
    USING ((SELECT auth.uid()) = user_id)
    WITH CHECK ((SELECT auth.uid()) = user_id);

DROP POLICY IF EXISTS user_skills_owner_access ON public.user_skills;
CREATE POLICY user_skills_owner_access ON public.user_skills
    FOR ALL TO authenticated
    USING ((SELECT auth.uid()) = user_id)
    WITH CHECK ((SELECT auth.uid()) = user_id);

GRANT SELECT ON
    public.data_sources,
    public.companies,
    public.locations,
    public.job_roles,
    public.job_categories,
    public.seniority_levels,
    public.skills,
    public.jobs,
    public.salary_details,
    public.job_skills
TO anon, authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE ON
    public.user_profiles,
    public.saved_jobs,
    public.user_skills
TO authenticated;

COMMIT;
