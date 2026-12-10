import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { execSync } from "node:child_process";

const read = (p) => JSON.parse(readFileSync(p, "utf8"));

test("workspace files exist", () => {
  for (const f of ["package.json", "pnpm-workspace.yaml", "turbo.json", ".env.example", ".gitignore"]) {
    assert.ok(existsSync(f), `${f} missing`);
  }
});

test("root scripts cover every task through turbo", () => {
  const { scripts } = read("package.json");
  for (const s of ["dev", "build", "lint", "test", "typecheck"]) {
    assert.match(scripts[s], /turbo run/, `root script ${s} must use turbo`);
  }
});

test("every app exposes dev/build/lint/test/typecheck scripts", () => {
  for (const app of ["web", "mobile", "api"]) {
    const { scripts, name } = read(`apps/${app}/package.json`);
    assert.equal(name, `@nextmove/${app}`);
    for (const s of ["lint", "test", "typecheck"]) {
      assert.ok(scripts[s], `apps/${app} missing script ${s}`);
    }
  }
});

test("turbo defines all pipeline tasks", () => {
  const { tasks } = read("turbo.json");
  for (const t of ["dev", "build", "lint", "test", "typecheck"]) assert.ok(tasks[t], `turbo task ${t}`);
});

test(".env is git-ignored and .env.example has Groq placeholders only", () => {
  const ignored = execSync("git check-ignore .env").toString().trim();
  assert.equal(ignored, ".env");
  const ex = readFileSync(".env.example", "utf8");
  assert.match(ex, /^GROQ_API_KEY=$/m);
  assert.match(ex, /^GROQ_BASE_URL=https:\/\/api\.groq\.com\/openai\/v1$/m);
  assert.match(ex, /^GROQ_MODEL=openai\/gpt-oss-120b$/m);
});

test("no GROQ key reachable from public web env", () => {
  const ex = readFileSync(".env.example", "utf8");
  assert.doesNotMatch(ex, /NEXT_PUBLIC_.*GROQ/);
});

test("root exposes per-app dev scripts that run through turbo with the right filters", () => {
  const { scripts } = read("package.json");
  const expectFilter = {
    "dev:web": "--filter=@nextmove/web",
    "dev:api": "--filter=@nextmove/api",
    "dev:mobile": "--filter=@nextmove/mobile",
    "dev:worker": "--filter=@nextmove/api",
  };
  for (const [name, filter] of Object.entries(expectFilter)) {
    assert.ok(scripts[name], `missing script ${name}`);
    assert.match(scripts[name], /turbo run/, `${name} must use turbo`);
    assert.ok(scripts[name].includes(filter), `${name} must filter ${filter}`);
  }
  assert.match(scripts["dev"], /web/);
  assert.match(scripts["dev"], /api/);
  assert.doesNotMatch(scripts["dev"], /mobile/, "plain `dev` must not need a phone/emulator");
});

test("dev tasks depend on the infrastructure root task so one command starts everything", () => {
  const { tasks } = read("turbo.json");
  assert.ok(tasks["//#infra:up"], "root task //#infra:up missing");
  for (const t of ["dev", "worker"]) {
    assert.ok(tasks[t].dependsOn?.includes("//#infra:up"), `${t} must depend on //#infra:up`);
    assert.equal(tasks[t].persistent, true);
  }
  const { scripts } = read("package.json");
  assert.match(scripts["infra:up"], /docker compose up/);
  assert.match(scripts["infra:down"], /docker compose down/);
});

test("api exposes worker, beat, migrate and seed scripts; web and mobile dev honour env defaults", () => {
  const api = read("apps/api/package.json").scripts;
  assert.match(api.worker, /celery .*worker/);
  assert.match(api.beat, /celery .*beat/);
  assert.match(api.migrate, /alembic upgrade head/);
  assert.match(api.seed, /ingest_demo_jobs/);
  assert.match(api.dev, /API_PORT/);
  const web = read("apps/web/package.json").scripts;
  assert.match(web.dev, /NEXT_PUBLIC_API_URL/);
  assert.match(web.dev, /WEB_PORT/);
  const mobile = read("apps/mobile/package.json").scripts;
  assert.match(mobile.dev, /DEMO_AUTH/);
});

test("root has setup and per-app test shortcuts", () => {
  const { scripts } = read("package.json");
  for (const s of ["setup", "test:web", "test:api", "test:mobile", "e2e", "migrate", "seed"]) {
    assert.ok(scripts[s], `missing ${s}`);
  }
});
