"use client";

import { useEffect, useState } from "react";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/State";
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
    <div className="flex flex-col gap-8">
      <Card tone="blush" className="flex flex-col gap-3">
        <label htmlFor="resume-file" className="text-[20px] font-bold">Upload a PDF resume</label>
        <p className="text-body-sm">We extract your skills, experience and education so recommendations and tailoring use your real background. Max {MAX_MB} MB.</p>
        <input id="resume-file" type="file" accept="application/pdf,.pdf" disabled={uploading} onChange={onFile} className="text-body-sm" />
        {uploading && <p role="status" className="text-caption">Uploading…</p>}
        {uploadError && <p role="alert" className="text-body-sm font-semibold text-terracotta">{uploadError}</p>}
      </Card>

      {loading && !data && <LoadingState label="Loading resumes" />}
      {error && <ErrorState error={error} onRetry={refetch} />}
      {data && data.items.length === 0 && <EmptyState title="No resumes yet" hint="Upload a PDF above to get started." />}
      {data && data.items.length > 0 && (
        <ul className="flex flex-col gap-3">
          {data.items.map((r) => {
            const [label, tone] = STATUS[r.status] ?? [r.status, "yellow" as const];
            return (
              <li key={r.id} className="rounded-cards border border-forest-ink/80 p-4">
                <div className="flex flex-wrap items-center gap-3">
                  <span className="font-semibold">{r.filename}</span>
                  <Tag tone={tone}>{label}</Tag>
                  <span className="text-caption">{Math.round(r.size_bytes / 1024)} KB{r.status === "parsed" ? ` · ${r.fact_count} facts extracted` : ""}</span>
                </div>
                {r.error && <p className="mt-2 text-body-sm text-terracotta">{r.error}</p>}
              </li>
            );
          })}
        </ul>
      )}
      <p className="text-caption">To tailor a resume, open any job and choose <strong>Tailor my resume</strong>.</p>
    </div>
  );
}
