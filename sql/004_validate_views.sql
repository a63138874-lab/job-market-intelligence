-- The current source snapshot should resolve to the imported Fliar sample.
SELECT *
FROM public.vw_fliar_current_source;

-- This sample produced 8,936 rows under the documented inclusive IT scope.
-- Recheck this expected count if the source snapshot or scope rule changes.
SELECT
    COUNT(*) AS actual_it_rows,
    8936 AS expected_it_rows,
    COUNT(*) = 8936 AS matches_profiled_sample
FROM public.vw_india_it_jobs;

-- Market overview KPIs, including explicit unknown work-mode counts.
SELECT *
FROM public.vw_market_overview;

-- Verify one salary detail exists per job; a null amount means undisclosed.
SELECT
    COUNT(*) AS jobs_without_salary_detail_row
FROM public.jobs AS j
JOIN public.vw_fliar_current_source AS source
    ON source.data_source_id = j.data_source_id
LEFT JOIN public.salary_details AS sd
    ON sd.job_id = j.job_id
WHERE sd.job_id IS NULL;

-- Counts by work mode should include an 'unknown' group.
SELECT *
FROM public.vw_work_mode_demand
ORDER BY work_mode;

-- Salary views use only the source's documented India annual-USD bounds.
SELECT
    COUNT(*) AS salary_rows_outside_source_bounds
FROM public.vw_india_it_jobs
WHERE annual_salary_usd IS NOT NULL
  AND salary_in_source_bounds IS NOT TRUE;
