#!/usr/bin/env node
/* stikora-ai installer: copies this skill into the skill folders used by popular coding agents.
   npx stikora-ai install [--agent opencode|claude|agents|gemini|copilot|all] [--project] [--dir <path>] [--setup]
   npx stikora-ai list | where | doctor | uninstall | help           (zero dependencies) */
const fs = require("fs");
const path = require("path");
const os = require("os");
const { spawnSync } = require("child_process");

const NAME = "stikora-ai";
const PKG = path.resolve(__dirname, "..");
const HOME = os.homedir();
const EXCLUDE = new Set(["bin", "node_modules", "package.json", "package-lock.json", ".npmignore", ".git", "__pycache__", ".venv", "out", ".pytest_cache"]);

const GLOBAL = {
  opencode: path.join(HOME, ".config", "opencode", "skills"),
  claude: path.join(HOME, ".claude", "skills"),
  agents: path.join(HOME, ".agents", "skills"),      // read by Codex and several other agents
  gemini: path.join(HOME, ".gemini", "skills"),
  copilot: path.join(HOME, ".copilot", "skills"),
};
const PROJECT = {
  opencode: path.join(".opencode", "skills"),
  claude: path.join(".claude", "skills"),
  agents: path.join(".agents", "skills"),
  gemini: path.join(".gemini", "skills"),
  copilot: path.join(".github", "skills"),
};
const DEFAULT_ALL = ["opencode", "claude", "agents"];

function args(argv) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2);
      if (["agent", "dir"].includes(k)) o[k] = argv[++i];
      else o[k] = true;
    } else o._.push(a);
  }
  return o;
}

function copyDir(src, dst) {
  fs.mkdirSync(dst, { recursive: true });
  for (const e of fs.readdirSync(src, { withFileTypes: true })) {
    if (EXCLUDE.has(e.name) && src === PKG) continue;
    if (e.name === "__pycache__" || e.name.endsWith(".pyc")) continue;
    const s = path.join(src, e.name), d = path.join(dst, e.name);
    if (e.isDirectory()) copyDir(s, d);
    else { fs.copyFileSync(s, d); try { fs.chmodSync(d, fs.statSync(s).mode); } catch (_) {} }
  }
}

function targets(o) {
  if (o.dir) return [path.resolve(o.dir)];
  const table = o.project ? PROJECT : GLOBAL;
  const list = !o.agent || o.agent === "all" ? DEFAULT_ALL : o.agent.split(",");
  return list.map((a) => {
    if (!table[a]) { console.error(`unknown agent '${a}'. choose: ${Object.keys(table).join(", ")}, all`); process.exit(2); }
    return o.project ? path.resolve(process.cwd(), table[a]) : table[a];
  });
}

function python() {
  for (const c of process.platform === "win32" ? ["py", "python"] : ["python3", "python"]) {
    const r = spawnSync(c, ["--version"], { encoding: "utf8" });
    if (r.status === 0) return c;
  }
  return null;
}

function runLauncher(dir, rest) {
  const py = python();
  if (!py) { console.error("Python 3.9+ not found. Install Python, then run again."); return 2; }
  const pre = py === "py" ? ["-3"] : [];
  return spawnSync(py, [...pre, path.join(dir, "scripts", "stikora.py"), ...rest], { stdio: "inherit" }).status;
}

function main() {
  const o = args(process.argv.slice(2));
  const cmd = o._[0] || "help";
  if (cmd === "help" || o.help) {
    console.log(`stikora-ai ${require("../package.json").version}
  install [--agent opencode|claude|agents|gemini|copilot|all] [--project] [--dir PATH] [--setup]
  list        show where the skill is installed
  where       print the package folder
  doctor      run the environment check from the package folder
  uninstall   remove installed copies (same flags as install)
default install = opencode + claude + agents (global). Add --setup to create the Python venv and install pillow/numpy/imageio-ffmpeg.`);
    return 0;
  }
  if (cmd === "where") { console.log(PKG); return 0; }
  if (cmd === "doctor") return runLauncher(PKG, ["doctor"]);
  if (cmd === "list") {
    for (const [k, v] of Object.entries({ ...GLOBAL })) console.log(`${fs.existsSync(path.join(v, NAME, "SKILL.md")) ? "[x]" : "[ ]"} ${k.padEnd(9)} ${path.join(v, NAME)}`);
    for (const [k, v] of Object.entries(PROJECT)) { const p = path.resolve(process.cwd(), v, NAME); console.log(`${fs.existsSync(path.join(p, "SKILL.md")) ? "[x]" : "[ ]"} project-${k.padEnd(9)} ${p}`); }
    return 0;
  }
  if (cmd === "install" || cmd === "uninstall") {
    const dirs = targets(o);
    let last = null;
    for (const base of dirs) {
      const dst = path.join(base, NAME);
      if (cmd === "uninstall") { fs.rmSync(dst, { recursive: true, force: true }); console.log("removed", dst); continue; }
      fs.rmSync(dst, { recursive: true, force: true });
      copyDir(PKG, dst);
      console.log("installed ->", dst);
      last = dst;
    }
    if (cmd === "install" && last) {
      if (o.setup) { const rc = runLauncher(last, ["setup"]); if (rc) return rc; return runLauncher(last, ["doctor"]); }
      console.log(`\nNext: python "${path.join(last, "scripts", "stikora.py")}" setup   (one time)\nThen ask your agent: "make a stickman video about ..."`);
    }
    return 0;
  }
  console.error("unknown command. try: stikora-ai help");
  return 2;
}
process.exit(main() || 0);
