import { apiFetch } from "@/lib/api";
import type {
  DraftOut, JobDetail, JobListResponse, MatchOut, PreferencesResponse, ProfileIn, ProfileOut,
  RecommendationPage, ResumeFit, ResumeList, ResumeOut, RunBrief, RunDetail, SavedList, ThreadDetail, ThreadOut, TurnOut,
} from "@/types/api";

export interface JobQuery {
  q?: string;
  location?: string;
  employment_type?: string[];
  work_mode?: string[];
  sort?: "relevance" | "newest";
  demo?: boolean;
  page?: number;
  page_size?: number;
}

export const jobsApi = {
  list: (query: JobQuery) => apiFetch<JobListResponse>("/api/v1/jobs", { query: query as never }),
  get: (id: string) => apiFetch<JobDetail>(`/api/v1/jobs/${id}`),
  match: (id: string) => apiFetch<MatchOut>(`/api/v1/jobs/${id}/match`),
  save: (id: string) => apiFetch(`/api/v1/jobs/${id}/save`, { method: "POST" }),
  resumeFit: (id: string, resumeId?: string) =>
    apiFetch<ResumeFit>(`/api/v1/jobs/${id}/resume-fit`, { query: resumeId ? { resume_id: resumeId } : undefined }),
};

export const savedApi = {
  list: () => apiFetch<SavedList>("/api/v1/saved-jobs"),
  remove: (id: string) => apiFetch<void>(`/api/v1/saved-jobs/${id}`, { method: "DELETE" }),
  setStatus: (id: string, status: string) => apiFetch(`/api/v1/saved-jobs/${id}`, { method: "PATCH", body: { status } }),
};

export const recommendationsApi = {
  list: (page_size = 5) => apiFetch<RecommendationPage>("/api/v1/recommendations", { query: { page_size } }),
};

export const profileApi = {
  get: () => apiFetch<ProfileOut>("/api/v1/profile"),
  put: (body: ProfileIn) => apiFetch<ProfileOut>("/api/v1/profile", { method: "PUT", body }),
};

export const preferencesApi = {
  get: () => apiFetch<PreferencesResponse>("/api/v1/preferences"),
  put: (preferences: { key: string; value: unknown }[]) =>
    apiFetch<{ results: { key: string; applied: boolean; reason?: string | null }[] }>("/api/v1/preferences", {
      method: "PUT",
      body: { preferences },
    }),
};

export const resumesApi = {
  list: () => apiFetch<ResumeList>("/api/v1/resumes"),
  get: (id: string) => apiFetch<ResumeOut>(`/api/v1/resumes/${id}`),
  upload: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiFetch<ResumeOut>("/api/v1/resumes", { method: "POST", body: fd });
  },
  tailor: (resumeId: string, jobId: string) =>
    apiFetch<DraftOut>(`/api/v1/resumes/${resumeId}/tailor`, { method: "POST", body: { job_id: jobId } }),
};

export const draftsApi = {
  get: (id: string) => apiFetch<DraftOut>(`/api/v1/drafts/${id}`),
  decide: (draftId: string, changeId: string, decision: "accepted" | "rejected" | "pending") =>
    apiFetch(`/api/v1/drafts/${draftId}/changes/${changeId}`, { method: "PATCH", body: { decision } }),
};

export const exportApi = {
  draft: (id: string, format: "md" | "txt") =>
    apiFetch<string>(`/api/v1/drafts/${id}/export`, { query: { format }, as: "text" }),
};

export const agentApi = {
  threads: () => apiFetch<{ items: ThreadOut[] }>("/api/v1/agent/threads"),
  create: () => apiFetch<ThreadOut>("/api/v1/agent/threads", { method: "POST", body: {} }),
  get: (id: string) => apiFetch<ThreadDetail>(`/api/v1/agent/threads/${id}`),
  send: (id: string, content: string) =>
    apiFetch<TurnOut>(`/api/v1/agent/threads/${id}/messages`, { method: "POST", body: { content } }),
};

export const evaluationsApi = {
  list: () => apiFetch<{ items: RunBrief[] }>("/api/v1/evaluations"),
  get: (id: string) => apiFetch<RunDetail>(`/api/v1/evaluations/${id}`),
  run: (body: { methods?: string[]; ks?: number[] }) => apiFetch<RunBrief>("/api/v1/evaluations/run", { method: "POST", body }),
};
