import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { makeSnapshot, parseRepo } from "../site/js/github.js";
import { UI } from "../site/js/i18n.js";
import { crc32, zip } from "../site/js/zip.js";

test("repository names and addresses", () => {
  for (const value of ["a/b", "https://github.com/a/b.git", "github.com/a/b/tree/main?x#y", "git@github.com:a/b.git", " a/b/ "]) {
    assert.equal(parseRepo(value), "a/b");
  }
  for (const value of ["", "a", "a/b/c", "https://example.com/a/b", "a/..", "a b/c"]) {
    assert.throws(() => parseRepo(value), { code: "bad_repo" });
  }
});

test("the snapshot matches the Python one", () => {
  const raw = JSON.parse(readFileSync(new URL("raw.json", import.meta.url), "utf8"));
  assert.deepEqual(makeSnapshot(raw.repo, raw.readme, raw.got, new Date(raw.now)), raw.expect);
});

test("the zip opens with another program", () => {
  assert.equal(crc32(new TextEncoder().encode("123456789")), 0xcbf43926);
  const files = { "kit/README.md": "# Título ✓\n", "kit/posts/01-é.md": "", "kit/launch.ics": "A\r\nB\r\n" };
  const path = join(mkdtempSync(join(tmpdir(), "herald-")), "kit.zip");
  writeFileSync(path, zip(files));
  const script =
    "import json,sys,zipfile\nz=zipfile.ZipFile(sys.argv[1])\nassert z.testzip() is None\n" +
    "sys.stdout.buffer.write(json.dumps({n:z.read(n).decode() for n in z.namelist()}).encode())";
  assert.deepEqual(JSON.parse(execFileSync("python3", ["-c", script, path])), files);
});

test("both languages have the same texts", () => {
  const keys = (node, path = "") =>
    Object.entries(node).flatMap(([k, v]) => (typeof v === "string" ? [path + k] : keys(v, `${path}${k}.`)));
  assert.deepEqual(keys(UI.en), keys(UI.es));
});
