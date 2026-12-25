# Power BI model and dashboard pages

The report uses the same inclusive India IT scope as the SQL views. It is
designed for Power BI **Import** mode because the current scoped sample is
small; the PostgreSQL connection and import are deferred until Supabase is
configured in Phase 6. Power BI Desktop was not found on this machine, so no
`.pbix` file has been created.

## Load these queries

After running the database schema, importing the processed rows, and applying
the analytics and Power BI SQL views, connect Power BI Desktop to the Supabase
PostgreSQL database and load:

| Power BI model table | Supabase view |
|---|---|
| `FactJobs` | `public.vw_india_it_jobs` |
| `BridgeJobSkills` | `public.vw_india_it_job_skills` |
| `FactSkillPairs` | `public.vw_skill_pairs` |
| `DimCompany` | `public.vw_india_it_companies` |
| `DimLocation` | `public.vw_india_it_locations` |
| `DimRole` | `public.vw_india_it_roles` |
| `DimCategory` | `public.vw_india_it_categories` |
| `DimSeniority` | `public.vw_india_it_seniority` |
| `DimSkill` | `public.vw_india_it_skills` |

Create `DimDate` from `powerbi/measures.dax` through **Modeling → New table**.
Add the other expressions from that file one at a time through **Model → New
measure**. Mark `DimDate[Date]` as the date column, and sort `DimDate[Month]`
by `DimDate[Month Number]` and `DimDate[Year Month]` by
`DimDate[Year Month Sort]`.

Create these active, **single-direction** relationships:

- Each of `DimCompany[company_id]`, `DimLocation[location_id]`,
  `DimRole[role_id]`, `DimCategory[category_id]`, and
  `DimSeniority[seniority_level_id]` is one-to-many to the matching key in
  `FactJobs`.
- `DimDate[Date]` is one-to-many to `FactJobs[posted_date]`.
- `FactJobs[job_id]` is one-to-many to `BridgeJobSkills[job_id]`.
- `DimSkill[skill_id]` is one-to-many to `BridgeJobSkills[skill_id]`.

Keep cross-filtering single-direction to avoid ambiguous paths. Use the
provided skill-aware measures for visuals where a skill selection must filter
job-level rows. `FactSkillPairs` is already aggregated; use its
`jobs_with_both_skills` field for the skill-pair table and do not relate it to
the job-grain tables.

To connect, use Power BI Desktop’s PostgreSQL connector and the database host,
database name, port, and credentials from Supabase’s connection settings.
Require SSL. Do not store a database password in this repository or share it
in chat.

## Report pages

1. **Executive Overview** — cards for IT postings, companies, listed cities,
   median disclosed salary (USD), salary disclosure, remote share, and
   entry/intern proxy; add a monthly line chart with the collection caveat and
   bars for top cities and skills.
2. **Skills Demand Analysis** — top skills bar chart, role-by-skill matrix,
   and skill-pair table. Count jobs, not raw skill tokens.
3. **Salary Analysis** — role and city median comparisons, p25/p50/p75
   summaries, and salary by seniority/experience. Show eligible sample counts
   alongside each comparison.
4. **Location Analysis** — city posting bars and city-by-skill matrix. Avoid
   maps until coordinates/geocoding are independently validated; city strings
   alone are not reliable map coordinates.
5. **Experience and Fresher Analysis** — required-years distribution,
   experience by source seniority label, entry/intern share clearly labeled as
   a proxy, and the number of postings with missing experience.

Use role, category, location, date, work-mode, seniority, and skill slicers.
For a job-detail visual, apply `Job Has Selected Skill = 1` as a visual-level
filter when a skill slicer should filter job rows.
The job detail drill-through can show only fields actually published in the
dataset; it contains no job descriptions or application links.

## Measure and interpretation notes

Add measures from `powerbi/measures.dax` one at a time through **Model → New
measure**. Format salary measures as USD and percentage measures as percent.

- Salary percentiles use annualized USD values within the source-documented
  India bounds of USD 1,200–500,000. In-range values may still have source
  annualization errors.
- Remote share uses all scoped postings as its denominator; because work mode
  is often unspecified, it is a lower bound. Keep the unknown count visible.
- “Entry or intern” reflects source labels only. It is not a validated fresher
  classification or employment probability.
- The source is a company-based sample with uneven collection over time.
  Monthly posting counts should not be presented as hiring estimates.

## Apply the Power BI SQL views

Run `sql/005_powerbi_model_views.sql` in the Supabase SQL Editor after
`sql/003_analytics_views.sql`. Validate the analytics using
`sql/004_validate_views.sql`. Live SQL execution and visual verification remain
pending until the database and Power BI Desktop are available.
