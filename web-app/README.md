# Job Market Intelligence web app

Next.js 15 App Router, React 19, TypeScript, Tailwind CSS, and Supabase client
setup for the India Job Market Intelligence project.

## Run locally

```cmd
npm install
npm run dev
```

Open `http://localhost:3000` to view the India market overview dashboard.

The sidebar links scroll to working Skills, Salary, Location, Job Explorer, and
Career Intelligence sections. The job explorer searches the complete in-scope
sample and returns 10 source records per page; it is not a live vacancy feed.
Career skill coverage compares your entered skill names with the role's eight
most frequent skills in this dataset and is not an employment-readiness score.

The visible dashboard and explorer are generated from the real, processed India
sample. After refreshing the raw dataset or rerunning the cleaning step,
regenerate both payloads from the project root:

```cmd
python scripts\prepare_dataset.py
python scripts\build_dashboard_data.py
```

The data generator updates `src/lib/dashboard-data.json` and
`src/lib/job-explorer-data.json`. Keep the raw Parquet file unchanged; the
explorer uses only India postings in the documented inclusive IT scope.

## Supabase environment

Copy `.env.example` to `.env.local`, then set the Supabase project URL and
**publishable** key from the project API settings. Keep `.env.local` private.
Never put a Supabase secret/service-role key in a `NEXT_PUBLIC_` variable,
source file, repository, or chat. Database row access must be protected by the
project's Row Level Security policies.

The Supabase clients in `src/lib/supabase/` validate the public configuration
when called. They do not connect at module import time, so the scaffold can be
built before a Supabase project is configured.

The server client writes refreshed auth cookies and should be used in Route
Handlers or Server Actions. Server Component auth/session refresh middleware
will be added with the authentication integration phase.

## Checks

```cmd
npm run lint
npm run build
npm audit
```
