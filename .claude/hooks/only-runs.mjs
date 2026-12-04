// @purpose PreToolUse hook for the researcher subagent: it may write only new run files under runs/ (and notes under research/).
// @why     The researcher reads untrusted web pages. Limiting where it can write keeps a misled run from touching code,
//          hooks, settings or other data. Exit 2 refuses the write and says why.
const input = JSON.parse(await new Promise((ok) => { let s = ""; process.stdin.on("data", (d) => { s += d; }).on("end", () => ok(s)); }));
const file = String(input.tool_input?.file_path ?? "").replace(/\\/g, "/");
const root = String(process.env.CLAUDE_PROJECT_DIR ?? input.cwd ?? "").replace(/\\/g, "/").replace(/\/+$/, "");
const rel = file.startsWith(root + "/") ? file.slice(root.length + 1) : file;
if (!/^(runs\/\d{4}\/[^/]+\.json|research\/notes\/[^/]+\.md)$/.test(rel)) {
  console.error(`The researcher writes only run files (runs/<year>/<name>.json) or notes (research/notes/*.md), not ${rel}.`);
  process.exit(2);
}
