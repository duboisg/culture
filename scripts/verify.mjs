import { existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";

const repositoryRoot = fileURLToPath(new URL("..", import.meta.url));
const virtualEnvironment = process.env.VIRTUAL_ENV;
const pythonCandidates = [
  virtualEnvironment &&
    path.join(virtualEnvironment, process.platform === "win32" ? "Scripts/python.exe" : "bin/python"),
  path.join(
    repositoryRoot,
    ".venv",
    process.platform === "win32" ? "Scripts/python.exe" : "bin/python",
  ),
].filter(Boolean);
const python = pythonCandidates.find(existsSync) ?? (process.platform === "win32" ? "python" : "python3");
const npmCli = process.env.npm_execpath;

function run(command, args) {
  const result = spawnSync(command, args, {
    cwd: repositoryRoot,
    stdio: "inherit",
  });

  if (result.error) {
    console.error(`Unable to run ${command}: ${result.error.message}`);
    process.exit(1);
  }

  if (result.status !== 0) {
    process.exit(result.status ?? 1);
  }
}

run(python, ["-m", "ruff", "check", "backend"]);
run(python, ["-m", "pytest"]);
run(npmCli ? process.execPath : "npm", [...(npmCli ? [npmCli] : []), "run", "typecheck"]);
run(npmCli ? process.execPath : "npm", [...(npmCli ? [npmCli] : []), "run", "build"]);
