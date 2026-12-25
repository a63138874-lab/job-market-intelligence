import dashboardData from "@/lib/dashboard-data.json";
import { CareerIntelligence, JobsExplorer } from "@/components/market-tools";

type DashboardItem = {
  label: string;
  count: number;
};

type SalaryItem = DashboardItem & {
  medianAnnualSalaryUsd: number;
};

type RoleDemand = {
  role: string;
  label: string;
  skills: DashboardItem[];
};

const MONTH_NAMES = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "May",
  "Jun",
  "Jul",
  "Aug",
  "Sep",
  "Oct",
  "Nov",
  "Dec",
];

function formatNumber(value: number): string {
  return String(value).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

function formatPercent(value: number): string {
  return value.toFixed(1);
}

function formatCurrency(value: number): string {
  return `$${formatNumber(Math.round(value))}`;
}

function formatDate(value: string): string {
  const [year, month, day] = value.split("-");
  return `${Number(day)} ${MONTH_NAMES[Number(month) - 1]} ${year}`;
}

function Icon({
  name,
  size = 18,
}: {
  name: string;
  size?: number;
}) {
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.7,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true as const,
  };

  switch (name) {
    case "overview":
      return (
        <svg {...common}>
          <rect x="3" y="3" width="8" height="8" rx="1.5" />
          <rect x="13" y="3" width="8" height="5" rx="1.5" />
          <rect x="13" y="10" width="8" height="11" rx="1.5" />
          <rect x="3" y="13" width="8" height="8" rx="1.5" />
        </svg>
      );
    case "skills":
      return (
        <svg {...common}>
          <path d="m8 8-4 4 4 4" />
          <path d="m16 8 4 4-4 4" />
          <path d="m14 4-4 16" />
        </svg>
      );
    case "salary":
      return (
        <svg {...common}>
          <path d="M12 2v20" />
          <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
        </svg>
      );
    case "location":
      return (
        <svg {...common}>
          <path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z" />
          <circle cx="12" cy="10" r="2.5" />
        </svg>
      );
    case "jobs":
      return (
        <svg {...common}>
          <rect x="3" y="7" width="18" height="13" rx="2" />
          <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
          <path d="M3 12h18M10 12v2h4v-2" />
        </svg>
      );
    case "career":
      return (
        <svg {...common}>
          <circle cx="12" cy="8" r="4" />
          <path d="M5 21a7 7 0 0 1 14 0" />
          <path d="m16 15 1.5 1.5L21 13" />
        </svg>
      );
    case "arrow":
      return (
        <svg {...common}>
          <path d="M5 12h14" />
          <path d="m13 6 6 6-6 6" />
        </svg>
      );
    case "spark":
      return (
        <svg {...common}>
          <path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3Z" />
          <path d="m19 15 .9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z" />
        </svg>
      );
    default:
      return null;
  }
}

function Sidebar() {
  const navigation = [
    { label: "Overview", icon: "overview", href: "#overview", active: true },
    { label: "Skills intelligence", icon: "skills", href: "#skills-intelligence" },
    { label: "Salary insights", icon: "salary", href: "#salary-insights" },
    { label: "Location insights", icon: "location", href: "#location-insights" },
    { label: "Explore jobs", icon: "jobs", href: "#explore-jobs" },
    { label: "Career intelligence", icon: "career", href: "#career-intelligence" },
  ];

  return (
    <aside className="sidebar">
      <a className="brand" href="#overview" aria-label="Naukri Lens overview">
        <span className="brand-mark">
          <span />
          <span />
          <span />
        </span>
        <span className="brand-copy">
          <strong>naukri lens</strong>
          <small>INDIA JOB MARKET</small>
        </span>
      </a>

      <div className="sidebar-section-label">WORKSPACE</div>
      <nav className="sidebar-nav" aria-label="Main navigation">
        {navigation.map((item) => (
          <a
            className={`nav-item${item.active ? " nav-item-active" : ""}`}
            href={item.href}
            aria-current={item.active ? "page" : undefined}
            aria-label={item.label}
            title={item.label}
            key={item.label}
          >
            <Icon name={item.icon} size={18} />
            <span>{item.label}</span>
          </a>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <div className="sidebar-source-icon">
          <Icon name="spark" size={17} />
        </div>
        <p>Data-backed career decisions</p>
        <span>Built on real job-posting data</span>
        <div className="sidebar-bottom-rule" />
        <div className="sidebar-profile">
          <div className="profile-avatar">IN</div>
          <div>
            <strong>India market</strong>
            <span>Public dataset</span>
          </div>
          <span className="profile-status" aria-label="Data loaded" />
        </div>
      </div>
    </aside>
  );
}

function MetricCard({
  label,
  value,
  detail,
  icon,
  accent,
}: {
  label: string;
  value: string;
  detail: string;
  icon: string;
  accent: string;
}) {
  return (
    <article className="metric-card">
      <div className="metric-top">
        <span className="metric-label">{label}</span>
        <span className={`metric-icon ${accent}`}>
          <Icon name={icon} size={18} />
        </span>
      </div>
      <strong className="metric-value">{value}</strong>
      <span className="metric-detail">{detail}</span>
    </article>
  );
}

function MonthlyChart({ items }: { items: { month: string; count: number }[] }) {
  const width = 620;
  const height = 220;
  const left = 46;
  const right = 12;
  const top = 14;
  const bottom = 34;
  const plotWidth = width - left - right;
  const plotHeight = height - top - bottom;
  const maximum = Math.max(...items.map((item) => item.count), 1);
  const step = plotWidth / items.length;
  const barWidth = Math.min(42, step * 0.52);
  const tickValues = [0, Math.round(maximum / 2), maximum];
  const formatMonth = (month: string) =>
    MONTH_NAMES[Number(month.slice(5, 7)) - 1];

  return (
    <div className="chart-frame">
      <svg
        className="monthly-chart"
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Sample job postings by month, January to June 2026. Collection coverage changes over time."
      >
        {tickValues.map((value) => {
          const y = top + plotHeight - (value / maximum) * plotHeight;
          return (
            <g key={value}>
              <line
                x1={left}
                x2={width - right}
                y1={y}
                y2={y}
                className="chart-gridline"
              />
              <text x={left - 9} y={y + 4} textAnchor="end" className="chart-tick">
                {formatNumber(value)}
              </text>
            </g>
          );
        })}
        {items.map((item, index) => {
          const barHeight = (item.count / maximum) * plotHeight;
          const x = left + index * step + (step - barWidth) / 2;
          const y = top + plotHeight - barHeight;
          return (
            <g key={item.month}>
              <rect
                x={x}
                y={y}
                width={barWidth}
                height={Math.max(barHeight, 2)}
                rx="5"
                className={`chart-bar${index === items.length - 1 ? " chart-bar-current" : ""}`}
              >
                <desc>{`${formatMonth(item.month)} ${item.month.slice(0, 4)}: ${formatNumber(item.count)} sampled postings`}</desc>
              </rect>
              <text
                x={x + barWidth / 2}
                y={height - 10}
                textAnchor="middle"
                className="chart-month"
              >
                {formatMonth(item.month)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

function HorizontalBars({
  items,
  variant,
}: {
  items: DashboardItem[];
  variant: "skill" | "city";
}) {
  const maximum = Math.max(...items.map((item) => item.count), 1);

  return (
    <ol className={`horizontal-bars ${variant}-bars`}>
      {items.map((item, index) => (
        <li className="bar-row" key={item.label}>
          <span className="bar-rank">{String(index + 1).padStart(2, "0")}</span>
          <span className="bar-label" title={item.label}>
            {item.label}
          </span>
          <span className="bar-track">
            <span
              className={`bar-fill ${variant}-fill`}
              style={{ width: `${Math.max((item.count / maximum) * 100, 2)}%` }}
            />
          </span>
          <span className="bar-count">{formatNumber(item.count)}</span>
        </li>
      ))}
    </ol>
  );
}

function SalaryRows({ items }: { items: SalaryItem[] }) {
  const maximum = Math.max(...items.map((item) => item.medianAnnualSalaryUsd), 1);

  if (!items.length) {
    return <p className="empty-state">No salary records are available for this grouping.</p>;
  }

  return (
    <ol className="salary-bars">
      {items.map((item) => (
        <li key={item.label}>
          <div className="salary-row-heading">
            <span>{item.label}</span>
            <strong>{formatCurrency(item.medianAnnualSalaryUsd)}</strong>
          </div>
          <div className="salary-track">
            <span style={{ width: `${Math.max((item.medianAnnualSalaryUsd / maximum) * 100, 2)}%` }} />
          </div>
          <small>{item.count} disclosed salary {item.count === 1 ? "record" : "records"}</small>
        </li>
      ))}
    </ol>
  );
}

function WorkModeCard() {
  const { scope } = dashboardData;
  const remotePercent = scope.remotePercentOfAllPostings;
  const hybridPercent = (scope.hybridCount / scope.totalPostings) * 100;
  const onsitePercent = (scope.onsiteCount / scope.totalPostings) * 100;
  const unknownPercent = Math.max(
    0,
    100 - remotePercent - hybridPercent - onsitePercent,
  );

  return (
    <section className="panel work-mode-panel" aria-labelledby="work-mode-title">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">WORK ARRANGEMENT</p>
          <h2 id="work-mode-title">Work mode disclosure</h2>
        </div>
        <span className="heading-icon">
          <Icon name="location" size={18} />
        </span>
      </div>
      <div className="work-mode-body">
        <div
          className="mode-donut"
          role="img"
          aria-label={`Remote ${formatPercent(remotePercent)} percent, hybrid ${formatPercent(hybridPercent)} percent, onsite ${formatPercent(onsitePercent)} percent, unspecified ${formatPercent(unknownPercent)} percent`}
          style={{
            background: `conic-gradient(var(--teal) 0% ${remotePercent}%, var(--blue) ${remotePercent}% ${remotePercent + hybridPercent}%, var(--amber) ${remotePercent + hybridPercent}% ${remotePercent + hybridPercent + onsitePercent}%, #e8edf3 ${remotePercent + hybridPercent + onsitePercent}% 100%)`,
          }}
        >
          <div className="mode-donut-inner">
            <strong>{formatPercent(remotePercent)}%</strong>
            <span>remote</span>
          </div>
        </div>
        <div className="mode-legend">
          <div>
            <span className="legend-dot dot-remote" />
            <span>Remote</span>
            <strong>{formatNumber(scope.remoteCount)}</strong>
          </div>
          <div>
            <span className="legend-dot dot-hybrid" />
            <span>Hybrid</span>
            <strong>{formatNumber(scope.hybridCount)}</strong>
          </div>
          <div>
            <span className="legend-dot dot-onsite" />
            <span>Onsite</span>
            <strong>{formatNumber(scope.onsiteCount)}</strong>
          </div>
          <div>
            <span className="legend-dot dot-unknown" />
            <span>Not stated</span>
            <strong>{formatNumber(scope.unknownWorkModeCount)}</strong>
          </div>
        </div>
      </div>
      <p className="panel-footnote">
        Most postings don’t state a work mode. Remote share is a lower bound,
        not a complete remote-work estimate.
      </p>
    </section>
  );
}

function DisclosureCard() {
  const { scope } = dashboardData;

  return (
    <section className="insight-card" aria-labelledby="disclosure-title">
      <div className="insight-icon">
        <Icon name="spark" size={19} />
      </div>
      <div className="insight-copy">
        <span className="insight-label">A NOTE ON THIS SAMPLE</span>
        <h2 id="disclosure-title">
          Salary is listed on {formatPercent(scope.salaryDisclosurePercent)}%
          {" "}of in-scope postings
        </h2>
        <p>
          The median shown uses           {formatNumber(scope.salaryEligibleCount)}
          {" "}disclosed salaries in the source&apos;s India range of $1,200–$500,000
          annualized USD. Amounts may still reflect source annualization errors.
        </p>
      </div>
      <div className="insight-stat">
        <strong>{formatNumber(scope.salaryEligibleCount)}</strong>
        <span>salary records</span>
      </div>
    </section>
  );
}

export function OverviewDashboard() {
  const { scope, source } = dashboardData;
  const medianSalary =
    scope.medianAnnualSalaryUsd === null
      ? "—"
      : formatCurrency(scope.medianAnnualSalaryUsd);
  const lastPosted = formatDate(source.lastPostedDate);

  return (
    <div className="app-shell" id="overview">
      <Sidebar />
      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Market intelligence</span>
            <span className="breadcrumb-divider">/</span>
            <strong>Overview</strong>
          </div>
          <div className="topbar-meta">
            <span className="live-dot" />
            <span>Source snapshot</span>
            <span className="topbar-divider" />
            <span>Updated through {lastPosted}</span>
            <div className="topbar-avatar">IN</div>
          </div>
        </header>

        <div className="dashboard-content">
          <section className="page-intro">
            <div>
              <div className="page-kicker">
                <span className="kicker-line" />
                INDIA · TECHNOLOGY LABOUR MARKET
              </div>
              <h1>Market overview</h1>
              <p>
                A clearer view of skills, roles and opportunity across India&apos;s
                technology job market.
              </p>
            </div>
            <div className="snapshot-badge">
              <span className="snapshot-icon">
                <Icon name="overview" size={16} />
              </span>
              <span>
                <strong>Sample snapshot</strong>
                <small>Jan – Jun 2026</small>
              </span>
            </div>
          </section>

          <section className="metric-grid" aria-label="Market key indicators">
            <MetricCard
              label="IT postings"
              value={formatNumber(scope.totalPostings)}
              detail="In the India sample"
              icon="jobs"
              accent="icon-blue"
            />
            <MetricCard
              label="Companies hiring"
              value={formatNumber(scope.companyCount)}
              detail="Distinct source company entries"
              icon="overview"
              accent="icon-teal"
            />
            <MetricCard
              label="Median disclosed salary"
              value={medianSalary}
              detail={`${formatNumber(scope.salaryEligibleCount)} records · annual USD`}
              icon="salary"
              accent="icon-violet"
            />
            <MetricCard
              label="Salary disclosure"
              value={`${formatPercent(scope.salaryDisclosurePercent)}%`}
              detail={`${formatNumber(scope.disclosedSalaryCount)} postings list pay`}
              icon="spark"
              accent="icon-amber"
            />
          </section>

          <section className="secondary-metrics" aria-label="Additional indicators">
            <div className="secondary-metric">
              <span className="secondary-dot dot-remote" />
              <span>Marked remote</span>
              <strong>{formatPercent(scope.remotePercentOfAllPostings)}%</strong>
              <small>{formatNumber(scope.remoteCount)} postings</small>
            </div>
            <span className="secondary-separator" />
            <div className="secondary-metric">
              <span className="secondary-dot dot-entry" />
              <span>Entry / intern labels</span>
              <strong>{formatPercent(scope.entryOrInternPercentOfAllPostings)}%</strong>
              <small>Source seniority proxy</small>
            </div>
            <span className="secondary-separator" />
            <div className="secondary-metric">
              <span className="secondary-dot dot-city" />
              <span>Listed city locations</span>
              <strong>{formatNumber(scope.cityLocationCount)}</strong>
              <small>City and region pairs</small>
            </div>
          </section>

          <div className="primary-grid">
            <section
              className="panel trend-panel"
              aria-labelledby="posting-trend-title"
            >
              <div className="panel-heading">
                <div>
                  <p className="eyebrow">POSTING COVERAGE</p>
                  <h2 id="posting-trend-title">Postings in the sample</h2>
                </div>
                <span className="panel-period">Jan – Jun 2026</span>
              </div>
              <MonthlyChart items={dashboardData.monthlyPostings} />
              <div className="chart-legend">
                <span className="legend-dot dot-chart" />
                <span>India IT postings by published month</span>
              </div>
              <p className="panel-footnote">
                Collection coverage changes over time; monthly counts are not
                hiring estimates.
              </p>
            </section>

            <section
              className="panel skill-panel"
              id="skills-intelligence"
              aria-labelledby="skills-title"
            >
              <div className="panel-heading">
                <div>
                  <p className="eyebrow">SKILLS INTELLIGENCE</p>
                  <h2 id="skills-title">Most requested skills</h2>
                </div>
                <span className="heading-icon skill-heading-icon">
                  <Icon name="skills" size={18} />
                </span>
              </div>
              <p className="panel-subtitle">Number of in-scope postings listing each skill</p>
              <HorizontalBars items={dashboardData.topSkills} variant="skill" />
              <p className="panel-footnote">
                A posting can list multiple skills. Counts are distinct postings,
                not skill mentions.
              </p>
            </section>
          </div>

          <div className="secondary-grid">
            <section
              className="panel city-panel"
              id="location-insights"
              aria-labelledby="cities-title"
            >
              <div className="panel-heading">
                <div>
                  <p className="eyebrow">LOCATION INTELLIGENCE</p>
                  <h2 id="cities-title">Cities with the most postings</h2>
                </div>
                <span className="heading-icon city-heading-icon">
                  <Icon name="location" size={18} />
                </span>
              </div>
              <p className="panel-subtitle">Listed Indian cities in the IT sample</p>
              <HorizontalBars items={dashboardData.topCities} variant="city" />
            </section>

            <WorkModeCard />
          </div>

          <DisclosureCard />

          <section className="salary-section" id="salary-insights" aria-labelledby="salary-insights-title">
            <div className="section-intro">
              <p className="eyebrow">SALARY INTELLIGENCE</p>
              <h2 id="salary-insights-title">Disclosed annual salary by role and city</h2>
              <p>
                Median source-reported annualized USD. Only salaries between
                $1,200 and $500,000 are included; sample sizes are shown.
              </p>
            </div>
            <div className="salary-grid">
              <section className="panel" aria-labelledby="salary-role-title">
                <div className="panel-heading">
                  <h2 id="salary-role-title">By technical role</h2>
                  <span className="panel-period">Median · USD</span>
                </div>
                <SalaryRows items={dashboardData.salaryByRole} />
              </section>
              <section className="panel" aria-labelledby="salary-city-title">
                <div className="panel-heading">
                  <h2 id="salary-city-title">By city</h2>
                  <span className="panel-period">Median · USD</span>
                </div>
                <SalaryRows items={dashboardData.salaryByCity} />
              </section>
            </div>
            <p className="panel-footnote salary-note">
              Salary disclosure is sparse in this dataset and source annualization
              may be inaccurate. Do not treat these small samples as market-wide
              salary estimates.
            </p>
          </section>

          <JobsExplorer />
          <CareerIntelligence roles={dashboardData.roleSkillDemand as RoleDemand[]} />

          <section className="data-footer" id="roadmap">
            <div className="data-footer-brand">
              <span className="footer-mark">
                <span />
                <span />
                <span />
              </span>
              <span>
                <strong>{source.name}</strong>
                <small>
                  {formatNumber(source.indiaRows)} India rows in a{" "}
                  {formatNumber(source.sourceRows)}-row company-based sample
                </small>
              </span>
            </div>
            <div className="data-footer-meta">
              <a href={source.url} target="_blank" rel="noreferrer">
                Dataset source <Icon name="arrow" size={13} />
              </a>
              <span>{source.license}</span>
              <span className="scope-tag">Inclusive IT scope</span>
            </div>
          </section>

          <p className="data-scope-note">
            <strong>IT scope:</strong> {dashboardData.notes.itScope}
          </p>

          <footer className="page-footer">
            <span>Market analysis, not a hiring guarantee.</span>
            <span>Salary in annualized USD · source: Fliar Research</span>
          </footer>
        </div>
      </main>
    </div>
  );
}
