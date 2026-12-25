import { NextResponse } from "next/server";
import jobsData from "@/lib/job-explorer-data.json";

type JobRecord = {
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

export const dynamic = "force-dynamic";

const pageSize = 10;
const jobs: JobRecord[] = jobsData;

function includes(value: string | null | undefined, query: string): boolean {
  return Boolean(value?.toLocaleLowerCase("en-IN").includes(query));
}

export function GET(request: Request) {
  const params = new URL(request.url).searchParams;
  const page = Number(params.get("page") ?? "1");
  const salaryMinText = params.get("salaryMin") ?? "";
  const salaryMaxText = params.get("salaryMax") ?? "";
  const salaryMin = salaryMinText ? Number(salaryMinText) : null;
  const salaryMax = salaryMaxText ? Number(salaryMaxText) : null;

  if (!Number.isInteger(page) || page < 1) {
    return NextResponse.json({ error: "Page must be a positive integer." }, { status: 400 });
  }
  if (
    (salaryMin !== null && (!Number.isFinite(salaryMin) || salaryMin < 0)) ||
    (salaryMax !== null && (!Number.isFinite(salaryMax) || salaryMax < 0)) ||
    (salaryMin !== null && salaryMax !== null && salaryMin > salaryMax)
  ) {
    return NextResponse.json({ error: "Enter a valid annual salary range in USD." }, { status: 400 });
  }

  const query = (params.get("q") ?? "").trim().toLocaleLowerCase("en-IN");
  const company = (params.get("company") ?? "").trim().toLocaleLowerCase("en-IN");
  const city = (params.get("city") ?? "").trim().toLocaleLowerCase("en-IN");
  const experience = (params.get("experience") ?? "").trim().toLocaleLowerCase("en-IN");
  const skill = (params.get("skill") ?? "").trim().toLocaleLowerCase("en-IN");
  const workMode = (params.get("workMode") ?? "").trim().toLocaleLowerCase("en-IN");
  const wantsUnknownWorkMode = workMode === "unknown";

  const filtered = jobs.filter((job) => {
    const matchesText =
      !query ||
      includes(job.title, query) ||
      includes(job.company, query) ||
      (job.skills ?? []).some((item) => includes(item, query));
    const matchesSalary =
      (salaryMin === null || (job.annualSalaryUsd !== null && job.annualSalaryUsd >= salaryMin)) &&
      (salaryMax === null || (job.annualSalaryUsd !== null && job.annualSalaryUsd <= salaryMax));

    return (
      matchesText &&
      (!company || includes(job.company, company)) &&
      (!city || includes(job.city, city)) &&
      (!experience || includes(job.seniority, experience)) &&
      (!skill || (job.skills ?? []).some((item) => includes(item, skill))) &&
      (!workMode ||
        (wantsUnknownWorkMode
          ? job.workMode === null
          : includes(job.workMode, workMode))) &&
      matchesSalary
    );
  });

  const start = (page - 1) * pageSize;
  const cities = Array.from(
    new Set(jobs.map((job) => job.city).filter(Boolean)),
  ).sort((left, right) => left!.localeCompare(right!, "en-IN"));
  const seniorities = Array.from(
    new Set(jobs.map((job) => job.seniority).filter(Boolean)),
  ).sort();

  return NextResponse.json({
    items: filtered.slice(start, start + pageSize),
    total: filtered.length,
    page,
    pageSize,
    pages: Math.ceil(filtered.length / pageSize),
    cities,
    seniorities,
  });
}
