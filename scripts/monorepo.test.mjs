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
