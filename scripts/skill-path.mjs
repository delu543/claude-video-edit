// Shared by setup, the build and the standalone music helpers.
import { existsSync, realpathSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const file = fileURLToPath(import.meta.url);

export function skillPath(...resources) {
  const home = homedir();
  const roots = [
    process.env.THAE_SKILLS_DIR,
    resolve(dirname(file), "../.."), // siblings in a user or project skills directory
    join(home, ".agents", "skills"),
    join(process.env.CODEX_HOME || join(home, ".codex"), "skills"),
    join(home, ".claude", "skills"),
  ].filter(Boolean);

  for (const root of new Set(roots)) {
    for (const resource of resources) {
      const candidate = resolve(root, resource);
      if (existsSync(candidate)) return candidate;
    }
  }
  throw new Error("Missing " + resources.join(" or ") +
    ". Install the HyperFrames skills or set THAE_SKILLS_DIR to their parent directory.");
}

if (process.argv[1] && realpathSync(process.argv[1]) === file) {
  try {
    console.log(skillPath(...process.argv.slice(2)));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
