"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { SelectField, TextField } from "@/components/ui/Field";
import { ErrorState, LoadingState } from "@/components/ui/State";
import { useQuery } from "@/hooks/useQuery";
import { preferencesApi, profileApi } from "@/services";
import type { ProfileIn, ProfileOut } from "@/types/api";

const LEVELS: [string, string][] = [["", "Not set"], ["intern", "Intern"], ["entry", "Entry"], ["junior", "Junior"], ["mid", "Mid"], ["senior", "Senior"], ["lead", "Lead"]];
const MODES: [string, string][] = [["remote", "Remote"], ["hybrid", "Hybrid"], ["onsite", "On-site"]];
const split = (v: string) => v.split(",").map((s) => s.trim()).filter(Boolean);

export function ProfileEditor() {
  const profile = useQuery(() => profileApi.get(), []);
  const prefs = useQuery(() => preferencesApi.get(), []);

  if (profile.error) return <ErrorState error={profile.error} onRetry={profile.refetch} />;
  if (!profile.data || (prefs.loading && !prefs.data && !prefs.error)) return <LoadingState label="Loading your profile" />;
  return <ProfileForm loaded={profile.data} prefItems={prefs.data?.items ?? []} prefsError={prefs.error} onPrefsRetry={prefs.refetch} />;
}

type PrefItems = NonNullable<ReturnType<typeof useQuery<{ items: { key: string; value: unknown; explicit: boolean }[] }>>["data"]>["items"];

function ProfileForm({ loaded, prefItems, prefsError, onPrefsRetry }: { loaded: ProfileOut; prefItems: PrefItems; prefsError: Error | null; onPrefsRetry: () => Promise<void> }) {
  const get = (k: string) => prefItems.find((i) => i.key === k)?.value;
  const [f, setF] = useState({
    headline: loaded.headline ?? "", location: loaded.location ?? "", level: loaded.experience_level ?? "",
    interests: loaded.career_interests.join(", "), skills: loaded.skills.map((s) => s.name).join(", "),
  });
  const [profileMsg, setProfileMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [saving, setSaving] = useState(false);

  const [modes, setModes] = useState<string[]>((get("work_modes") as string[] | undefined) ?? []);
  const [salary, setSalary] = useState(get("salary_min") != null ? String(get("salary_min")) : "");
  const [locations, setLocations] = useState(((get("preferred_locations") as string[] | undefined) ?? []).join(", "));
  const [excluded, setExcluded] = useState(((get("excluded_companies") as string[] | undefined) ?? []).join(", "));
  const [prefMsgs, setPrefMsgs] = useState<string[]>([]);
  const [prefsSaving, setPrefsSaving] = useState(false);

  async function saveProfile(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setProfileMsg(null);
    const body: ProfileIn = {
      headline: f.headline || null, summary: loaded.summary, location: f.location || null,
      experience_level: (f.level || null) as ProfileIn["experience_level"],
      career_interests: split(f.interests), skills: split(f.skills).map((name) => ({ name })),
      experience: loaded.experience, education: loaded.education, certifications: loaded.certifications, projects: loaded.projects,
    };
    try {
      await profileApi.put(body);
      setProfileMsg({ ok: true, text: "Profile saved" });
    } catch (err) {
      setProfileMsg({ ok: false, text: err instanceof Error ? err.message : "Could not save" });
    } finally {
      setSaving(false);
    }
  }

  async function savePrefs(e: React.FormEvent) {
    e.preventDefault();
    setPrefsSaving(true);
    setPrefMsgs([]);
    const items: { key: string; value: unknown }[] = [{ key: "work_modes", value: MODES.map(([m]) => m).filter((m) => modes.includes(m)) }];
    if (salary.trim()) items.push({ key: "salary_min", value: Number(salary) });
    if (split(locations).length) items.push({ key: "preferred_locations", value: split(locations) });
    if (split(excluded).length) items.push({ key: "excluded_companies", value: split(excluded) });
    try {
      const res = await preferencesApi.put(items);
      const failed = res.results.filter((r) => !r.applied).map((r) => `${r.key}: ${r.reason ?? "not applied"}`);
      setPrefMsgs(failed.length ? failed : ["Preferences saved"]);
    } catch (err) {
      setPrefMsgs([err instanceof Error ? err.message : "Could not save preferences"]);
    } finally {
      setPrefsSaving(false);
    }
  }

  const inferred = prefItems.filter((i) => !i.explicit);

  return (
    <div className="grid gap-10 lg:grid-cols-2">
      <form onSubmit={saveProfile} className="flex flex-col gap-4">
        <h2 className="text-[24px] font-bold">About you</h2>
        <TextField label="Headline" value={f.headline} onChange={(e) => setF({ ...f, headline: e.target.value })} />
        <TextField label="Location" value={f.location} onChange={(e) => setF({ ...f, location: e.target.value })} />
        <SelectField label="Experience level" options={LEVELS} value={f.level} onChange={(e) => setF({ ...f, level: e.target.value })} />
        <TextField label="Career interests" hint="Comma separated" value={f.interests} onChange={(e) => setF({ ...f, interests: e.target.value })} />
        <TextField label="Skills" hint="Comma separated. Only list skills you can back up." value={f.skills} onChange={(e) => setF({ ...f, skills: e.target.value })} />
        <div className="flex items-center gap-4">
          <Button type="submit" loading={saving}>Save profile</Button>
          {profileMsg && <p role={profileMsg.ok ? "status" : "alert"} className={profileMsg.ok ? "text-body-sm" : "text-body-sm text-terracotta"}>{profileMsg.text}</p>}
        </div>

        <h3 className="mt-4 text-[20px] font-bold">From your resume</h3>
        <ul className="flex flex-col gap-2 text-body-sm">
          {loaded.experience.map((e, i) => <li key={i}><strong>{e.title}</strong> · {e.company} {e.dates ? `(${e.dates})` : ""}</li>)}
          {loaded.education.map((e, i) => <li key={`e${i}`}>{e.degree} · {e.institution}</li>)}
          {!loaded.experience.length && !loaded.education.length && <li>Nothing yet. Upload a resume to fill this in automatically.</li>}
        </ul>
      </form>

      <form onSubmit={savePrefs} className="flex flex-col gap-4">
        <Card tone="teal" className="flex flex-col gap-4">
          <h2 className="text-[24px] font-bold">Career preferences</h2>
          {prefsError && <ErrorState error={prefsError} onRetry={onPrefsRetry} />}
          <fieldset className="flex flex-wrap gap-4">
            <legend className="mb-1 text-caption font-medium">Work arrangement</legend>
            {MODES.map(([value, label]) => (
              <label key={value} className="flex items-center gap-2 text-body-sm">
                <input type="checkbox" checked={modes.includes(value)} onChange={(e) => setModes((m) => (e.target.checked ? [...m, value] : m.filter((x) => x !== value)))} />
                {label}
              </label>
            ))}
          </fieldset>
          <TextField label="Minimum salary" type="number" min={0} value={salary} onChange={(e) => setSalary(e.target.value)} />
          <TextField label="Preferred locations" hint="Comma separated" value={locations} onChange={(e) => setLocations(e.target.value)} />
          <TextField label="Excluded companies" hint="Dealbreakers: these never appear as recommendations" value={excluded} onChange={(e) => setExcluded(e.target.value)} />
          {inferred.length > 0 && (
            <p className="text-[12px]">
              Inferred by the agent (not confirmed by you): {inferred.map((i) => i.key).join(", ")}. Saving this form confirms what you see here.
            </p>
          )}
          <Button type="submit" variant="pastel" tone="mint" loading={prefsSaving}>Save preferences</Button>
          {prefMsgs.length > 0 && (
            <ul role="status" className="text-body-sm">{prefMsgs.map((m) => <li key={m}>{m}</li>)}</ul>
          )}
        </Card>
      </form>
    </div>
  );
}
