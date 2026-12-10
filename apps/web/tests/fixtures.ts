import type { JobListItem, MatchOut } from "@/types/api";

export function job(over: Partial<JobListItem> = {}): JobListItem {
  return {
    id: "11111111-1111-1111-1111-111111111111", external_id: "demo-001", title: "Backend Engineer",
    company: "Northwind Demo Labs", location_raw: "Pune, India", city: "Pune", country: "India", work_mode: "hybrid",
    employment_type: "full_time", seniority: null, experience_min_years: 0, experience_max_years: 2,
    salary_min: null, salary_max: null, salary_currency: null, required_skills: ["python", "fastapi"],
    preferred_skills: ["kafka"], url: "https://demo.nextmove.invalid/jobs/demo-001", posted_at: null,
    first_seen_at: "2026-01-01T00:00:00Z", is_demo: true, status: "active",
    snippet: "At Northwind you will build the APIs behind the product.", score: 0.03, keyword_rank: 1, vector_rank: 2,
    match_score: 82, excluded: false, ...over,
  } as JobListItem;
}

export function page(items: JobListItem[], total = items.length, pageNo = 1) {
  return { items, total, page: pageNo, page_size: 10, mode: "hybrid", latency_ms: 12 };
}

export function match(over: Partial<MatchOut> = {}): MatchOut {
  return {
    job_id: "11111111-1111-1111-1111-111111111111", overall_score: 82, skills_score: 90, experience_score: 80,
    preference_score: 70, seniority_score: 100, role_score: 100, location_score: 70, work_mode_score: 70, salary_score: 70,
    matched_skills: ["python"], missing_skills: ["fastapi"], unverified_skills: ["docker"],
    strengths: [{ text: "Has required skill: python", evidence: "profile.skills + job.required_skills: python" }],
    gaps: [{ text: "Required skill not found on profile: fastapi", evidence: "job.required_skills: fastapi" }],
    uncertainties: [{ text: "docker is mentioned in your resume text but not listed as a skill", evidence: "resume/profile text mentions: docker" }],
    excluded: false, exclusion_reasons: [],
    explanation: [
      { kind: "confirmed", text: "Confirmed matching skills: python", evidence: ["profile.skills + job.required_skills: python"] },
      { kind: "unverified", text: "docker appears in your resume text but is not a confirmed skill", evidence: ["resume/profile text mentions: docker"] },
      { kind: "missing", text: "Missing required skill: fastapi", evidence: ["job.required_skills: fastapi"] },
    ],
    ...over,
  } as MatchOut;
}

export const profile = {
  headline: "Aspiring backend engineer", summary: null, location: "Pune", experience_level: "junior",
  career_interests: ["backend", "ml"], skills: [{ name: "Python", source: "user" }, { name: "SQL", source: "resume" }],
  experience: [{ company: "Acme Labs", title: "Backend Intern", dates: "Jun 2024 - Aug 2024", description: "Built APIs" }],
  education: [{ institution: "Pune University", degree: "B.Tech", dates: "2021 - 2025" }], certifications: ["AWS CP"], projects: ["Job Tracker"],
};

export const prefs = {
  items: [
    { key: "work_modes", value: ["remote"], explicit: true, source: "ui", confidence: null, created_at: "x", updated_at: "x" },
    { key: "salary_min", value: 900000, explicit: false, source: "agent", confidence: 0.6, created_at: "x", updated_at: "x" },
  ],
};

export const resume = (over = {}) => ({ id: "r1", filename: "cv.pdf", status: "parsed", error: null, size_bytes: 20480, fact_count: 12, created_at: "2026-01-01T00:00:00Z", ...over });

export const draft = (over = {}) => ({
  id: "d1", resume_id: "r1", job_id: "j1", llm_used: true, matched_skills: ["python", "fastapi"], missing_skills: ["kubernetes"],
  unverified_skills: ["postgresql"], rejected_claims: [{ source_index: 1, suggested_text: "x by 45%", violations: [{ kind: "number", detail: "number not present in the original: 45" }] }],
  notes: ["Skills below are not evidenced in your resume. Only add them if you genuinely have them."],
  changes: [
    { id: "c1", position: 0, section: "experience", context: "Backend Intern at Acme Labs", original_text: "Built REST endpoints with FastAPI and PostgreSQL",
      suggested_text: "Developed REST endpoints using FastAPI and PostgreSQL", evidence: { source: "resume.experience: Backend Intern at Acme Labs", original: "Built REST endpoints with FastAPI and PostgreSQL", supported_skills: ["fastapi", "postgresql"] }, decision: "pending" },
  ],
  created_at: "2026-01-01T00:00:00Z", ...over,
});

export const fit = (over = {}) => ({
  job_id: "j1", resume_id: "r1", fit_score: 58,
  outlook: { band: "fair", label: "Partial fit", summary: "Some core requirements are missing.", caveat: "This is a transparent rubric, not a prediction." },
  components: [
    { key: "required", label: "Required skills", score: 50, weight: 0.5, detail: "1 of 2 backed by a bullet." },
    { key: "experience", label: "Experience level", score: 40, weight: 0.5, detail: "Posting wants 3+ years; your resume shows about 0.2 years." },
  ],
  requirements: [
    { skill: "python", required: true, status: "evidenced", resume_evidence: ["Built REST APIs in Python"], posting_evidence: "Python and FastAPI experience" },
    { skill: "kubernetes", required: true, status: "missing", resume_evidence: [], posting_evidence: "Kubernetes knowledge" },
    { skill: "docker", required: false, status: "listed", resume_evidence: ["Docker"], posting_evidence: null },
  ],
  strengths: ["python: required, and shown in your resume."],
  shortcomings: ["kubernetes: required by the posting but absent from your resume."],
  recommendations: [
    { priority: "high", action: "If you have used kubernetes, add it to Skills and to a bullet.", why: "Screens check required skills first.", evidence: ["Posting: Kubernetes knowledge"] },
    { priority: "low", action: "Echo the role's wording.", why: "Automated screens match on the title.", evidence: [] },
  ],
  resume_years_estimate: 0.2, job_years_required: 3,
  ...over,
});
