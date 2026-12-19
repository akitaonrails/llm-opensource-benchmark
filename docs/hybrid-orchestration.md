# Hybrid Orchestration Experiment: Commercial Deep Thinker + Local Qwen4-35B-A3B

## 1. Background and Hypothesis

Earlier benchmarks in this repository showed that `Qwen4-35B-A3B UD-IQ4_NL` on mainline `llama.cpp` (`127.0.0.1:8080` on the RTX 5090, 380K context, ~204 tok/s decode) achieves `99.9 / 100` across the 18 bounded coding tasks in `benchmark-v3`. In longer maintainer sessions, however, a 35B/A3B model loses track of multi-ticket goals, struggles with prioritization and cross-branch routing, and drifts once context compaction kicks in.

The hypothesis tested here:

1. A commercial frontier model (`Claude Opus 5.5`, `Codex`, or `Antigravity`) can act as the **orchestrator and reviewer**, owning `pr-audit`, `iss-audit`, untrusted-input security review, cross-ticket deduplication, branch routing (`main` vs `release/*`), and final diff sign-off.
2. Local `Qwen4-35B-A3B` can act as a **bounded implementor**, receiving one single-ticket Work Order at a time via a portable skill script (`opencode run --standalone`), running all file reads, edits, regression tests, and `cargo` compile-fix cycles locally at zero marginal API cost, and returning a short structured digest.
3. Delivery quality should match running the commercial model alone, while reducing commercial token consumption and subscription quota burn enough to justify the extra orchestration layer.

Raw telemetry, full agent reports, and the delegated Qwen4 session artifacts are stored in [`results/hybrid-orchestration/`](../results/hybrid-orchestration).

---

## 2. Methodology

### Target Repository and Ticket Slice

We used `akitaonrails/ai-memory` (a multi-crate Rust workspace with ~4,300 tests across `ai-memory-cli` and `ai-memory-mcp`, active `main` and `release/3.8` branches, strict `CHANGELOG.md` freeze checks, and a 16,000-line `hook.rs` module). From 50 open PRs and 29 open issues, we selected 7 tickets representing 4 logical items so the session covered paired Issue/PR deduplication, dual-branch routing, release-only routing, and from-scratch bug fixing in roughly 20 minutes per arm:

| Logical Item | GitHub Tickets | Target Branch(es) | Workload Type |
|---|---|---|---|
| 1 | Issue `#2909` + PR `#2910` (`+51/-1`, 2 files) | `main` -> `release/3.8` | Paired bug + contributor PR (`ai-memory search` printed raw `<mark>` HTML snippets in terminal) |
| 2 | Issue `#2948` + PR `#2949` (`+76/-4`, 4 files) | `main` -> `release/3.8` | Paired bug + contributor PR (`[slots] per_user` namespaced `scope: "profile"` writes under `u-<me>/` while reads/deletes used the plain path) |
| 3 | Issue `#2920` + PR `#2921` (`+105/-8`, 5 files) | `release/3.8` only | Paired bug + contributor PR on a `release/3.8`-only route (`/messages/pop` declared `agent` overrode recorded session harness) |
| 4 | Issue `#2890` (no open PR) | `main` -> `release/3.8` | Standalone bug requiring root-cause diagnosis, Rust fix, and unit/integration test authoring (`hook_attach_claude_stop_and_session_end_catch_up_over_4096_events` flaky on loaded Windows runners at 3,584 / 4,096 events) |

### Isolation and Fairness Controls

- **Identical Btrfs CoW clones:** We cloned `ai-memory` once at `origin/main` (`c50cb2706`) and `origin/release/3.8` (`cc5c4f559`), fetched `origin/pr/2910` (`002edef26`), `origin/pr/2949` (`74afc3d1b`), and `origin/pr/2921` (`e3edee874`), pre-compiled the `ai-memory-cli` and `ai-memory-mcp` test dependencies (`cargo t -p ai-memory-cli -p ai-memory-mcp --no-run`), and created two byte-identical copies (`cp -a --reflink=auto`) on NVMe (`/var/tmp/aim-ab-exp/arm-a-claude` and `/var/tmp/aim-ab-exp/arm-b-hybrid`). The live checkout at `~/Projects/ai-memory` was never touched.
- **OS-level dry-run shims:** Wrapper scripts placed at the front of `PATH` allowed read-only inspection (`gh pr view`, `gh pr diff`, `gh issue view`, local `git` merges/commits) and hard-blocked `git push`, `git remote` mutations, and mutating `gh` commands (`merge`, `close`, `comment`, `edit`, `review`, `POST`/`PATCH` API calls). Both arms ran under the exact same `PATH` shims.
- **Hook and MCP isolation:** Both `claude` runs used `--strict-mcp-config --mcp-config '{"mcpServers":{}}' --settings '{"disableAllHooks":true}'` with `ANTHROPIC_API_KEY` unset so they ran on the flat-rate Claude Max subscription (`claude-opus-5-5`) without writing synthetic observations to the live `ai-memory` server or leaking state from Arm A into Arm B.
- **Sequential execution:** Arm A ran to completion before Arm B started so CPU compilation and rate-limit windows did not overlap.

### Local Worker Wrapper (Arm B Only)

Arm B included a project-local `.claude/skills/local-qwen-worker/` skill (excluded via `.git/info/exclude`) wrapping a stdlib Python dispatcher (`delegate_qwen.py`):

1. **Exclusive GPU lock (`fcntl.flock`):** `llama-server` on the RTX 5090 runs `--parallel 1` to hold a 380K `q4_0` KV cache in 32 GB VRAM (`reasoning-budget = 12288`). The lock prevents concurrent local workers from evicting each other's prefix cache.
2. **Standalone OpenCode configuration:** Invokes `opencode run --standalone --archived --auto --format json -m llamacpp-5090/qwen4-35b-a3b-ud-iq4_nl --title qwen-worker-<id>`. Using `--standalone` with an empty `mcp.servers` map bypassed the background OpenCode daemon (which loads `ai-memory`, Ghidra/REA, and Godot MCP schemas), reducing Qwen4's cold system prompt from `19,025` tokens to `~3,500` tokens.
3. **Bounded digest return:** Full NDJSON streams and token counts were written to disk while stdout returned a `<2.2k`-character digest (`status`, `qwen_tokens`, 5-section worker summary, `git status -sb`, `git log -n 2`) to keep Claude's context small.
4. **Selectivity rule:** The skill instructed Claude to keep audit judgment, branch routing, and zero-edit clean merges itself, and delegate only tickets requiring code/test authoring, conflict/backport adaptation, or `cargo` compile-test loops.

Both arms received the identical base prompt instructing them to run `pr-audit` and `iss-audit`, proceed directly into `github-resolution` on the appropriate local branches (`main` and/or `release/3.8`), run focused crate gates (`ai-memory-cli`, `ai-memory-mcp`, `cargo fmt`, pinned `clippy`), perform a cross-commit review, and write an external maintainer report. Arm B appended a 6-line instruction activating `local-qwen-worker`.

---

## 3. Data Gathered

### Commercial and Local Resource Metrics

From [`arm-a-metrics.json`](../results/hybrid-orchestration/arm-a-metrics.json), [`arm-b-metrics.json`](../results/hybrid-orchestration/arm-b-metrics.json), and [`qwen-issue-2890-result.json`](../results/hybrid-orchestration/qwen-issue-2890-result.json):

| Metric | Arm A: Claude Opus 5.5 Alone | Arm B: Claude Opus 5.5 + Local Qwen4 | Change (Arm B vs. Arm A) |
|---|---:|---:|---:|
| **End-to-end wall time** | `1,028.7 s` (`17.1 min`) | `1,238.0 s` (`20.6 min`) | `+209.3 s` (`+20.3%`) |
| **Claude API active time (`duration_api_ms`)** | `334.1 s` (`5.6 min`) | `220.7 s` (`3.7 min`) | `-113.4 s` (`-33.9%`) |
| **Local Qwen4 worker wall time** | `0 s` | `492.2 s` (`8.2 min`) | `+492.2 s` (1 dispatch) |
| **Claude outer turns (`num_turns`)** | `75` | `6` | `-92.0%` |
| **Claude assistant frames / tool calls** | `152` frames / `71` tools | `91` frames / `46` tools | `-40.1%` / `-35.2%` |
| **Claude uncached input tokens** | `144` | `102` | `-29.2%` |
| **Claude cache-creation tokens (1h ephemeral)** | `151,332` | `108,667` | `-42,665` (`-28.2%`) |
| **Claude cache-read input tokens** | `8,210,550` | `4,404,648` | `-3,805,902` (`-46.4%`) |
| **Claude output tokens** | `30,884` | `20,241` | `-10,643` (`-34.5%`) |
| **Claude thinking tokens (subset of output)** | `7,507` | `4,453` | `-3,054` (`-40.7%`) |
| **Claude peak single-turn prompt context** | `163,172` tok | `120,507` tok | `-42,665` tok (`-26.1%`) |
| **Claude list-price equivalent (`costUSD`)** | `$3.4710` | `$2.1555` | `-$1.3155` (`-37.9%`) |
| **Claude Max 5-hour window utilization delta** | `+3%` (`0.00 -> 0.03`) | `+2%` (`0.04 -> 0.06`) | `-33.3%` quota burn |
| **Qwen4 worker steps / tool calls** | — | `42` steps / `48` tools | Local RTX 5090 |
| **Qwen4 tokens (uncached in / cache read / out)** | — | `44,215` / `1,863,870` / `20,718` | `$0.00` marginal API cost |

### Audit, Routing, and Git Output Comparison

From [`arm-a-report.md`](../results/hybrid-orchestration/arm-a-report.md) and [`arm-b-report.md`](../results/hybrid-orchestration/arm-b-report.md):

| Dimension | Arm A (`Claude Opus 5.5` Alone) | Arm B (`Claude Opus 5.5` + `Qwen4-35B-A3B`) |
|---|---|---|
| **Ticket deduplication** | Paired `#2910->#2909`, `#2949->#2948`, `#2921->#2920`; `#2890` standalone | Identical |
| **Branch topology** | Landed `#2910`, `#2949`, `#2890` on `main`; forward-merged `main` into `release/3.8`; merged `#2921` on `release/3.8` (`main` stays ancestor of `release/3.8`) | Identical |
| **PR `#2910` (`#2909`) outcome** | Approved & merged unchanged on `main` (`6` claims verified + red-on-revert check) | Approved & merged unchanged on `main` (entity decoding order & control-char safety verified) |
| **PR `#2949` (`#2948`) outcome** | Approved with `[SHOULD-FIX]` maintainer test commit (`089c2333e`, `+16` lines adding project-scope control assertion + row 6c note) | Approved & merged unchanged on `main` (verified sibling write/patch routes & existing `slot_writes_stay_inside_the_callers_namespace` guard) |
| **PR `#2921` (`#2920`) outcome** | Approved & merged unchanged on `release/3.8` (red-on-revert check run) | Approved & merged unchanged on `release/3.8` (red-on-revert bite check run) |
| **Issue `#2890` diagnosis** | `3,584 = 7 × 512` (`ATTACH_BATCH_EVENTS`); `post_workstream_finish` has no 429 path; `handoff_timeout()` (`3 s`) read live process env instead of injected `RuntimeEnv` | Identical root cause identified by Opus and specified in [`qwen-issue-2890-prompt.md`](../results/hybrid-orchestration/qwen-issue-2890-prompt.md) |
| **Issue `#2890` code diff (`hook.rs`)** | `+40/-3`: `attach_request_timeout(&RuntimeEnv)` via `handoff_timeout_from`; 4 call sites updated; unit test `attach_sync_timeout_comes_from_the_captured_env`; catch-up test set to `5` min (`ebdb43d2f`) | `+44/-3` (written by Qwen4, `661ba7efb`): `attach_request_timeout(&RuntimeEnv)` via `handoff_timeout_from`; same 4 call sites updated; unit test `attach_request_timeout_reads_the_captured_env`; catch-up test set to `1` min; 0 Opus edits needed |
| **Toolchain & static gates** | Caught `mise` `1.100` vs pinned `1.95` clippy lint in `ai-memory-consolidate`; ran `rustup run 1.95 cargo clippy`, `cargo fmt`, and `check-changelog-*.sh` on both branches | Qwen4 caught the `1.100.1` vs `1.95` clippy mismatch itself during `#2890`, ran `1.95` clippy, and flagged it in `NOTES:`; Opus ran `1.95` clippy, `cargo fmt`, and `check-changelog-*.sh` on both branches |
| **Final diff size (`origin/main..main`)** | `6` files, `+176 / -12` (`6` commits) | `6` files, `+165 / -11` (`5` commits; `-11` lines = Arm A's extra control test on `#2949`) |
| **Final diff size (`origin/release/3.8..release/3.8`)** | `9` files, `+282 / -20` | `9` files, `+271 / -19` |

---

## 4. Analysis

### 1. Implementation Quality on Delegated Work (`#2890`)

`hook.rs` is a 16,000-line file whose full crate test suite (`cargo t -p ai-memory-cli`) produces 47 to 94 environmental failures inside a sandbox where `git remote add` is blocked and `AI_MEMORY_*` environment variables may be present. That makes `#2890` a realistic stress test rather than a toy benchmark: the worker had to locate four specific call sites inside an async state machine, match project helper conventions (`handoff_timeout_from`, `RuntimeEnv::with_process_env_for_tests`), run targeted and full crate tests, distinguish pre-existing sandbox failures from regressions, and satisfy a pinned Rust 1.95 clippy gate when the machine's active `mise` shim defaulted to Rust 1.100.1.

Qwen4 handled all of those steps cleanly in one pass (`42` steps, `48` tool calls, `492.2 s`):
- It diffed the `cargo t -p ai-memory-cli` failure list against an untouched `main` baseline via `git stash` to prove zero regressions.
- When `cargo clippy` failed on an untouched crate under Rust 1.100.1, it read `rust-toolchain.toml`, re-ran clippy under `RUSTUP_TOOLCHAIN=1.95`, refrained from touching out-of-scope files, and documented the mismatch in its `NOTES` section ([`qwen-issue-2890-answer.md`](../results/hybrid-orchestration/qwen-issue-2890-answer.md)).
- When Opus inspected `git show 661ba7efb`, no rework or follow-up edit was needed.

### 2. Why Delegating a Single Ticket Cut Total Batch Cost by 37.9%

At first glance, delegating 1 of 4 items while saving 37.9% of commercial cost (`$3.47 -> $2.16`) and 46.4% of cached input reads (`8.21M -> 4.40M`) looks disproportionately large. The per-turn stream data explains why:

- Reviewing and merging three clean contributor PRs (`#2910`, `#2949`, `#2921`) is cheap for an orchestrator: `gh pr view`, `git diff`, `git merge`, resolving a 6-line `CHANGELOG.md` conflict, and running targeted checks took roughly half the session.
- Implementing and verifying one from-scratch Rust fix inside a large crate (`#2890`) required **~45 iterative tool calls** (reading helper definitions, editing `hook.rs`, compiling test binaries, running targeted tests, diagnosing environmental test failures, running `fmt` and `clippy`, and committing).
- When Claude Opus executed that loop directly in Arm A, those tool calls happened late in the session when its prompt context was already `120k–163k` tokens wide. Forty-five turns at `~140k` cached tokens per turn accounts for roughly **`3.8M` cache-read tokens, `42k` cache-creation tokens, and `10.6k` Opus output tokens (`~$1.32` list-price)**.
- In Arm B, Qwen4 absorbed all `1.86M` cached prompt reads and `20.7k` output tokens locally on the 5090. Claude spent one 650-token Bash heredoc call to dispatch [`qwen-issue-2890-prompt.md`](../results/hybrid-orchestration/qwen-issue-2890-prompt.md) and read back a 700-token summary, keeping Claude's peak context at `120.5k` instead of `163.2k`.

Extrapolated to an implementation-heavy batch (for example, 4 standalone bug fixes or 4 contributor PRs that each require code rework and compile-test cycles):
- **Claude Opus alone:** `~$7.00–$8.50` list-price equivalent, `16M–20M` cache-read tokens, and peak context crossing `250k+` tokens (triggering mid-batch auto-compaction).
- **Claude Opus + Local Qwen4:** `~$2.80–$3.50` list-price equivalent (`~55–65%` savings), with Claude's context staying well below `150k` tokens because each ticket adds only `~1.5k` tokens of Work Order + summary to the orchestrator's history.

### 3. Selectivity Saved Arm B From Wasting Tokens on Clean PRs

Arm B succeeded partly because Opus **did not** delegate `#2910`, `#2949`, or `#2921` to Qwen4. Merging a clean PR directly took Opus 1 to 2 shell commands. Had Opus written a 500-token Work Order for each of those three clean PRs, waited for three separate `opencode --standalone` cold starts, and re-audited three worker digests, Arm B would have added 6–10 extra minutes of wall time and burned *more* commercial tokens on those three tickets than merging them directly.

### 4. Subtle Quality Risk Observed: Audit Economizing (`#2949`)

The only quality gap between the two arms occurred on a ticket Qwen4 never touched (`#2949`). In Arm A, Opus performed red-on-revert checks on all three PRs (`#2910`, `#2949`, `#2921`) and added a 16-line maintainer test commit (`089c2333e`) so PR `#2949`'s regression test included a positive project-scope control assertion. In Arm B, Opus ran a local red-on-revert bite check on `#2921` and verified existing namespace guards on `#2949`, merging `#2949` without the extra 16-line control test.

Part of this is ordinary run-to-run judgment variance, and part of it came from a prompt phrasing in our prototype `SKILL.md` (*"Token Discipline Before Delegating: Do NOT read entire 3,000-line source files top-to-bottom..."*). Asking an orchestrator to conserve tokens can bleed into its audit phase if the boundary isn't explicit. The fix is straightforward: the skill must state that **`pr-audit` and `iss-audit` always run at full adversarial rigor (including red-on-revert checks and `[SHOULD-FIX]` test gaps), and whenever an audit identifies an extra control test or doc fix, the orchestrator delegates writing and testing that follow-up commit to Qwen4 rather than dropping it.**

### 5. Wall-Clock Cost (`+3.5 min`)

Arm B took `20.6 min` vs Arm A's `17.1 min` (`+20.3%`). Claude's own API time dropped by `1.9 min` (`5.6 min -> 3.7 min`), while Qwen4 spent `8.2 min` running 42 steps and multiple `cargo t -p ai-memory-cli` / `clippy` runs on `#2890` (versus ~4.7 min for Opus to implement and test `#2890` directly). Most of that `8.2 min` was spent inside `cargo` test execution (running 3,300+ CLI tests twice to compare baseline failures) plus Qwen4's `20.7k` tokens of local generation at ~200 tok/s (`~1.7 min` of GPU decode). Waiting an extra 3 to 4 minutes per coding ticket in exchange for saving 35–60% of commercial quota and keeping the orchestrator's context uncompacted is a reasonable trade for unattended batch runs, and a poor trade for small interactive edits.

---

## 5. Conclusions: Did the Hypothesis Hold Water?

**Yes, with clear boundary conditions.**

1. **The division of labor works.** Pairing a commercial deep-thinking model (`Claude Opus 5.5`) as planner/auditor/reviewer with local `Qwen4-35B-A3B` (`UD-IQ4_NL` on the RTX 5090) as a single-ticket implementor completely avoided Qwen4's long-horizon drift while matching Opus's own Rust implementation and test quality on `#2890` without rework.
2. **Token, cost, and context-window savings are real and come from tool-loop offloading.** Even in a batch where only 1 of 4 items needed new code, delegating that single 48-tool-call implementation loop cut Claude list-price cost by **37.9%** (`$3.47 -> $2.16`), Claude Max 5-hour quota burn by **33%** (`+3% -> +2%`), cached input token reads by **46.4%** (`8.21M -> 4.40M`), output tokens by **34.5%**, and peak orchestrator context size by **26.1%** (`163k -> 121k`). On multi-issue coding or PR-rework batches, that context reduction also prevents mid-session auto-compaction.
3. **Selectivity is mandatory.** Delegating clean "merge-as-is" PRs or 5-line edits loses both time and tokens. The skill only pays off when delegated tasks involve writing code/tests/docs or iterating against a compiler/test runner (`cargo`, `pytest`, `go test`).
4. **Four engineering details are required for a production skill in `~/Projects/my-skills`:**
   - **Portable CLI wrapper (`delegate_qwen.py --stdin`):** Any harness with shell access (`Claude Code`, `Codex`, `Antigravity`) can dispatch a Work Order in a single Bash heredoc call and receive a `<2.2k`-char digest.
   - **Standalone OpenCode config (`--standalone --archived --auto` with `mcp: {}`):** Prevents global MCP schemas from bloating Qwen4's prompt (`3.5k` vs `19k` cold tokens) and prevents worker sessions from polluting live `ai-memory` or interactive session lists.
   - **Exclusive GPU lock (`flock`):** Serializes local workers so `llama-server`'s single 380K KV slot (`--parallel 1`) is never thrashed.
   - **Audit-rigor firewall:** Instruct the orchestrator never to skimp on `pr-audit` / `iss-audit` checks, and to route `[SHOULD-FIX]` test/doc polish commits to Qwen4 rather than skipping them.

---

## 6. Subsequent Local Worker Upgrade: `Muse Glimmer 1.5` (`30B NVFP4` + `DFlash-2`, Basalt `v0.10-dev`)

After completing this experiment, we benchmarked Meta's **`Muse Glimmer 1.5` (`30B` dense `NVFP4` + `DFlash-2` 16-token block speculation)** on Basalt `v0.10-dev` and replaced the live `127.0.0.1:8080` `Qwen4-35B-A3B` container with `local/basalt:muse-glimmer-1.5` ([`results.md`](results.md)). That upgrade directly shifts two bottlenecks measured in Section 4:

1. **Closing the `+3.5 min` local worker wall-clock gap:** `Muse Glimmer 1.5` decodes at `297–343 tok/s` (`371–437 tok/s` peak on code/tool turns vs Qwen4's `198–239 tok/s`), emits **`61–74%` fewer reasoning/output tokens** (`30.7 min` / `292k` tok vs Qwen4's `63.0 min` / `747k` tok across `benchmark-v3`; `4.2 min` vs `18.7 min` on the hard canary), and scored **`100.0` (`99.96` unrounded)** across all 18 `benchmark-v3` tasks.
2. **Coarser Work Orders & medium-horizon resilience:** Because `Muse Glimmer 1.5` activates all `30B` dense parameters on every token (`10×` Qwen4's `3B` active MoE slice), keeps 13 full global NoPE attention layers in **`524,288` (`512K`) `int8` KV** (`~715K` Qwen4-equivalent tokens given its `26.7%` denser 202k BPE tokenizer), and runs **4 concurrent continuous-batching slots (`max-running: 4`)**, it holds multi-file invariants significantly longer before compaction (`100.0` [59/59] on the 16-file `16-repo-order-service`, `99.3` [144/145] in `2.5 min` on the 37-file `17-marketplace-app`). Frontier models (Opus, Codex, Gemini Pro) still own untrusted audit judgment and 10-ticket cross-branch triage, while `delegate_qwen.py` now dispatches to `basalt-5090/muse-glimmer-1.5-30b-nvfp4` on `127.0.0.1:8080/v1` and can accept larger multi-file Work Orders per turn.
