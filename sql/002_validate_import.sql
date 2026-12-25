-- Overall counts for the imported source snapshot.
SELECT
    ds.source_file_name,
    ds.source_record_count,
    ds.imported_record_count,
    COUNT(j.job_id) AS jobs_in_database,
    COUNT(j.job_id) FILTER (WHERE sd.annual_salary_usd IS NOT NULL)
        AS disclosed_salary_rows,
    COUNT(j.job_id) FILTER (WHERE sd.annual_salary_usd = 0)
        AS zero_salary_rows
FROM public.data_sources AS ds
LEFT JOIN public.jobs AS j
    ON j.data_source_id = ds.data_source_id
LEFT JOIN public.salary_details AS sd
    ON sd.job_id = j.job_id
GROUP BY
    ds.data_source_id,
    ds.source_file_name,
    ds.source_record_count,
    ds.imported_record_count;

-- Repeated source IDs are allowed; this query makes them visible.
SELECT
    data_source_id,
    source_posting_id,
    COUNT(*) AS row_count
FROM public.jobs
GROUP BY data_source_id, source_posting_id
HAVING COUNT(*) > 1
ORDER BY row_count DESC, source_posting_id
LIMIT 20;

-- Skill demand is counted by distinct job, not raw skill-tag occurrences.
SELECT
    s.skill_display_name,
    COUNT(DISTINCT js.job_id) AS job_count
FROM public.skills AS s
JOIN public.job_skills AS js
    ON js.skill_id = s.skill_id
GROUP BY s.skill_id, s.skill_display_name
ORDER BY job_count DESC, s.skill_display_name
LIMIT 20;
