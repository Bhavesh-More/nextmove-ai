"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/State";
import { useQuery } from "@/hooks/useQuery";
import { evaluationsApi } from "@/services";

type Metrics = Record<string, number>;
type Report = {
  config: { ks: number[] };
  dataset: { version: string; personas: number; jobs: number; judged_pairs: number; human_reviewed_pairs: number; labelling: string };
  retrieval: Record<string, Metrics>;
  latency_ms: Record<string, { p50: number; p95: number }>;
  explanation: Record<string, number>;
  fairness: { passed?: boolean; variants_tested?: number; max_score_delta?: number; rank_changes?: number; disclaimer?: string; status?: string };
  memory: { accuracy: number; scenarios: number };
  tool_layer: { success_rate: number; calls: number };
  agent: { status: string; reason?: string; tool_selection_accuracy?: number; task_completion_rate?: number; tool_execution_success_rate?: number | null };
  system: { error_rate: number; llm_total_tokens: number; estimated_llm_cost_usd: number | null };
};

const f3 = (n: number | undefined | null) => (n == null ? "–" : n.toFixed(3));
const pct = (n: number | undefined | null) => (n == null ? "–" : `${(n * 100).toFixed(1)}%`);

function Stat({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div>
      <p className="text-caption">{label}</p>
      <p className="text-[24px] font-bold">{value}</p>
      {note && <p className="text-[12px]">{note}</p>}
    </div>
  );
}

export function EvaluationsDashboard() {
  const runs = useQuery(() => evaluationsApi.list(), []);
  const [selected, setSelected] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState<string | null>(null);

  const items = runs.data?.items ?? [];
  const activeId = selected ?? items[0]?.id ?? null;
  const detail = useQuery(() => (activeId ? evaluationsApi.get(activeId) : Promise.resolve(null)), [activeId]);

  const pending = items.some((r) => r.status === "queued" || r.status === "running");
  useEffect(() => {
    if (!pending) return;
    const t = setInterval(() => { void runs.refetch(); void detail.refetch(); }, 4000);
    return () => clearInterval(t);
  }, [pending, runs, detail]);

  async function start() {
    setStarting(true);
    setStartError(null);
    try {
      const run = await evaluationsApi.run({});
      setSelected(run.id);
      await runs.refetch();
    } catch (e) {
      setStartError(e instanceof Error ? e.message : "Could not start a run");
    } finally {
      setStarting(false);
    }
  }

  if (runs.loading && !runs.data) return <LoadingState label="Loading evaluations" />;
  if (runs.error) return <ErrorState error={runs.error} onRetry={runs.refetch} />;

  const run = detail.data;
  const report = run?.report as unknown as Report | null | undefined;
  const methods = [...new Set(items.flatMap((r) => Object.keys(r.summary ?? {})))].sort();

  return (
    <div className="flex flex-col gap-10">
      <div className="flex flex-wrap items-center gap-4">
        <Button onClick={start} loading={starting}>Run evaluation</Button>
        <p className="text-caption">Offline run: retrieval, explanations, fairness regression, preference memory, tool layer. No LLM credits are used.</p>
      </div>
      {startError && <p role="alert" className="text-body-sm text-terracotta">{startError}</p>}

      {items.length === 0 && <EmptyState title="No evaluation runs yet" hint="Start a run to measure retrieval quality and explanation grounding on the benchmark." />}

      {items.length > 0 && (
        <section aria-labelledby="runs">
          <h2 id="runs" className="text-[24px] font-bold">Runs</h2>
          <table aria-label="Evaluation runs" className="mt-3 w-full text-left text-body-sm">
            <thead><tr className="border-b border-forest-ink/40"><th className="py-2">Run</th><th>Status</th><th>Created</th>{methods.map((m) => <th key={m}>{m} nDCG@10</th>)}</tr></thead>
            <tbody>
              {items.map((r) => (
                <tr key={r.id} className={`border-b border-pencil-gray ${r.id === activeId ? "bg-sticky-note-mint" : ""}`}>
                  <td className="py-2"><button type="button" className="underline" onClick={() => setSelected(r.id)}>{r.id.slice(0, 8)}</button></td>
                  <td>{r.status}</td>
                  <td>{new Date(r.created_at).toLocaleString()}</td>
                  {methods.map((m) => <td key={m}>{r.summary?.[m]?.["ndcg@10"] != null ? f3(r.summary[m]["ndcg@10"]) : "–"}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      {run && run.status === "failed" && <ErrorState error={new Error(run.error ?? "Evaluation failed")} /> && (
        <p role="alert" className="rounded-cards border border-terracotta p-4 text-body-sm text-terracotta">{run.error ?? "Evaluation failed"}</p>
      )}
      {run && (run.status === "queued" || run.status === "running") && (
        <p role="status" className="text-body-sm">This run is waiting to finish. Results appear here automatically.</p>
      )}

      {report && (
        <>
          <Card tone="yellow">
            <h2 className="text-[20px] font-bold">About this benchmark</h2>
            <p className="mt-1 text-body-sm">
              {report.dataset.version}: {report.dataset.personas} synthetic personas × {report.dataset.jobs} demo jobs = {report.dataset.judged_pairs.toLocaleString("en-US")} judged pairs.
              Labels are {report.dataset.labelling}. Human-reviewed pairs: {report.dataset.human_reviewed_pairs}.
            </p>
          </Card>

          <section aria-labelledby="methods">
            <h2 id="methods" className="text-[24px] font-bold">Ranking methods</h2>
            <table aria-label="Ranking methods" className="mt-3 w-full text-left text-body-sm">
              <thead><tr className="border-b border-forest-ink/40"><th className="py-2">Method</th>{report.config.ks.map((k) => <th key={`p${k}`}>P@{k}</th>)}{report.config.ks.map((k) => <th key={`n${k}`}>nDCG@{k}</th>)}<th>MRR</th><th>p50 ms</th><th>p95 ms</th></tr></thead>
              <tbody>
                {Object.entries(report.retrieval).map(([m, v]) => (
                  <tr key={m} className="border-b border-pencil-gray">
                    <th scope="row" className="py-2 font-semibold">{m}</th>
                    {report.config.ks.map((k) => <td key={`p${k}`}>{f3(v[`precision@${k}`])}</td>)}
                    {report.config.ks.map((k) => <td key={`n${k}`}>{f3(v[`ndcg@${k}`])}</td>)}
                    <td>{f3(v.mrr)}</td>
                    <td>{report.latency_ms[m]?.p50.toFixed(1)}</td>
                    <td>{report.latency_ms[m]?.p95.toFixed(1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-2 text-[12px]">The recommender ranks using persona skills drawn from the same pools that generated the jobs, so its advantage is optimistic.</p>
          </section>

          <div className="grid gap-4 md:grid-cols-2">
            <Card tone="plain">
              <h2 className="text-[20px] font-bold">Explanations</h2>
              <div className="mt-3 grid grid-cols-3 gap-3">
                <Stat label="Evidence coverage" value={pct(report.explanation.evidence_coverage)} />
                <Stat label="Unsupported claims" value={pct(report.explanation.unsupported_claim_rate)} />
                <Stat label="Valid structure" value={pct(report.explanation.structured_output_validity)} />
              </div>
              <p className="mt-2 text-[12px]">Measures our template explanations ({report.explanation.lines_checked} lines), not LLM prose.</p>
            </Card>
            <Card tone="plain">
              <h2 className="text-[20px] font-bold">Fairness regression</h2>
              <div className="mt-3 grid grid-cols-3 gap-3">
                <Stat label="Result" value={report.fairness.passed ? "Passed" : report.fairness.status ?? "Failed"} />
                <Stat label="Variants" value={String(report.fairness.variants_tested ?? "–")} />
                <Stat label="Max score delta" value={String(report.fairness.max_score_delta ?? "–")} />
              </div>
              <p className="mt-2 text-[12px]">{report.fairness.disclaimer}</p>
            </Card>
            <Card tone="plain">
              <h2 className="text-[20px] font-bold">Agent & memory</h2>
              <div className="mt-3 grid grid-cols-3 gap-3">
                <Stat label="Memory accuracy" value={pct(report.memory.accuracy)} note={`${report.memory.scenarios} scenarios`} />
                <Stat label="Tool layer success" value={pct(report.tool_layer.success_rate)} note={`${report.tool_layer.calls} calls`} />
                <Stat label="Tool selection" value={report.agent.status === "completed" ? pct(report.agent.tool_selection_accuracy) : "Not run"} />
              </div>
              {report.agent.status !== "completed" && <p className="mt-2 text-[12px]">Agent evaluation: {report.agent.status} — {report.agent.reason}</p>}
            </Card>
            <Card tone="plain">
              <h2 className="text-[20px] font-bold">System</h2>
              <div className="mt-3 grid grid-cols-3 gap-3">
                <Stat label="Error rate" value={pct(report.system.error_rate)} />
                <Stat label="LLM tokens" value={String(report.system.llm_total_tokens)} />
                <Stat label="Est. LLM cost" value={report.system.estimated_llm_cost_usd == null ? "n/a" : `$${report.system.estimated_llm_cost_usd.toFixed(4)}`} />
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
