from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = PROJECT_ROOT / "data" / "raw" / "train.parquet"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
EXCEL_DIR = PROJECT_ROOT / "data" / "excel"

REQUIRED_COLUMNS = (
    "posting_id",
    "posted_date",
    "title",
    "company",
    "role",
    "seniority",
    "category",
    "city",
    "region",
    "country",
    "remote",
    "experience_years",
    "education",
    "skills",
    "salary_annual_usd",
    "company_domain",
    "fliar_profile_url",
)

TEXT_COLUMNS = tuple(
    column
    for column in REQUIRED_COLUMNS
    if column not in {"experience_years", "salary_annual_usd"}
)
KEY_COLUMNS = ("title", "company", "city", "region")
ALLOWED_COUNTRIES = {"IN", "US"}
SKILL_COLUMNS = (
    "source_row_number",
    "posting_id",
    "skill_raw",
    "skill_normalized",
)


def normalize_key(values: pd.Series) -> pd.Series:
    """Create a comparison key without changing the displayed source value."""
    keys = (
        values.astype("string")
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .str.casefold()
    )
    return keys.mask(keys.eq(""), pd.NA)


def _clean_source_frame(raw: pd.DataFrame) -> pd.DataFrame:
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(raw.columns))
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {missing_columns}")

    cleaned = raw.reset_index(drop=True).copy()
    cleaned.insert(0, "source_row_number", range(1, len(cleaned) + 1))

    for column in TEXT_COLUMNS:
        values = cleaned[column].astype("string").str.strip()
        cleaned[column] = values.mask(values.eq(""), pd.NA)

    cleaned["country"] = cleaned["country"].str.upper()
    countries = set(cleaned["country"].dropna().unique())
    unexpected_countries = countries - ALLOWED_COUNTRIES
    if unexpected_countries:
        raise ValueError(
            "Unexpected country codes found; review before filtering: "
            f"{sorted(unexpected_countries)}"
        )

    parsed_dates = pd.to_datetime(
        cleaned["posted_date"], format="%Y-%m-%d", errors="coerce"
    )
    invalid_dates = int(parsed_dates.isna().sum())
    if invalid_dates:
        raise ValueError(f"Found {invalid_dates} missing or invalid posted_date values")
    cleaned["posted_date"] = parsed_dates

    for column in ("experience_years", "salary_annual_usd"):
        cleaned[column] = pd.to_numeric(cleaned[column], errors="raise").astype(
            "Int64"
        )

    for column in KEY_COLUMNS:
        cleaned[f"{column}_key"] = normalize_key(cleaned[column])

    return cleaned


def _build_skill_rows(jobs: pd.DataFrame) -> pd.DataFrame:
    rows: list[tuple[int, object, str, str]] = []

    for row_number, posting_id, value in jobs[
        ["source_row_number", "posting_id", "skills"]
    ].itertuples(index=False, name=None):
        if pd.isna(value):
            continue

        seen: set[str] = set()
        for token in str(value).split("|"):
            skill_raw = re.sub(r"\s+", " ", token).strip()
            if not skill_raw:
                continue

            skill_normalized = skill_raw.casefold()
            if skill_normalized in seen:
                continue

            rows.append((int(row_number), posting_id, skill_raw, skill_normalized))
            seen.add(skill_normalized)

    return pd.DataFrame(rows, columns=SKILL_COLUMNS)


def prepare_india_jobs(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    cleaned = _clean_source_frame(raw)
    india_jobs = cleaned.loc[cleaned["country"].eq("IN")].copy()
    if india_jobs.empty:
        raise ValueError("No rows with verified country code IN were found")

    return india_jobs, _build_skill_rows(india_jobs)


def _missingness(frame: pd.DataFrame) -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = {}
    for column in frame.columns:
        values = frame[column]
        null_count = int(values.isna().sum())
        text_values = values.astype("string")
        blank_count = int(
            (values.notna() & text_values.str.strip().eq("")).sum()
        )
        if null_count or blank_count:
            result[column] = {
                "null": null_count,
                "blank": blank_count,
                "total_missing": null_count + blank_count,
            }
    return result


def _counts(series: pd.Series, limit: int | None = None) -> list[dict[str, object]]:
    values = series.astype("string").fillna("<MISSING>").replace("", "<MISSING>")
    counts = values.value_counts()
    if limit is not None:
        counts = counts.head(limit)
    return [{"value": str(value), "rows": int(count)} for value, count in counts.items()]


def _duplicate_profile(raw: pd.DataFrame) -> dict[str, int]:
    repeated_id_mask = raw["posting_id"].duplicated(keep=False)

    companies = normalize_key(raw["company"])
    titles = normalize_key(raw["title"])
    months = pd.to_datetime(raw["posted_date"], errors="coerce").dt.strftime("%Y-%m")
    composite_keys = pd.DataFrame(
        {"company": companies, "title": titles, "month": months}
    )
    repeated_composite_mask = composite_keys.duplicated(keep=False)

    return {
        "exact_duplicate_rows": int(raw.duplicated().sum()),
        "repeated_posting_id_rows": int(repeated_id_mask.sum()),
        "repeated_posting_id_groups": int(
            raw.loc[repeated_id_mask, "posting_id"].nunique()
        ),
        "repeated_company_title_month_rows": int(repeated_composite_mask.sum()),
        "repeated_company_title_month_groups": int(
            composite_keys.loc[repeated_composite_mask].drop_duplicates().shape[0]
        ),
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_quality_report(
    raw: pd.DataFrame,
    india_jobs: pd.DataFrame,
    skill_rows: pd.DataFrame,
    raw_path: Path,
) -> dict[str, object]:
    salary = india_jobs["salary_annual_usd"].dropna()
    experience = india_jobs["experience_years"].dropna()
    country_counts = raw["country"].value_counts(dropna=False)
    skill_counts = (
        skill_rows.groupby("skill_normalized")["source_row_number"]
        .nunique()
        .sort_values(ascending=False)
        .head(20)
    )
    monthly_counts = (
        india_jobs["posted_date"].dt.to_period("M").astype("string").value_counts()
    )

    return {
        "source_file": raw_path.name,
        "source_sha256": _sha256(raw_path),
        "source_rows": int(len(raw)),
        "source_columns": list(raw.columns),
        "source_dtypes": {column: str(dtype) for column, dtype in raw.dtypes.items()},
        "country_rows": {
            str(country): int(count) for country, count in country_counts.items()
        },
        "source_missingness": _missingness(raw),
        "duplicate_checks": _duplicate_profile(raw),
        "india_rows": int(len(india_jobs)),
        "india_date_range": {
            "min": india_jobs["posted_date"].min().date().isoformat(),
            "max": india_jobs["posted_date"].max().date().isoformat(),
        },
        "india_monthly_rows": {
            str(month): int(count) for month, count in monthly_counts.items()
        },
        "india_missingness": _missingness(india_jobs),
        "india_salary": {
            "disclosed_rows": int(salary.count()),
            "missing_rows": int(india_jobs["salary_annual_usd"].isna().sum()),
            "zero_rows": int(salary.eq(0).sum()),
            "median_annual_usd": float(salary.median()) if not salary.empty else None,
        },
        "india_experience": {
            "recorded_rows": int(experience.count()),
            "missing_rows": int(india_jobs["experience_years"].isna().sum()),
            "zero_rows": int(experience.eq(0).sum()),
            "median_years": float(experience.median()) if not experience.empty else None,
        },
        "india_top_categories": _counts(india_jobs["category"], limit=20),
        "india_top_roles": _counts(india_jobs["role"], limit=20),
        "india_top_cities": _counts(india_jobs["city"], limit=20),
        "india_top_skills_by_job_count": [
            {"skill": str(skill), "jobs": int(count)}
            for skill, count in skill_counts.items()
        ],
        "india_skill_rows": int(len(skill_rows)),
        "distinct_normalized_skills": int(skill_rows["skill_normalized"].nunique()),
        "processing_notes": [
            "Raw source rows are not modified.",
            "Processed rows include only country code IN.",
            "Empty text values are null in the processed output.",
            "Salary values remain annualized USD; no currency conversion is applied.",
            "Location and title keys normalize whitespace and case only; no aliases are merged.",
            "Skill tags are split on pipes, trimmed, case-folded, and deduplicated per source row.",
            "source_row_number refers to row order in this exact source file.",
        ],
    }


def run_preprocessing() -> None:
    if not RAW_FILE.is_file():
        raise FileNotFoundError(f"Raw dataset not found: {RAW_FILE}")

    raw = pd.read_parquet(RAW_FILE)
    india_jobs, skill_rows = prepare_india_jobs(raw)
    report = build_quality_report(raw, india_jobs, skill_rows, RAW_FILE)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    EXCEL_DIR.mkdir(parents=True, exist_ok=True)

    india_jobs.to_parquet(PROCESSED_DIR / "india_jobs.parquet", index=False)
    skill_rows.to_parquet(PROCESSED_DIR / "india_job_skills.parquet", index=False)
    india_jobs.to_csv(
        EXCEL_DIR / "india_jobs.csv",
        index=False,
        encoding="utf-8-sig",
        date_format="%Y-%m-%d",
    )
    skill_rows.to_csv(
        EXCEL_DIR / "india_job_skills.csv",
        index=False,
        encoding="utf-8-sig",
    )
    with (PROCESSED_DIR / "quality_report.json").open(
        "w", encoding="utf-8"
    ) as report_file:
        json.dump(report, report_file, ensure_ascii=False, indent=2)
        report_file.write("\n")

    print(f"Source rows: {len(raw):,}")
    print(f"India processed rows: {len(india_jobs):,}")
    print(f"Normalized job-skill rows: {len(skill_rows):,}")
    print(f"Processed data: {PROCESSED_DIR}")
    print(f"Excel-compatible CSV exports: {EXCEL_DIR}")
    print(f"Quality report: {PROCESSED_DIR / 'quality_report.json'}")


if __name__ == "__main__":
    run_preprocessing()
