"use client";

import { FileText, UploadCloud } from "lucide-react";
import { useEffect, useState } from "react";
import { EmptyState, ErrorState, ListSkeleton } from "@/components/ui/State";
import { Tag } from "@/components/ui/Tag";
import { useQuery } from "@/hooks/useQuery";
import { resumesApi } from "@/services";

const MAX_MB = 10;
const STATUS: Record<string, [string, "mint" | "yellow" | "terracotta"]> = {
  parsed: ["Parsed", "mint"], pending: ["Processing…", "yellow"], processing: ["Processing…", "yellow"], failed: ["Failed", "terracotta"],
};

export function ResumeManager() {
  const { data, error, loading, refetch } = useQuery(() => resumesApi.list(), []);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const busy = data?.items.some((r) => r.status === "pending" || r.status === "processing");
  useEffect(() => {
    if (!busy) return;
    const t = setInterval(() => void refetch(), 3000);
    return () => clearInterval(t);
  }, [busy, refetch]);

  async function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setUploadError(null);
    if (!file.name.toLowerCase().endsWith(".pdf") && file.type !== "application/pdf") {
      setUploadError("Only PDF files are supported.");
      return;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      setUploadError(`Resume must be ${MAX_MB} MB or smaller.`);
      return;
    }
    setUploading(true);
    try {
      await resumesApi.upload(file);
      await refetch();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="flex max-w-3xl flex-col gap-8">
      <div className="animate-rise">
        <label
          htmlFor="resume-file"
          className="press group flex cursor-pointer flex-col items-center gap-3 rounded-[16px] border-2 border-dashed border-forest-ink/35 bg-sticky-note-blush/40 px-6 py-10 text-center transition-colors hover:border-forest-ink hover:bg-sticky-note-blush/60 focus-within:border-forest-ink"
        >
          <span className="grid size-12 place-items-center rounded-full bg-cream-paper"><UploadCloud aria-hidden="true" className="size-5" /></span>
          <span className="text-[18px] font-semibold">Upload a PDF resume</span>
          <span className="max-w-sm text-caption text-forest-ink/75">We extract your skills, experience and education so recommendations use your real background. PDF only, up to {MAX_MB} MB.</span>
          <input id="resume-file" type="file" accept="application/pdf,.pdf" disabled={uploading} onChange={onFile} className="sr-only" />
          <span className="rounded-buttons bg-forest-ink px-4 py-2 text-caption font-medium text-cream-paper">{uploading ? "Uploading…" : "Choose file"}</span>
        </label>
        {uploading && <p role="status" className="mt-3 text-caption">Uploading…</p>}
        {uploadError && <p role="alert" className="mt-3 text-body-sm font-semibold text-terracotta">{uploadError}</p>}
      </div>

      {loading && !data && <ListSkeleton rows={2} label="Loading resumes" />}
      {error && <ErrorState error={error} onRetry={refetch} />}
      {data && data.items.length === 0 && <EmptyState title="No resumes yet" hint="Upload a PDF above to get started." />}
      {data && data.items.length > 0 && (
        <ul className="flex flex-col gap-3">
          {data.items.map((r) => {
            const [label, tone] = STATUS[r.status] ?? [r.status, "yellow" as const];
            return (
              <li key={r.id} className="flex items-start gap-4 rounded-cards border border-forest-ink/15 p-4">
                <span className="grid size-11 shrink-0 place-items-center rounded-[10px] bg-whisper-gray"><FileText aria-hidden="true" className="size-5" /></span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="truncate font-semibold">{r.filename}</span>
                    <Tag tone={tone}>{label}</Tag>
                  </div>
                  <p className="mt-0.5 text-caption text-forest-ink/65">{Math.round(r.size_bytes / 1024)} KB{r.status === "parsed" ? ` · ${r.fact_count} facts extracted` : ""}</p>
                  {r.error && <p className="mt-2 text-body-sm text-terracotta">{r.error}</p>}
                </div>
              </li>
            );
          })}
        </ul>
      )}
      <p className="text-caption text-forest-ink/70">To tailor a resume, open any job and choose <strong>Tailor my resume</strong>.</p>
    </div>
  );
}
