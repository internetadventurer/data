// @purpose Claude Code Stop hook: runs the fast checks (ruff, `ia-data check`) before Claude says it is done, when files changed.
// @why     "Done" should mean the data still validates. These take about two seconds; the full `mise run check` stays the
//          push gate. Guarded by stop_hook_active so it never loops, and silent when nothing changed.
import { execFileSync } from "node:child_process";

const input = JSON.parse(await new Promise((ok) => { let s = ""; process.stdin.on("data", (d) => { s += d; }).on("end", () => ok(s)); }));
if (input.stop_hook_active) process.exit(0);
const sh = (cmd, args) => execFileSync(cmd, args, { stdio: ["ignore", "pipe", "pipe"], encoding: "utf8", timeout: 90_000 });
try { if (!sh("git", ["status", "--porcelain"]).trim()) process.exit(0); } catch { process.exit(0); }
for (const [cmd, args] of [["uv", ["run", "--quiet", "ruff", "check", "--quiet"]], ["uv", ["run", "--quiet", "ia-data", "check"]]]) {
  try { sh(cmd, args); }
  catch (e) {
    if (!e.status) continue; // tool missing or timed out: not this hook's job
    console.error(`Not done yet: \`${cmd} ${args.filter((a) => a !== "--quiet").join(" ")}\` fails.\n` +
      `${String(e.stdout ?? "")}${String(e.stderr ?? "")}`.trim().split("\n").slice(-25).join("\n"));
    process.exit(2);
  }
}
