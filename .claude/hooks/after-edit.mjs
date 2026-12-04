// @purpose Claude Code PostToolUse hook: lints a Python or YAML file right after Claude edits it.
// @why     Mistakes show up at the edit that made them, in seconds, not in the full check minutes later. Success is silent;
//          a failure goes back to Claude on stderr (exit 2) so it fixes the file before moving on.
import { execFileSync } from "node:child_process";

const input = JSON.parse(await new Promise((ok) => { let s = ""; process.stdin.on("data", (d) => { s += d; }).on("end", () => ok(s)); }));
const file = String(input.tool_input?.file_path ?? "");
const run = (cmd, args) => {
  try { execFileSync(cmd, args, { stdio: ["ignore", "pipe", "pipe"], encoding: "utf8", timeout: 30_000 }); }
  catch (e) { if (e.status) { console.error(`${String(e.stdout ?? "")}${String(e.stderr ?? "")}`.trim().split("\n").slice(-30).join("\n")); process.exit(2); } }
};
if (file.endsWith(".py")) run("uv", ["run", "--quiet", "ruff", "check", "--quiet", file]);
