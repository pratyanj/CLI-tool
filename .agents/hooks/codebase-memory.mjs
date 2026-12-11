#!/usr/bin/env node
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..", "..");
const MEMORY_FILE = path.join(REPO_ROOT, ".agents", "CODEBASE_MEMORY.md");
const TRACKED_DIRS = [
  path.join(REPO_ROOT, "api_forge"),
  path.join(REPO_ROOT, "tests"),
];

function readStdin() {
  return new Promise((resolve) => {
    let data = "";
    process.stdin.setEncoding("utf8");
    process.stdin.on("data", (chunk) => {
      data += chunk;
    });
    process.stdin.on("end", () => resolve(data));
    process.stdin.on("error", () => resolve(data));
  });
}

function normPath(p) {
  const resolved = path.resolve(p);
  return process.platform === "win32" ? resolved.toLowerCase() : resolved;
}

function isSameFile(a, b) {
  return normPath(a) === normPath(b);
}

function isInsideDir(filePath, dirPath) {
  const normFile = normPath(filePath);
  const normDir = normPath(dirPath);
  return normFile === normDir || normFile.startsWith(normDir + path.sep);
}

function isTrackedCodeFile(absPath) {
  if (!absPath) return false;
  if (normPath(absPath).includes(`${path.sep}__pycache__${path.sep}`)) return false;
  return TRACKED_DIRS.some((dir) => isInsideDir(absPath, dir));
}

function extractTargetPath(args = {}, cwd = REPO_ROOT) {
  const raw =
    args.Path ??
    args.path ??
    args.filePath ??
    args.file_path ??
    args.TargetFile ??
    "";
  if (!raw || typeof raw !== "string") return "";
  const cleaned = raw.trim().replace(/^file:\/\//i, "");
  return path.isAbsolute(cleaned) ? path.resolve(cleaned) : path.resolve(cwd, cleaned);
}

function getStateFilePath(payload) {
  const convId = String(payload.conversationId || "default").replace(/[^a-zA-Z0-9_-]/g, "_");
  if (payload.artifactDirectoryPath) {
    return path.join(payload.artifactDirectoryPath, "scratch", ".codebase_memory_state.json");
  }
  return path.join(os.tmpdir(), "api_forger_memory_hooks", `${convId}.json`);
}

function loadState(stateFile) {
  try {
    if (fs.existsSync(stateFile)) {
      return JSON.parse(fs.readFileSync(stateFile, "utf8"));
    }
  } catch {}
  return {
    memoryRead: false,
    sessionAnnounced: false,
    editedFiles: [],
    lastEditMs: 0,
    remindedUpdate: false,
  };
}

function saveState(stateFile, state) {
  try {
    fs.mkdirSync(path.dirname(stateFile), { recursive: true });
    fs.writeFileSync(stateFile, JSON.stringify(state, null, 2), "utf8");
  } catch {}
}

function systemMessageStep(text) {
  return {
    injectSteps: [
      {
        systemMessage: {
          systemMessage: text,
        },
      },
    ],
  };
}

function handleSessionStart(state, stateFile) {
  state.memoryRead = false;
  state.sessionAnnounced = true;
  state.editedFiles = [];
  state.lastEditMs = 0;
  state.remindedUpdate = false;
  saveState(stateFile, state);

  return systemMessageStep(
    "[codebase-memory active] Read .agents/CODEBASE_MEMORY.md first (single read <8 KB) for exact file paths, classes, functions, line ranges, and task routing before reading files in api_forge/ or tests/."
  );
}

function handlePreToolUse(payload, state, stateFile) {
  if (!fs.existsSync(MEMORY_FILE)) {
    return { decision: "allow" };
  }

  const toolCall = payload.toolCall || {};
  const toolName = toolCall.name || "";
  if (toolName !== "read_file" && toolName !== "view_file") {
    return { decision: "allow" };
  }

  const cwd = payload.cwd || REPO_ROOT;
  const absPath = extractTargetPath(toolCall.args, cwd);
  if (!absPath) {
    return { decision: "allow" };
  }

  if (isSameFile(absPath, MEMORY_FILE)) {
    state.memoryRead = true;
    saveState(stateFile, state);
    return { decision: "allow" };
  }

  if (!state.memoryRead && isTrackedCodeFile(absPath)) {
    return {
      decision: "deny",
      reason:
        "[codebase-memory pre-hook] Read .agents/CODEBASE_MEMORY.md first! It maps all files, classes, functions, and line ranges in api_forge/ and tests/ so you can jump directly to the needed lines.",
    };
  }

  return { decision: "allow" };
}

function handlePostToolUse(payload, state, stateFile) {
  if (payload.error) return {};

  const toolCall = payload.toolCall || {};
  const cwd = payload.cwd || REPO_ROOT;
  const absPath = extractTargetPath(toolCall.args, cwd);
  if (!absPath) return {};

  if (isSameFile(absPath, MEMORY_FILE)) {
    state.memoryRead = true;
    state.editedFiles = [];
    state.lastEditMs = 0;
    state.remindedUpdate = false;
    saveState(stateFile, state);
    return {};
  }

  if (isTrackedCodeFile(absPath) && absPath.toLowerCase().endsWith(".py")) {
    const rel = path.relative(REPO_ROOT, absPath).replace(/\\/g, "/");
    if (!state.editedFiles.includes(rel)) {
      state.editedFiles.push(rel);
    }
    state.lastEditMs = Date.now();
    state.remindedUpdate = false;
    saveState(stateFile, state);
  }

  return {};
}

function handlePreInvocation(payload, state, stateFile) {
  if (state.editedFiles.length > 0 && state.lastEditMs > 0) {
    try {
      const mtime = fs.statSync(MEMORY_FILE).mtimeMs;
      if (mtime >= state.lastEditMs) {
        state.editedFiles = [];
        state.lastEditMs = 0;
        state.remindedUpdate = false;
        saveState(stateFile, state);
      }
    } catch {}
  }

  if (!state.sessionAnnounced && !state.memoryRead && payload.invocationNum === 0) {
    state.sessionAnnounced = true;
    saveState(stateFile, state);
    return systemMessageStep(
      "[codebase-memory active] Read .agents/CODEBASE_MEMORY.md first for exact file paths, symbols, and line ranges before reading source files in api_forge/ or tests/."
    );
  }

  if (state.editedFiles.length > 0 && !state.remindedUpdate) {
    state.remindedUpdate = true;
    saveState(stateFile, state);
    const list = state.editedFiles.join(", ");
    return systemMessageStep(
      `[codebase-memory] Edited ${list}. Run \`python .agents/scripts/update_memory.py\` (and update Task Routing in .agents/CODEBASE_MEMORY.md if architecture changed) before finishing.`
    );
  }

  return {};
}

async function main() {
  const raw = await readStdin();
  let payload = {};
  try {
    if (raw && raw.trim()) {
      payload = JSON.parse(raw);
    }
  } catch {
    process.stdout.write("{}\n");
    return;
  }

  const event = payload.hookEventName || "";
  const stateFile = getStateFilePath(payload);
  const state = loadState(stateFile);

  let output = {};
  if (event === "SessionStart") {
    output = handleSessionStart(state, stateFile);
  } else if (event === "PreToolUse") {
    output = handlePreToolUse(payload, state, stateFile);
  } else if (event === "PostToolUse") {
    output = handlePostToolUse(payload, state, stateFile);
  } else if (event === "PreInvocation") {
    output = handlePreInvocation(payload, state, stateFile);
  }

  process.stdout.write(JSON.stringify(output) + "\n");
}

main().catch(() => {
  process.stdout.write("{}\n");
});
