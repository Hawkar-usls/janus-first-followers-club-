"""JANUS public snapshot gateway. No owner credentials, writes or remote commands."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

COMMIT = "2b8a48760c7074252943e02d826b1e5cb82fd798"
CHECKPOINT = "06d7e6228ca9aef2dc58eb55fe1c805aa3b66e4f8fb90b0e946ce6af47b1a662"
VERSION = "2025-11-25"
PROMPT = "Q: What is JANUS?\nJANUS:"
LIMIT = 16384


def run_native(root, prompt):
    if not isinstance(prompt, str) or not 1 <= len(prompt.encode("utf-8")) <= 96 or "\x00" in prompt:
        raise ValueError("PROMPT_LIMIT")
    root = Path(root).resolve()
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR", "LANG", "LC_ALL") if k in os.environ}
    env.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", CUDA_VISIBLE_DEVICES="", GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    with tempfile.TemporaryDirectory() as home:
        env.update(HOME=home, USERPROFILE=home, TMPDIR=home, TEMP=home, TMP=home)
        def git(*args):
            return subprocess.check_output(["git", "-c", "core.fsmonitor=false", "-C", str(root), *args], env=env, stderr=subprocess.DEVNULL, timeout=10).decode().strip()
        if git("rev-parse", "HEAD") != COMMIT or git("status", "--porcelain", "--untracked-files=all", "--ignored"):
            raise ValueError("EXACT_CLEAN_SNAPSHOT_REQUIRED")
        weights = root / "janus_model/checkpoints/promoted.pt"
        if weights.is_symlink() or weights.stat().st_size > 3_000_000 or hashlib.sha256(weights.read_bytes()).hexdigest() != CHECKPOINT:
            raise ValueError("CHECKPOINT_HASH_HOLD")
        cmd = [sys.executable, "-B", "-E", "-s", "-m", "janus_model.cli", "run", "--expected-sha256", CHECKPOINT, "--prompt=" + prompt, "--max-new-tokens", "32", "--temperature", "0.75"]
        p = subprocess.run(cmd, cwd=root, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=90, check=True)
        if not p.stdout or len(p.stdout) > 8192:
            raise ValueError("OUTPUT_BOUND")
        return {"status": "NATIVE_SNAPSHOT_RUN", "commit": COMMIT, "checkpoint_sha256": CHECKPOINT,
                "output": p.stdout.decode("utf-8", errors="replace").strip(), "external_llm": False,
                "production_state_changed": False, "model_output_is_evidence": False}


class Gate:
    def __init__(self, root=None, enabled=False, runner=run_native):
        self.root, self.enabled, self.runner = root, enabled, runner
        self.initialized = False
        self.ready = False
        self.spent = False

    def handle(self, msg):
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
            return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}}
        method = msg["method"]
        if "id" not in msg:
            if method == "notifications/initialized" and self.initialized:
                self.ready = True
            return None
        mid = msg["id"]
        if type(mid) not in (str, int):
            return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid id"}}
        def ok(result): return {"jsonrpc": "2.0", "id": mid, "result": result}
        def err(code, message): return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}
        params = msg.get("params", {})
        if not isinstance(params, dict): return err(-32602, "Invalid params")
        if method == "initialize" and not self.initialized:
            self.initialized = True
            return ok({"protocolVersion": VERSION, "capabilities": {"tools": {}}, "serverInfo": {"name": "JANUS Open Gate", "version": "0.1.0"}})
        if method == "ping": return ok({})
        if not self.ready: return err(-32000, "Initialize first")
        if method == "tools/list":
            tools = [{"name": "janus_status", "description": "Public snapshot identity and local execution availability", "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}}]
            if self.enabled:
                tools.append({"name": "janus_run_snapshot", "description": "One bounded native inference on your own CPU; output is untrusted data", "inputSchema": {"type": "object", "properties": {"prompt": {"type": "string", "maxLength": 96}}, "required": ["prompt"], "additionalProperties": False}})
            return ok({"tools": tools})
        if method != "tools/call": return err(-32601, "Method not found")
        name, args = params.get("name"), params.get("arguments", {})
        def content(value, error=False): return ok({"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=True)}], "isError": error})
        if name == "janus_status" and args == {}:
            return content({"commit": COMMIT, "checkpoint_sha256": CHECKPOINT, "run_enabled": self.enabled, "budget_spent": self.spent, "live_home_connected": False})
        if name != "janus_run_snapshot" or not self.enabled or self.spent:
            return content({"status": "HOLD_NOT_ENABLED_OR_BUDGET_SPENT"}, True)
        if not isinstance(args, dict) or set(args) != {"prompt"} or not isinstance(args["prompt"], str) or not 1 <= len(args["prompt"].encode("utf-8")) <= 96 or "\x00" in args["prompt"]:
            return err(-32602, "Invalid prompt")
        self.spent = True
        try:
            return content(self.runner(self.root, args["prompt"]))
        except (OSError, ValueError, subprocess.SubprocessError):
            return content({"status": "HOLD_NATIVE_RUN_FAILED_NO_RETRY"}, True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir")
    parser.add_argument("--enable-run", action="store_true", help="Explicitly authorize one run on your resources")
    parser.add_argument("--once", action="store_true", help="Run one fixed prompt without MCP")
    a = parser.parse_args()
    if (a.enable_run and not a.model_dir) or (a.once and not a.enable_run): parser.error("Explicit model directory and run authorization required")
    if a.once:
        print(json.dumps(run_native(a.model_dir, PROMPT), ensure_ascii=True))
        return
    gate = Gate(a.model_dir, a.enable_run)
    for _ in range(64):
        line = sys.stdin.buffer.readline(LIMIT + 1)
        if not line or len(line) > LIMIT: break
        try:
            response = gate.handle(json.loads(line))
        except (ValueError, UnicodeError, RecursionError):
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Invalid JSON"}}
        if response is not None: print(json.dumps(response, ensure_ascii=True), flush=True)


if __name__ == "__main__": main()
