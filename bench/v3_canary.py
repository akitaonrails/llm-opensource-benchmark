#!/usr/bin/env python3
"""Sandboxed runner for ~/Projects/llm-coding-benchmark benchmark-v3 tasks.

Uses the exact same bubblewrap isolation as quality_canary.py and hard_canary.py:
- bwrap --unshare-all --clearenv --as-pid-1 (no network, no host filesystem)
- /work holds ONLY a fresh copy of the task's workspace/ directory
- hidden/ and reference/ are never mounted or visible inside the sandbox
- model-only Unix-socket gateway forwarding GET /v1/models and POST /v1/chat/completions
- host-side grading via benchmark-v3/grade.py after the sandbox exits
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import sandbox
import tempfile
from quality_canary import write_json

V3_ROOT = Path(os.environ.get("V3_ROOT") or Path.home() / "Projects" / "llm-coding-benchmark" / "benchmark-v3")
TASKS_DIR = V3_ROOT / "tasks"
GRADER = V3_ROOT / "grade.py"


def toolchain_binds() -> tuple[list[tuple[Path, str]], list[str], dict[str, str]]:
    """Read-only bind mounts for Ruby, Go, and Rust toolchains so multi-language v3 tasks run inside bwrap."""
    binds: list[tuple[Path, str]] = []
    path_parts: list[str] = []
    extra_env: dict[str, str] = {}

    ruby_dir = Path.home() / ".local/share/mise/installs/ruby/4.0.10"
    if ruby_dir.is_dir():
        binds.append((ruby_dir, "/opt/ruby"))
        path_parts.append("/opt/ruby/bin")

    go_dir = Path.home() / ".local/share/mise/installs/go/1.27.4"
    if not go_dir.is_dir():
        go_dir = Path.home() / ".local/share/mise/installs/go/1.27"
    if go_dir.is_dir():
        binds.append((go_dir, "/opt/go"))
        path_parts.append("/opt/go/bin")
        extra_env["GOROOT"] = "/opt/go"
        extra_env["GOPATH"] = "/tmp/gopath"
        extra_env["GOCACHE"] = "/tmp/gocache"

    rust_dir = Path.home() / ".rustup/toolchains/1.100.0-x86_64-unknown-linux-gnu"
    if not rust_dir.is_dir():
        rust_dir = Path.home() / ".rustup/toolchains/stable-x86_64-unknown-linux-gnu"
    if rust_dir.is_dir():
        binds.append((rust_dir, "/opt/rust"))
        path_parts.append("/opt/rust/bin")
        extra_env["CARGO_HOME"] = "/tmp/cargo"

    path_parts.extend(["/usr/bin", "/bin"])
    return binds, path_parts, extra_env


def load_tasks(which: str) -> list[Path]:
    all_tasks = sorted(p for p in TASKS_DIR.iterdir() if (p / "meta.json").exists())
    if which == "all":
        return all_tasks
    want = [w.strip() for w in which.split(",") if w.strip()]
    return [t for t in all_tasks if any(t.name.startswith(w) or t.name == w for w in want)]


def build_prompt(task_dir: Path) -> str:
    task_md = (task_dir / "TASK.md").read_text(encoding="utf-8")
    ws = task_dir / "workspace"
    files = [str(f.relative_to(ws)) for f in sorted(ws.rglob("*")) if f.is_file()]
    listing = "\n".join(f"  - {f}" for f in files)
    return (
        "You are working in the CURRENT directory on a single, self-contained coding "
        "task. The files already present are:\n" + listing + "\n\n"
        "Edit those files IN PLACE to solve the task. Do NOT create a nested project "
        "directory or a second copy of the app. Do NOT add external dependencies — "
        "standard library only unless the task explicitly allows otherwise. Do not "
        "stop to ask questions; implement the solution and finish.\n\n"
        "Your solution is graded by a hidden, adversarial test suite you cannot see, "
        "weighted toward edge cases — make the solution correct in general, not just "
        "for any examples shown.\n\n"
        "================ TASK ================\n\n" + task_md
    )


def run_task_in_sandbox(task_dir: Path, out_dir: Path, *, base_url: str, model: str,
                        timeout: int, context_limit: int) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    proj = out_dir / "project"
    if proj.exists():
        shutil.rmtree(proj)
    shutil.copytree(task_dir / "workspace", proj)

    home = out_dir / "home"
    if home.exists():
        shutil.rmtree(home)
    home.mkdir(parents=True)

    cfg_path = out_dir / "harness-config.json"
    cfg = {
        "$schema": "https://opencode.ai/config.json",
        "autoupdate": False,
        "provider": {
            "bench": {
                "npm": "@ai-sdk/openai-compatible",
                "name": "bench",
                "options": {
                    "baseURL": f"http://127.0.0.1:{sandbox.BRIDGE_PORT}/v1",
                    "apiKey": "local",
                    "timeout": int(timeout * 1000),
                    "headerTimeout": int(timeout * 1000),
                    "chunkTimeout": int(min(timeout, 600) * 1000),
                },
                "models": {
                    model: {
                        "name": model,
                        "reasoning": True,
                        "tool_call": True,
                        "limit": {"context": context_limit, "output": sandbox.MAX_TOKENS_CAP},
                    }
                },
            }
        },
        "permission": {
            "bash": "allow",
            "edit": "allow",
            "write": "allow",
            "task": "deny",
            "webfetch": "deny",
            "websearch": "deny",
        },
    }
    write_json(cfg_path, cfg)

    prompt_path = out_dir / "prompt.md"
    prompt_text = build_prompt(task_dir)
    prompt_path.write_text(prompt_text, encoding="utf-8")

    metrics_path = out_dir / "provider-requests.jsonl"
    if metrics_path.exists():
        metrics_path.unlink()

    binds, path_parts, extra_env = toolchain_binds()
    ro_binds = [
        (sandbox.OPENCODE_BINARY, "/opt/opencode"),
        (cfg_path, "/opt/config.json"),
        (prompt_path, "/opt/prompt.md"),
        *binds,
    ]
    env = {
        "HOME": "/home/agent",
        "PATH": ":".join(path_parts),
        "OPENCODE_CONFIG": "/opt/config.json",
        "OPENCODE_DISABLE_PROJECT_CONFIG": "1",
        "OPENCODE_DISABLE_MODELS_FETCH": "1",
        "OPENCODE_DISABLE_AUTOUPDATE": "1",
        "TERM": "dumb",
        "NO_COLOR": "1",
        **extra_env,
    }

    opencode_args = [
        "run", "--standalone", "--auto", "--agent", "build", "--format", "json",
        "--model", f"bench/{model}", "--title", f"v3-{task_dir.name}",
        "--file", "/opt/prompt.md",
        "Read the attached task file and solve it in place in /work.",
    ]

    with tempfile.TemporaryDirectory(prefix="v3gw-") as tmpdir:
        sock = Path(tmpdir) / "gateway.sock"
        with sandbox.Gateway(sock, base_url, model, metrics_path):
            ro_binds_with_sock = [*ro_binds, (sock, "/run/gateway.sock")]
            inner = (
                f"socat TCP-LISTEN:{sandbox.BRIDGE_PORT},bind=127.0.0.1,reuseaddr,fork "
                f"UNIX-CONNECT:/run/gateway.sock >/dev/null 2>&1 & "
                f"BRIDGE=$!; "
                f"trap 'kill $BRIDGE 2>/dev/null || true' EXIT; "
                f"sleep 0.1; "
                f"exec /opt/opencode " + " ".join(shlex_quote(a) for a in opencode_args)
            )
            cmd = sandbox.sandbox_command(["/usr/bin/bash", "-c", inner],
                                          work=proj, home=home, ro_binds=ro_binds_with_sock, env=env)
            started = time.monotonic()
            timed_out = False
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
                rc = proc.returncode
                stdout, stderr = proc.stdout, proc.stderr
            except subprocess.TimeoutExpired as exc:
                timed_out = True
                rc = 124
                stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
                stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            elapsed = time.monotonic() - started

    (out_dir / "stdout.jsonl").write_text(stdout, encoding="utf-8")
    (out_dir / "stderr.log").write_text(stderr, encoding="utf-8")

    # Summarize gateway metrics
    reqs, comp_tok, prompt_tok = 0, 0, 0
    if metrics_path.exists():
        for line in metrics_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            reqs += 1
            u = json.loads(line).get("usage") or {}
            comp_tok += u.get("completion_tokens") or 0
            prompt_tok += u.get("prompt_tokens") or 0

    return {
        "exit_code": rc,
        "timed_out": timed_out,
        "elapsed_seconds": round(elapsed, 2),
        "provider_requests": reqs,
        "completion_tokens": comp_tok,
        "prompt_tokens": prompt_tok,
    }


def shlex_quote(s: str) -> str:
    import shlex
    return shlex.quote(s)


def grade_task(task_dir: Path, proj: Path, timeout: int) -> dict:
    p = subprocess.run(
        ["python3", str(GRADER), str(task_dir), "--candidate", str(proj), "--timeout", str(timeout)],
        capture_output=True, text=True,
    )
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"correctness": 0.0, "load_error": f"grader error: {p.stdout[-300:]} {p.stderr[-300:]}"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--tasks", default="all")
    ap.add_argument("--task-timeout", type=int, default=900)
    ap.add_argument("--grade-timeout", type=int, default=240)
    ap.add_argument("--context-limit", type=int, default=262144)
    ap.add_argument("--check-sandbox", action="store_true")
    a = ap.parse_args()

    if a.check_sandbox:
        binds, path_parts, extra_env = toolchain_binds()
        tmp = Path("/tmp/v3_sandbox_check")
        tmp.mkdir(parents=True, exist_ok=True)
        (tmp / "home").mkdir(exist_ok=True)
        env = {"HOME": "/home/agent", "PATH": ":".join(path_parts), **extra_env}
        cmd = sandbox.sandbox_command(
            ["/usr/bin/bash", "-c", "python3 --version && ruby --version && go version && rustc --version && cargo --version"],
            work=tmp, home=tmp / "home", ro_binds=binds, env=env,
        )
        p = subprocess.run(cmd, capture_output=True, text=True)
        print(p.stdout)
        if p.stderr:
            print(p.stderr, file=sys.stderr)
        shutil.rmtree(tmp, ignore_errors=True)
        return p.returncode

    tasks = load_tasks(a.tasks)
    if not tasks:
        print("No matching tasks", file=sys.stderr)
        return 1

    out_root = Path(a.output)
    out_root.mkdir(parents=True, exist_ok=True)

    results = []
    for t in tasks:
        t_out = out_root / t.name
        t_rep = t_out / "task_report.json"
        if t_rep.exists():
            rec = json.loads(t_rep.read_text(encoding="utf-8"))
            if rec.get("status") == "completed":
                print(f"[{a.label}] {t.name:28s} CACHED  score={rec['correctness']:5.1f}  time={rec['elapsed_seconds']:6.1f}s", flush=True)
                results.append(rec)
                continue

        meta = json.loads((t / "meta.json").read_text(encoding="utf-8"))
        print(f"[{a.label}] {t.name:28s} starting ({meta.get('language')}) ...", flush=True)
        run_info = run_task_in_sandbox(
            t, t_out, base_url=a.base_url, model=a.model,
            timeout=a.task_timeout, context_limit=a.context_limit,
        )
        if run_info["provider_requests"] == 0 and len(results) == 0:
            raise RuntimeError(f"First task {t.name} made 0 model requests (rc={run_info['exit_code']}); aborting.")
        g = grade_task(t, t_out / "project", a.grade_timeout)
        rec = {
            "status": "completed",
            "task": t.name,
            "category": meta.get("category"),
            "language": meta.get("language"),
            "correctness": g.get("correctness", 0.0),
            "passed": g.get("passed"),
            "total": g.get("total"),
            "by_tag": g.get("by_tag"),
            "capped_by": g.get("capped_by"),
            "load_error": g.get("load_error"),
            "failures": g.get("failures"),
            **run_info,
        }
        write_json(t_rep, rec)
        results.append(rec)
        cap = f" CAP:{rec['capped_by']}" if rec.get("capped_by") else ""
        err = f" ERR:{rec['load_error'][:60]}" if rec.get("load_error") else ""
        print(
            f"[{a.label}] {t.name:28s} score={rec['correctness']:5.1f}  "
            f"time={rec['elapsed_seconds']:6.1f}s  reqs={rec['provider_requests']:3d}  "
            f"out={rec['completion_tokens']/1000:5.1f}k{cap}{err}",
            flush=True,
        )

    mean_score = round(sum((r.get("correctness") or 0.0) for r in results) / len(results), 1)
    summary = {
        "status": "completed",
        "label": a.label,
        "model": a.model,
        "base_url": a.base_url,
        "isolation": "bwrap --unshare-all --clearenv --as-pid-1 (no network); /work = task workspace only; model-only Unix-socket gateway",
        "v3_score": mean_score,
        "n_tasks": len(results),
        "elapsed_seconds_total": round(sum(r.get("elapsed_seconds", 0) for r in results), 1),
        "completion_tokens_total": sum(r.get("completion_tokens", 0) for r in results),
        "tasks": results,
    }
    write_json(out_root / "report.json", summary)
    print(f"\n[{a.label}] V3 MEAN SCORE = {mean_score} across {len(results)} tasks "
          f"(total {summary['elapsed_seconds_total']/60:.1f} min, {summary['completion_tokens_total']/1000:.1f}k out tokens)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
