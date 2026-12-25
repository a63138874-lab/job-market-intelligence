# SQL analysis and views

Run `sql/003_analytics_views.sql` in the Supabase SQL Editor after importing
the schema and data. The views select the latest loaded Fliar 2026 source
snapshot; they do not combine separate snapshots.

## India IT scope

The source’s India sample uses different `category` and `role` taxonomies. For
this project, the default inclusive scope is:

- `category` is `Software & IT`, `Data & AI`, or `Information Security`; **or**
- `role` is `software-eng`, `data`, `devops-cloud`, `it-support`, or `security`.

This produced 8,936 of the sample’s 19,994 Indian rows. The category and role
rules overlap; the union is counted once per job. The scope is implemented in
`vw_india_it_jobs`, so overview, skill, salary, location, and experience
metrics use the same denominator. `sql/004_validate_views.sql` checks the
profiled sample count.

## Definitions

- **Salary:** values remain annualized USD. Salary summaries use the
  source-documented India bounds of USD 1,200–500,000. A value outside those
  bounds is retained in `salary_details`, but not included in salary
  percentiles. Being in range does not verify that the source annualization is
  correct. A missing amount is null; zero is distinct.
- **Salary disclosure percentage:** jobs with a non-null salary divided by
  all jobs in the IT scope.
- **Remote percentage:** remote jobs divided by all scoped jobs. Unspecified
  work mode is counted separately; remote share is therefore a lower bound.
- **Entry/intern:** a source seniority-label proxy only, not a validated
  “fresher” classification or employment probability.
- **Monthly postings:** posting counts describe this sampled source, whose
  collection coverage varies over time. Do not interpret month-to-month
  differences as hiring trends without further evidence.
- **Skills:** demand counts distinct jobs mentioning each normalized skill.
  The pair view counts jobs listing both skills.

## View catalogue

- `vw_market_overview`: overview KPIs and explicit unknown counts.
- `vw_company_job_market`, `vw_role_demand`: hiring by company and source role.
- `vw_job_explorer`: one row per scoped job with a skill array.
- `vw_skill_demand`, `vw_skill_demand_by_role`, `vw_skill_pairs`: skill demand,
  role comparisons, and co-occurrences.
- `vw_salary_by_role`, `vw_salary_by_city`, `vw_salary_by_seniority`,
  `vw_salary_by_experience`: disclosed, in-range annual USD comparisons and
  sample sizes.
- `vw_city_job_market`, `vw_city_skill_demand`: city hiring and skill mix.
- `vw_experience_demand`, `vw_work_mode_demand`, `vw_monthly_postings`:
  experience labels, work-mode coverage, and time coverage.

Run `sql/004_validate_views.sql` after creating the views and importing data.
The SQL could not be executed against a live database in this workspace:
Supabase connection setup and the actual import are deferred until Phase 6.
