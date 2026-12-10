"use client";

import { useCallback, useEffect, useState } from "react";
import { jobsApi, savedApi } from "@/services";

/** Tracks which jobs are saved and toggles them through the API (optimistic only after the server confirms). */
export function useSavedJobs() {
  const [saved, setSaved] = useState<Set<string>>(new Set());
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    savedApi
      .list()
      .then((r) => alive && setSaved(new Set(r.items.map((i) => i.job_id))))
      .catch(() => undefined); // saved state is a convenience; the page still works without it
    return () => { alive = false; };
  }, []);

  const toggle = useCallback(async (id: string, isSaved: boolean) => {
    setBusy(id);
    setError(null);
    try {
      if (isSaved) await savedApi.remove(id);
      else await jobsApi.save(id);
      setSaved((prev) => {
        const next = new Set(prev);
        if (isSaved) next.delete(id);
        else next.add(id);
        return next;
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not update saved jobs");
    } finally {
      setBusy(null);
    }
  }, []);

  return { saved, busy, error, toggle };
}
