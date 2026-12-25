# Data cleaning and preprocessing

The raw dataset is kept unchanged at `data/raw/train.parquet`. Run the preparation
script from the project directory:

```cmd
python scripts\prepare_dataset.py
```

The script validates the expected source columns and country codes, converts
blank text values to nulls, parses the posting date, and selects records whose
verified country code is `IN`. It preserves the original displayed title,
company, city, and region values. Additional `*_key` fields normalize
whitespace and letter case for matching; they do not merge spelling or location
aliases.

The source `posting_id` is retained as provided. A `source_row_number` identifies
each row in this exact source file because source IDs repeat across US postings.
It is a dataset-row reference, not a globally stable identifier.

Skills are split on `|` into a separate job-skill table. The original tag is
retained as `skill_raw`; `skill_normalized` is trimmed, case-folded, and
deduplicated within each source row.

Salary remains nullable and in annualized USD. No INR conversion, salary
imputation, or unsupported salary correction is performed. Blank work mode
remains null rather than being classified as onsite. The report records missing
values and duplicate checks for the original source.

Outputs:

- `data/processed/india_jobs.parquet`: cleaned India-only job rows.
- `data/processed/india_job_skills.parquet`: normalized job-skill rows.
- `data/processed/quality_report.json`: source hash and processing-quality
  summary.
- `data/excel/india_jobs.csv`: UTF-8 CSV export that Excel can open.
- `data/excel/india_job_skills.csv`: UTF-8 CSV export for skill analysis.

The published file is a company-based sample, not the complete collection.
Monthly counts should not be interpreted as hiring trends without accounting
for the source's uneven collection coverage. Review the dataset card and its
CC BY-NC 4.0 terms before redistributing source or derived data.

Run the focused checks from the project directory with:

```cmd
python -m unittest discover -s tests
```
