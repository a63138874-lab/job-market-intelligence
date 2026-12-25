# India Job Market Intelligence

An end-to-end data project for exploring sampled India IT job postings through
an interactive dashboard, a job explorer, and SQL analytics.

**Live dashboard:** [web-app-three-khaki.vercel.app](https://web-app-three-khaki.vercel.app)  
**GitHub:** [a63138874-lab/job-market-intelligence](https://github.com/a63138874-lab/job-market-intelligence)

## What it includes

- **Market overview:** job-posting, company, location, skill, and salary
  summaries.
- **Job explorer:** search and browse source records in the in-scope sample.
- **Career skill coverage:** compare entered skills with frequently listed
  skills for a selected role. This is a dataset comparison, not an employment
  readiness score.
- **Data pipeline:** clean and validate the source data, derive India-specific
  datasets, and generate dashboard payloads.
- **SQL and Power BI materials:** PostgreSQL analytics views, validation
  queries, and Power BI model guidance.

## Data and scope

The source is [Fliar Research Job Postings 2026](https://huggingface.co/datasets/fliarbi/job-postings-2026).
This project uses a company-based sample, not a complete or live vacancy feed.
The current dashboard scope includes software and IT, data and AI, and
information security roles. Its 8,936 in-scope postings are drawn from 19,994
India rows in the source sample.

The source dataset is licensed **CC BY-NC 4.0**. Review the
[license terms](https://creativecommons.org/licenses/by-nc/4.0/) before
redistributing the source or derived data, or using them commercially. Monthly
counts describe the sample's collection coverage and should not be interpreted
as hiring trends without accounting for that coverage.

## Run the dashboard locally

Requirements: Node.js and npm.

```cmd
cd web-app
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Keep the terminal open
while using the app; press `Ctrl+C` to stop the development server.

To run the production build:

```cmd
cd web-app
npm run build
```

No Supabase environment variables are required for the current dashboard.
Keep any local `.env.local` file private.

## Refresh the processed data

From the project root, install Python with `pandas` and `pyarrow`, then run:

```cmd
python -m pip install pandas pyarrow
python scripts\prepare_dataset.py
python scripts\build_dashboard_data.py
python -m unittest discover -s tests
```

The scripts read `data/raw/train.parquet`, create processed Parquet and CSV
outputs, and update the dashboard data in `web-app/src/lib/`. See
[`documentation/data-cleaning.md`](documentation/data-cleaning.md) for details.

## Repository structure

```text
data/           Raw, processed, and CSV-exported datasets
documentation/  Data-cleaning, schema, and analytics notes
powerbi/        Measures and model guidance
scripts/        Data preparation, dashboard generation, and import scripts
sql/            PostgreSQL schema, analytics views, and validation queries
tests/          Python data-pipeline tests
web-app/        Next.js dashboard and jobs API
```

## Further documentation

- [Database schema](documentation/database-schema.md)
- [SQL analytics and metric definitions](documentation/sql-analytics.md)
- [Web app setup and notes](web-app/README.md)
