// The JavaScript engine must build exactly the same launch kits as the Python one.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { analyze, buildFiles, useKnowledge } from "../site/js/engine.js";

const read = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url), "utf8"));
const fixtures = Object.fromEntries(
  readdirSync(new URL("fixtures", import.meta.url)).map((f) => [f.replace(".json", ""), read(`fixtures/${f}`)]),
);
const golden = read("golden.json");
useKnowledge(read("../site/data/knowledge.json"));

const digest = (value) =>
  createHash("sha256")
    .update(typeof value === "string" ? value : JSON.stringify(value))
    .digest("hex")
    .slice(0, 16);

function applyPatch(snapshot, patch) {
  const { repo, ...rest } = patch;
  return { ...snapshot, ...rest, repo: { ...snapshot.repo, ...repo } };
}

golden.forEach((item, index) => {
  test(`case ${index}: ${item.fixture} (${item.lang})`, () => {
    const result = analyze(applyPatch(fixtures[item.fixture], item.patch), item.profile, item.lang);
    const files = buildFiles(result, item.lang);
    const picks = Object.fromEntries(
      Object.entries(result.picks).map(([group, hits]) => [group, hits.map((h) => `${h.id}:${h.score}`)]),
    );
    assert.deepEqual(picks, item.expect.picks);
    assert.equal(result.audit.score, item.expect.audit);
    assert.equal(digest(result.facts), item.expect.facts, "facts");
    if (typeof item.expect.files === "string") assert.equal(digest(files), item.expect.files, "files");
    else {
      const hashes = Object.fromEntries(Object.entries(files).map(([path, content]) => [path, digest(content)]));
      assert.deepEqual(hashes, item.expect.files);
    }
  });
});
