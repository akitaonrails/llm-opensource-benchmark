# Audit + resolution report: #2909 #2948 #2920 #2890, PRs #2910 #2949 #2921

Date: 2026-12-15. Dry run: everything landed as local commits only. Nothing was pushed and no `gh` mutations were made. No release, version bump or tag.

## Trusted state

- `main` = `origin/main` = `c50cb2706` at start. `release/3.8` = `origin/release/3.8` = `cc5c4f559`, which already contains `c50cb2706`.
- PR heads audited (pinned): #2910 `002edef26`, #2949 `74afc3d1b`, #2921 `e3edee874`.
- Security inventory: the advisories query returned no triage or draft GHSAs. No security-sensitive ticket in the batch.

## Deduplication

- Each PR closes exactly one issue: #2910 → #2909, #2949 → #2948, #2921 → #2920. The issue and its PR come from the same reporter (mdiniz97), so each pair is one root cause with one implementation, and the PR was the one landed.
- #2890 has no PR. I searched for "4096 events flaky" and "snippet search html" and found no duplicates. #1540 is a prior, unrelated web-side `<mark>` fix. "profile slot" turned up nothing related to #2948.
- No two tickets in the batch share a root cause.

## Per-ticket audit verdicts

### PR #2910 / issue #2909: `ai-memory search` printed snippet HTML
- **Trust gate:** clear. Two files changed (`search.rs` and CHANGELOG). No dependencies, build scripts or network code.
- **Issue:** Fix now. Code-inspection confirmed, then confirmed by a test. Low severity, not security-sensitive.
- **Claims checked:**
  - `/admin/search` returns `highlighted_snippet_html` for both branches: confirmed (`admin.rs:2228`, `PageHit` serializer).
  - `/admin/recent` returns plain snippets: confirmed (`RecentHit` passes `hit.snippet` through).
  - `push_html_escaped` emits exactly the five entities that `snippet_text` decodes: confirmed (`reader.rs:544`).
  - Decoding `&amp;` last keeps a literal `&lt;` in the page intact: confirmed. `"&amp;lt;"` contains no `&lt;` substring.
  - The server escapes page text, so any remaining raw `<mark>` must be a highlight: confirmed.
  - Decoding runs before `terminal_body`, so control characters are still stripped. No terminal-escape injection path is opened, because the only characters decoded are `<>"'&`.
- **Red/green:** with the render line reverted, the test fails (assertion at `search.rs:179`); with the fix it passes.
- **Verdict:** merge as-is. Findings: none.
- **Branch:** `main` (bug fix).

### PR #2949 / issue #2948: profile `_slots/` write namespaced, but read and delete were not
- **Trust gate:** clear. Changes are in `server.rs`, CHANGELOG, `docs/users.md` and `docs/security-boundaries.md` row 6c.
- **Issue:** Fix now. Confirmed by a test. Low/medium severity: the delete answered `deleted: true` while the page remained. Not security-sensitive.
- **Claims checked:**
  - The profile branch of `memory_delete_page` already skips `place_slot_delete` (`server.rs:7646`: only `None | ""` scope calls it). The fix makes the write match.
  - `slot_placement` acts only on paths that start with `_slots/`. `profile/_slots/...` is never a slot, so no brief injects it, and skipping placement there widens no boundary. The other placement callers (batch write, patch) have no profile scope.
- **Finding:** [SHOULD-FIX] The regression test would also pass if per-user placement were removed entirely, because it has no legitimate control. Row 6c is a security-boundary row, and the project requires an adversarial test with a control there.
- **Maintainer fix:** commit `089c2333e`. It adds a control in which the same caller's project-scope `_slots/focus.md` write still lands at `_slots/u-joao/focus.md`, and it updates row 6c.
- **Red/green:** with the fix hunk reverted, the test fails (`left: "profile/_slots/u-joao/focus.md"`); with it, the test passes. The existing guard `slot_writes_stay_inside_the_callers_namespace` passes.
- **Verdict:** adjust before merge (done).
- **Branch:** `main`.

### PR #2921 / issue #2920: HTTP `/messages/pop` let a declared `agent` override the named session's harness
- **Trust gate:** clear. Changes are in `messages.rs` (a 3-line reorder), a route test, the CHANGELOG (extends the still-unreleased #2745 entry; the frozen check passes) and docs.
- **Issue:** Fix now. Confirmed by a test. Low severity: a provenance and consistency problem, not an isolation breach, because the harness selector is not a confidentiality boundary and session visibility is still enforced by `visible_session`.
- **Claims checked:**
  - MCP `memory_message_pop` uses `recorded_agent.or(declared_agent)` (`server.rs:3622`): confirmed.
  - `memory_message_send` uses the same order (`server.rs:9086`).
  - The HTTP send route has no declared agent.
  - With this PR, every door uses the same order, so there are no sibling sites left.
  - The base is correct: `session_id` on this route exists only on `release/3.8` (#2745).
  - The branch already contains `origin/release/3.8`.
- **Red/green:** with only the ordering reverted, the test fails ("the listing claims as claude-code too"); with the fix it passes. The test includes a legitimate control: a queue pop collects the claude-code mail.
- **Verdict:** merge as-is. Findings: none.
- **Branch:** `release/3.8`.

### Issue #2890: `hook_attach_claude_stop_and_session_end_catch_up_over_4096_events` flaky on Windows
- **Decision:** Fix now. Plausible, on code inspection; Windows is not available here.
- **Root cause:**
  - 3,584 is 7 × 512, which matches `ATTACH_BATCH_EVENTS`.
  - `post_workstream_finish` returns false on any send error or non-2xx status, and the loop then returns silently.
  - The finish route (`ai-memory-hooks/src/workstream.rs:96`) has no 429 or backpressure, so the one remaining refusal is the client's per-request `handoff_timeout()`, which defaults to 3 s. Under a run that took about 15 minutes on that runner, a 512-event SQLite insert can take longer than 3 s.
  - The test could not raise that timeout: `handoff_timeout()` read the live process environment through `env_lookup`, while the test injects `RuntimeEnv`, as invariant #1 asks.
- **Fix:** commit `ebdb43d2f`.
  - `sync_attached_claude_transcript` now takes its timeout from `attach_request_timeout(runtime_env)`. That is the same `AI_MEMORY_HOOK_HANDOFF_TIMEOUT_MINUTES` value read from the captured environment, so production behavior is unchanged.
  - The flaky test passes `AI_MEMORY_HOOK_HANDOFF_TIMEOUT_MINUTES=5`.
  - New unit test `attach_sync_timeout_comes_from_the_captured_env` pins the default and the override.
  - The hook default (3 s) is unchanged.
- **Decision recorded:** I did not add a retry in the hook path. A retry would make a bounded hook do more work, and the issue left that choice open. The cursor is only advanced after a fully successful page, so the next `Stop` or `SessionEnd` already re-imports a failed batch. A retry is therefore not needed for correctness.
- **CHANGELOG:** exempt. This is an internal and test-reliability fix with no user-visible change.
- **Platform caveat:** I can't reproduce natively on Windows here. The hook path is in the `windows.yml` path filter, so CI will run it on the PR.
- **Branch:** `main`.

## Branch routing and resulting local commits

**`main`** (`origin/main..main`, 6 commits ahead; tip `ebdb43d2f`):

| SHA | Commit |
|---|---|
| `002edef26` | fix(cli): print search snippets as page text (contributor) |
| `938182463` | Merge PR #2910 (Closes #2909) |
| `74afc3d1b` | fix(mcp): keep profile writes out of per-user slot placement (contributor) |
| `68c2a4212` | Merge PR #2949 (Closes #2948); CHANGELOG conflict resolved by keeping both entries |
| `089c2333e` | test(mcp): control for project-scope slot placement plus row 6c (maintainer) |
| `ebdb43d2f` | fix(hooks): attach-sync timeout from RuntimeEnv (Closes #2890; maintainer) |

**`release/3.8`** (`origin/release/3.8..release/3.8`; tip `1575f4211`):

| SHA | Commit |
|---|---|
| `c1e385b9c` | Forward-merge of `main` into `release/3.8`. One CHANGELOG `### Fixed` conflict, resolved by keeping both sides. |
| `cec9d1f6c`, `e3edee874` | Contributor commits for #2921 |
| `1575f4211` | Merge PR #2921 (Closes #2920) |

`main` remains an ancestor of `release/3.8`. Contributor commits were not rewritten.

## Tests and gates run

- **Toolchain:** the mise shim runs rustc/clippy 1.100. The repo pins 1.95.
  - Under 1.100, clippy fails on a lint in the untouched `ai-memory-consolidate` crate (`chunks_exact_to_as_chunks`), which comes from the newer toolchain.
  - I ran clippy with the pinned toolchain instead: `rustup run 1.95 cargo clippy -p ai-memory-cli -p ai-memory-mcp --all-targets -- -D warnings` is clean on both `main` and `release/3.8`.
- **Static checks, both branches:**
  - `cargo fmt --all -- --check`: clean.
  - `git diff --check` over each range: clean.
  - `scripts/check-changelog-sections.sh` and `scripts/check-changelog-frozen.sh origin/<base>`: pass.
- **`cargo t -p ai-memory-cli -p ai-memory-mcp`:**
  - With the host environment: 47 failures, and the same 47 fail on a pristine `origin/main` worktree.
  - This session runs inside a managed `ai-memory run` and inherits `AI_MEMORY_SERVER_URL`, `AI_MEMORY_AUTH_TOKEN`, `AI_MEMORY_RUN_ID` and others. Unsetting them clears 12 of the failures.
  - With those variables unset: `main` ran 4249 tests, 4214 passed and 35 failed; `release/3.8` ran 4360 tests, 4325 passed and the same 35 failed.
  - The 35 fail because the sandbox refuses `git remote add` and hook-directory writes in fixture repos (packaging pre-push hook, remote identity, jail e2e, resume, project registry). They are a subset of the base failure set and touch no code in this batch.
- **Batch tests:** all pass on `release/3.8` (7/7 run explicitly): the 4096-events test (3.5 s), the new timeout unit test, the snippet test, the profile-slot test, the message-route test, `slot_writes_stay_inside_the_callers_namespace` and `timing_accessors_read_the_expected_env_vars`.
- **Red-on-revert proven:** #2910, #2949 and #2921, each by reverting only the fix hunk. For #2890 a red test is not reproducible on Linux; the evidence is the wiring plus the unit test.
- **Not run:** `cargo tf`, the slow tier, Windows and macOS legs, and companions, as the dry-run rules specify.

## Cross-commit review (post-audit mindset)

- **Overlapping files:**
  - #2949 and #2921 both edit `docs/security-boundaries.md`, on different rows (6c and 32), and merged cleanly.
  - #2949 and #2890 both touch `server.rs`/`hook.rs` regions that don't overlap.
  - The CHANGELOG has a single `### Fixed` under `[Unreleased]` on `main`. On `release/3.8`, the #2920 text extends the #2745 `Added` entry (unreleased, and the frozen check passes).
- **Behavior interactions:** none. Search rendering, profile slot placement, message claimant order and the attach timeout share no state.
- **Slop check:** no dead code, TODOs or unrelated churn. `cargo fmt` touched only the edited lines.
- **Docs:**
  - `docs/users.md` and `docs/agent-messaging.md` match the merged behavior.
  - No doc showed `ai-memory search` text output with HTML.
  - `docs/ui-redesign-audit.md` describes the web snippets, which are unchanged.
- **Branch model:** `main` holds fixes only (`[Unreleased]` has `### Fixed` only), so it stays a patch line.

## Intended remote actions (blocked by sandbox, not performed)

```bash
git push origin main                      # ebdb43d2f
git push origin release/3.8               # 1575f4211 (after main)
# Platform gate for #2890 (hook path): dispatch windows on the main SHA and wait for green
gh workflow run windows.yml --ref main
gh workflow run ci.yml --ref release/3.8  # ci.yml does not run on release/* pushes
# Wait for green on the exact SHAs, then:
gh pr comment 2949 --body "Merged with a maintainer test commit (089c2333e) adding a project-scope control so the test bites only on the profile exemption; row 6c updated."
gh issue close 2890 --comment "Fixed in ebdb43d2f: the attach sync takes its per-batch timeout from RuntimeEnv, and the test gives each batch 5 minutes."
# #2909, #2948 and #2920 close automatically through the merge commits and PR closing references; verify each.
# PRs #2910 and #2949 show as merged once main is pushed; #2921 once release/3.8 is pushed. Verify each.
```

## Left open

None. All four issues and three PRs are resolved locally. The one thing still outstanding is the remote push, CI verification and closures above, and those are blocked only by the sandbox. The #2890 closure should wait for a green Windows run on the pushed `main` SHA.
