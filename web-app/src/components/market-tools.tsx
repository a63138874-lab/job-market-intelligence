"use client";

import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";

type SkillDemand = {
  label: string;
  count: number;
};

type RoleDemand = {
  role: string;
  label: string;
  skills: SkillDemand[];
};

type Job = {
  id: number;
  postedDate: string;
  title: string;
  company: string | null;
  role: string | null;
  category: string | null;
  city: string | null;
  region: string | null;
  seniority: string | null;
  workMode: string | null;
  experienceYears: number | null;
  annualSalaryUsd: number | null;
  skills: string[];
};

type JobResponse = {
  items: Job[];
  total: number;
  page: number;
  pageSize: number;
  pages: number;
  cities: string[];
  seniorities: string[];
};

type Filters = {
  q: string;
  company: string;
  city: string;
  experience: string;
  skill: string;
  salaryMin: string;
  salaryMax: string;
  workMode: string;
};

const emptyFilters: Filters = {
  q: "",
  company: "",
  city: "",
  experience: "",
  skill: "",
  salaryMin: "",
  salaryMax: "",
  workMode: "",
};

function formatNumber(value: number): string {
  return String(value).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

function formatDate(value: string): string {
  return new Date(`${value}T00:00:00`).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function formatSeniority(value: string): string {
  return value.charAt(0).toUpperCase() + value.slice(1);
}

export function JobsExplorer() {
  const [draft, setDraft] = useState(emptyFilters);
  const [filters, setFilters] = useState(emptyFilters);
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<JobResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryCount, setRetryCount] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const params = new URLSearchParams({ page: String(page) });
    Object.entries(filters).forEach(([key, value]) => {
      if (value.trim()) params.set(key, value.trim());
    });

    async function loadJobs() {
      setLoading(true);
      setError(null);
      try {
        const response = await fetch(`/api/jobs?${params.toString()}`, {
          signal: controller.signal,
        });
        if (!response.ok) {
          const body = (await response.json()) as { error?: string };
          throw new Error(body.error ?? "Could not load the sample postings.");
        }
        setResult((await response.json()) as JobResponse);
      } catch (caught) {
        if (caught instanceof DOMException && caught.name === "AbortError") return;
        setError(
          caught instanceof Error
            ? caught.message
            : "Could not load the sample postings. Try again.",
        );
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    void loadJobs();
    return () => controller.abort();
  }, [filters, page, retryCount]);

  function applyFilters(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPage(1);
    setFilters({ ...draft });
  }

  function updateDraft(name: keyof Filters, value: string) {
    setDraft((current) => ({ ...current, [name]: value }));
  }

  function clearFilters() {
    setDraft(emptyFilters);
    setFilters(emptyFilters);
    setPage(1);
  }

  return (
    <section
      className="panel explorer-panel"
      id="explore-jobs"
      aria-labelledby="explorer-title"
    >
      <div className="panel-heading">
        <div>
          <p className="eyebrow">JOB EXPLORER</p>
          <h2 id="explorer-title">Search the in-scope sample</h2>
        </div>
        <span className="panel-period">Real dataset records</span>
      </div>
      <p className="panel-subtitle">
        Search and filter all 8,936 in-scope postings. Salary filters include
        only disclosed salaries in the source range.
      </p>
      <form className="job-filters" onSubmit={applyFilters}>
        <label>
          Job title or keyword
          <input
            name="q"
            value={draft.q}
            onChange={(event) => updateDraft("q", event.target.value)}
            placeholder="e.g. data analyst"
          />
        </label>
        <label>
          Company
          <input
            name="company"
            value={draft.company}
            onChange={(event) => updateDraft("company", event.target.value)}
            placeholder="Company name"
          />
        </label>
        <label>
          City
          <input
            name="city"
            list="job-cities"
            value={draft.city}
            onChange={(event) => updateDraft("city", event.target.value)}
            placeholder="Any Indian city"
          />
          <datalist id="job-cities">
            {(result?.cities ?? []).map((city) => <option key={city} value={city} />)}
          </datalist>
        </label>
        <label>
          Source seniority
          <select
            name="experience"
            value={draft.experience}
            onChange={(event) => updateDraft("experience", event.target.value)}
          >
            <option value="">All levels</option>
            {(result?.seniorities ?? []).map((level) => (
              <option key={level} value={level}>{formatSeniority(level)}</option>
            ))}
          </select>
        </label>
        <label>
          Skill
          <input
            name="skill"
            value={draft.skill}
            onChange={(event) => updateDraft("skill", event.target.value)}
            placeholder="e.g. python"
          />
        </label>
        <label>
          Work mode
          <select
            name="workMode"
            value={draft.workMode}
            onChange={(event) => updateDraft("workMode", event.target.value)}
          >
            <option value="">Any / not stated</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">Onsite</option>
            <option value="unknown">Not stated</option>
          </select>
        </label>
        <label>
          Minimum annual salary (USD)
          <input
            name="salaryMin"
            type="number"
            min="0"
            value={draft.salaryMin}
            onChange={(event) => updateDraft("salaryMin", event.target.value)}
            placeholder="No minimum"
          />
        </label>
        <label>
          Maximum annual salary (USD)
          <input
            name="salaryMax"
            type="number"
            min="0"
            value={draft.salaryMax}
            onChange={(event) => updateDraft("salaryMax", event.target.value)}
            placeholder="No maximum"
          />
        </label>
        <div className="filter-actions">
          <button className="primary-button" type="submit">Search postings</button>
          <button className="text-button" type="button" onClick={clearFilters}>
            Clear filters
          </button>
        </div>
      </form>

      <div className="job-results-heading" aria-live="polite">
        <strong>
          {loading
            ? "Searching postings…"
            : `${formatNumber(result?.total ?? 0)} matching postings`}
        </strong>
        {result && result.total > 0 && (
          <span>
            Page {result.page} of {result.pages} · 10 per page
          </span>
        )}
      </div>

      {error && (
        <p className="error-state" role="alert">
          {error}
          <button className="text-button" type="button" onClick={() => setRetryCount((count) => count + 1)}>
            Retry
          </button>
        </p>
      )}
      {!loading && !error && result?.items.length === 0 && (
        <p className="empty-state">No postings match those filters. Try changing or clearing them.</p>
      )}
      {result?.items.length ? (
        <div className="job-list" aria-busy={loading}>
          {result.items.map((job) => (
            <article className="job-result" key={job.id}>
              <div className="job-result-main">
                <h3>{job.title}</h3>
                <p>
                  {job.company ?? "Company not listed"}
                  <span> · </span>
                  {[job.city, job.region].filter(Boolean).join(", ") || "Location not listed"}
                </p>
                <div className="job-tags">
                  {job.seniority && <span>{formatSeniority(job.seniority)}</span>}
                  {job.workMode && <span>{formatSeniority(job.workMode)}</span>}
                  {job.experienceYears !== null && <span>{job.experienceYears}+ years source experience</span>}
                  <span>Posted {formatDate(job.postedDate)}</span>
                </div>
                {job.skills.length > 0 && (
                  <div className="job-skill-list">
                    {job.skills.slice(0, 6).map((skill) => <span key={skill}>{skill}</span>)}
                  </div>
                )}
              </div>
              <div className="job-result-salary">
                <strong>
                  {job.annualSalaryUsd === null
                    ? "Salary not disclosed"
                    : `${formatNumber(job.annualSalaryUsd)} USD`}
                </strong>
                {job.annualSalaryUsd !== null && <span>annualized · source reported</span>}
              </div>
            </article>
          ))}
        </div>
      ) : null}
      {result && result.pages > 1 && (
        <div className="pagination">
          <button
            className="secondary-button"
            type="button"
            disabled={page <= 1 || loading}
            onClick={() => setPage((current) => current - 1)}
          >
            Previous
          </button>
          <span>{page} / {result.pages}</span>
          <button
            className="secondary-button"
            type="button"
            disabled={page >= result.pages || loading}
            onClick={() => setPage((current) => current + 1)}
          >
            Next
          </button>
        </div>
      )}
      <p className="panel-footnote">
        A company-based sample, not a live vacancy feed. Salary is annualized USD
        from the source; blank salary remains undisclosed.
      </p>
    </section>
  );
}

export function CareerIntelligence({ roles }: { roles: RoleDemand[] }) {
  const [role, setRole] = useState(roles[0]?.role ?? "");
  const [skillsText, setSkillsText] = useState("");
  const target = roles.find((item) => item.role === role) ?? roles[0];
  const enteredSkills = useMemo(
    () => new Set(skillsText.split(",").map((skill) => skill.trim().toLocaleLowerCase("en-IN")).filter(Boolean)),
    [skillsText],
  );
  const matched = target?.skills.filter((skill) => enteredSkills.has(skill.label.toLocaleLowerCase("en-IN"))) ?? [];
  const missing = target?.skills.filter((skill) => !enteredSkills.has(skill.label.toLocaleLowerCase("en-IN"))) ?? [];
  const coverage = target?.skills.length
    ? Math.round((matched.length / target.skills.length) * 100)
    : 0;

  return (
    <section
      className="panel career-panel"
      id="career-intelligence"
      aria-labelledby="career-title"
    >
      <div className="panel-heading">
        <div>
          <p className="eyebrow">CAREER INTELLIGENCE</p>
          <h2 id="career-title">Compare your skills with role demand</h2>
        </div>
        <span className="panel-period">Dataset coverage, not a prediction</span>
      </div>
      <p className="panel-subtitle">
        Choose a target role and enter comma-separated skills. We compare exact
        normalized names with that role&apos;s 8 most frequent skills in this sample.
      </p>
      <div className="career-form">
        <label>
          Target role
          <select value={role} onChange={(event) => setRole(event.target.value)}>
            {roles.map((item) => <option key={item.role} value={item.role}>{item.label}</option>)}
          </select>
        </label>
        <label>
          Your skills (comma separated)
          <input
            value={skillsText}
            onChange={(event) => setSkillsText(event.target.value)}
            placeholder="e.g. python, sql, aws"
          />
        </label>
      </div>
      <div className="coverage-summary" aria-live="polite">
        <strong>{coverage}%</strong>
        <span>
          Skill coverage · {matched.length} of {target?.skills.length ?? 0} most-demanded skills listed
        </span>
      </div>
      <div className="coverage-progress" role="progressbar" aria-label="Skill coverage" aria-valuenow={coverage} aria-valuemin={0} aria-valuemax={100}>
        <span style={{ width: `${coverage}%` }} />
      </div>
      <div className="coverage-columns">
        <div>
          <h3>Skills you listed that match</h3>
          {matched.length ? (
            <ul>{matched.map((skill) => <li key={skill.label}>{skill.label} <span>{formatNumber(skill.count)} postings</span></li>)}</ul>
          ) : <p>Enter skills using the exact names shown here to see matches.</p>}
        </div>
        <div>
          <h3>Most-demanded skills not listed</h3>
          {missing.length ? (
            <ul>{missing.map((skill) => <li key={skill.label}>{skill.label} <span>{formatNumber(skill.count)} postings</span></li>)}</ul>
          ) : <p>You listed all top skills for this role in the sample.</p>}
        </div>
      </div>
      <p className="panel-footnote">
        Coverage is the share of the role&apos;s top 8 sample skills you entered.
        It is not a readiness score, hiring probability, or recommendation of
        employment outcomes.
      </p>
    </section>
  );
}
