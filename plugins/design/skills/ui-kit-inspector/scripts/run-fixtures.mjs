// Shared by the --fixtures mode of check-jig.mjs and check-token-inventory.mjs: runs defect cases built from an example.
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { CannotCheck } from "./browser.mjs";

export function readCases(file) {
  try {
    return JSON.parse(readFileSync(file, "utf8"));
  } catch (error) {
    throw new CannotCheck(`cannot read ${file}: ${error.message}`);
  }
}

// Each case starts from a clean copy of the example; each edit must match its file exactly once. A case is as expected when
// the failing ids equal its expect list and, where it names them, each text in lines is in a printed line and none in absent is.
// A case that expects no failure must print no skip line either. check(url) returns the results of one page.
// Prints every case with its lines and returns the exit code: 1 when a case is not as expected.
export async function runCases({ title, example, page, cases, check }) {
  let bad = 0;
  for (const kase of cases) {
    const dir = mkdtempSync(path.join(tmpdir(), "inspector-fixture-"));
    try {
      cpSync(example, dir, { recursive: true });
      const faults = [];
      for (const edit of kase.edits) {
        const target = path.join(dir, edit.file);
        const text = readFileSync(target, "utf8");
        const hits = text.split(edit.from).length - 1;
        if (hits !== 1) faults.push(`edit in ${edit.file} matches ${hits} times, expected once: ${JSON.stringify(edit.from)}`);
        else writeFileSync(target, text.replace(edit.from, () => edit.to));
      }
      let lines = [];
      if (!faults.length) {
        const results = await check(pathToFileURL(path.join(dir, page)).href);
        lines = results.map((r) => `${r.status} ${r.id} ${r.detail}`);
        const failed = [...new Set(results.filter((r) => r.status === "fail").map((r) => r.id))].sort();
        const want = [...kase.expect].sort();
        if (failed.join(" ") !== want.join(" ")) faults.push(`failed [${failed.join(" ")}], expected [${want.join(" ")}]`);
        if (!want.length && results.some((r) => r.status === "skip")) faults.push("a check skipped on a case that must pass");
        for (const text of kase.lines ?? []) if (!lines.some((line) => line.includes(text))) faults.push(`no line has ${JSON.stringify(text)}`);
        for (const text of kase.absent ?? []) if (lines.some((line) => line.includes(text))) faults.push(`a line has ${JSON.stringify(text)}`);
      }
      if (faults.length) bad += 1;
      console.log(`${faults.length ? "BAD " : "ok  "} ${kase.name}: ${faults.length ? faults.join("; ") : kase.expect.length ? `fails ${kase.expect.join(" and ")} as expected` : "passes as expected"}`);
      for (const line of lines) console.log(`       ${line}`);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  }
  console.log(`${title}: ${cases.length} cases, ${bad} not as expected`);
  return bad ? 1 : 0;
}
