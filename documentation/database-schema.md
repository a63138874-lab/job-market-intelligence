# PostgreSQL schema and import

This schema targets Supabase PostgreSQL. It uses a surrogate `job_id`; the
source `posting_id` is indexed but not unique because the source repeats it
across different posting dates. `source_row_number` is unique only within a
source snapshot and is used to make re-imports idempotent.

## Tables

- `data_sources`: dataset attribution, CC BY-NC 4.0 license, coverage dates,
  source-file hash, sample status, and row counts.
- `companies` and `locations`: reusable company and location dimensions.
  Their matching keys normalize case and whitespace only; they do not merge
  city aliases or employer identities beyond those keys.
- `job_roles`, `job_categories`, and `seniority_levels`: distinct source
  labels. Seniority is retained as a source label and is not treated as a
  verified experience band.
- `jobs`: one row per imported source row, with foreign keys to dimensions and
  source display values retained for titles, company names, and locations.
- `salary_details`: one row per job. A null `annual_salary_usd` means no salary
  was disclosed; zero remains a distinct numeric value.
- `skills` and `job_skills`: normalized skill labels and their many-to-many
  relationship to jobs.
- `user_profiles`, `saved_jobs`, and `user_skills`: user-owned records protected
  by Supabase Row Level Security policies keyed to `auth.uid()`.

The public job-market tables are read-only to `anon` and `authenticated`
Supabase roles. Database-owner access is needed for imports.

## Apply the schema

In the Supabase Dashboard, open **SQL Editor**, paste and run
`sql/001_schema.sql`. It creates tables and indexes without deleting existing
data. The user-table policies are Supabase-specific because they reference
`auth.users` and `auth.uid()`.

## Import the processed India data

The import script requires Python packages already used by this project and a
Supabase PostgreSQL connection URI available as the local environment variable
`SUPABASE_DB_URL`. Get the URI from the Supabase project’s database connection
settings. Do not commit it, put it in a source file, or send it in chat.

From the project directory, set the variable in the terminal session and run:

```cmd
python scripts\import_postgres.py
```

The importer reads the Excel-compatible CSVs, stages them with PostgreSQL
`COPY`, and inserts dimensions and facts in one transaction. Re-running it for
the same source hash updates the matching snapshot rows rather than duplicating
them. It does not delete rows from other source snapshots.

## Validate

Run `sql/002_validate_import.sql` in the Supabase SQL Editor. The first query
compares source and imported row counts and checks salary disclosure; the next
shows repeated source IDs; the last reports skills by distinct job count.

No Supabase project or database connection URI was configured in this
workspace, so the SQL import must be run after a Supabase database is available.
