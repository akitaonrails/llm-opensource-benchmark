# Batch audit + resolution report (dry run, no release)

Batch: issues #2909, #2948, #2920, #2890; PRs #2910, #2949, #2921.
Mode: `local-qwen-worker`. Claude did the audits, routing, merges, conflict resolution and review. Local Qwen4 implemented #2890 (one sequential work order, 492 s, session `ses_d84786888ffeq4rsxNA3gwGXqI`).

## Deduplication (issue to PR)

| Issue | PR | Relationship |
|---|---|---|
| #2909 search prints snippet HTML | #2910 | PR closes the issue, same author, same fix the issue proposed |
| #2948 profile `_slots/` write vs read/delete path | #2949 | PR closes the issue |
| #2920 `/messages/pop` declared agent overrides session harness | #2921 | PR closes the issue |
| #2890 flaky Windows attach catch-up test | none | fixed by a maintainer commit (Qwen) |

None of the tickets overlap. The changes touch separate files and functions: `search.rs` render, `server.rs` write path, `messages.rs` `claimant`, and `hook.rs` attach sync.

## Per-ticket audit verdicts

### #2909 / PR #2910: APPROVE, merged unchanged (main)
- Claim verified. `render_text` passed the HTML snippet straight to `terminal_body`. Both server branches emit `push_html_escaped` output (`& < > " '`) with `<mark>` highlights.
- `snippet_text` strips `<mark>`/`</mark>` first and then decodes the five entities, with `&amp;` last. A literal `<mark>` in page text is stored as `&lt;mark&gt;`, so it is not stripped. `&amp;lt;` decodes to `&lt;` and goes no further. `terminal_body` runs after decoding, so control-character stripping still applies. HTML escaping emits no numeric entities except `&#39;`, so decoding cannot introduce an escape sequence.
- `--json` keeps the HTML. The round-trip test runs against `highlighted_snippet_html`/`plain_snippet`.
- No prompt injection, supply-chain or hostile content. The CHANGELOG `### Fixed` entry is present. Base `main` is correct because this is a fix.

### #2948 / PR #2949: APPROVE, merged unchanged (main)
- Claim verified. `place_slot_write` ran before the `profile/` prefix was added. `memory_delete_page`'s profile branch already skips `place_slot_delete`, so only the write disagreed.
- Sibling sweep: `memory_write_pages_batch` has no profile scope, and `memory_patch_page` accepts only `scope: "global"`. Neither needs a change. Global writes keep slot placement, which is unchanged and correct.
- Security: the profile project is the operator's own, and `profile/_slots/…` is never injected as a slot. Skipping placement does not widen what reaches anyone's session. The security-boundaries row 6c update and the users.md note are accurate.
- Base `main` is correct (fix; the bug is present on both branches).

### #2920 / PR #2921: APPROVE, merged unchanged (release/3.8)
- Claim verified. `claimant` used `declared_agent.or(session agent)`. `memory_message_pop` (server.rs ~3622) uses the recorded session agent first.
- The fix reverses the order in the shared helper, which also covers the `claimable_only` listing. The PR merged `release/3.8` back into its branch instead of force-pushing. That merge commit was inspected and carries no unrelated changes.
- Base `release/3.8` is correct: `session_id` on this route exists only there (#2745). The CHANGELOG edit is an amendment to the still-unreleased #2745 entry, and the frozen check passes.
- **Bite check (run locally):** with the old order restored, `a_named_session_claims_as_its_recorded_harness` fails ("the listing claims as claude-code too"). With the fix it passes. Security-boundaries row 32 is updated.

### #2890: FIX (maintainer commit, main)
- Root cause: `sync_attached_claude_transcript` posts each 512-event batch with `handoff_timeout()` (3 s, read from the live process env). The injected `RuntimeEnv` was ignored, so the test could not raise the timeout. 3,584 events is exactly 7 × 512, which means the 8th finish POST failed. `workstream_router` has no backpressure or 429 path (checked by grep), so a timeout under load is the only plausible cause.
- Fix: a new `attach_request_timeout(&RuntimeEnv)` reads `AI_MEMORY_HOOK_HANDOFF_TIMEOUT_MINUTES` from the captured env. All four requests in that function use it (the poll and three finish sites). Production behaviour is unchanged because `RuntimeEnv::from_process` captures the whole process env. This is also more in line with invariant #1.
- The test injects a 1-minute timeout. A new unit test `attach_request_timeout_reads_the_captured_env` checks the 3 s default and the 120 s override.
- No CHANGELOG entry: the change is test-only plus internal plumbing with no user-visible effect.
- Not done, possible follow-up: the issue also suggested logging why `post_workstream_finish` returns false. I left that out on purpose, because hook stderr is shown to the user in some harnesses. A refused batch is retried on the next Stop, since the cursor does not advance.

## Branch routing and local commits

**main** (`origin/main` c50cb2706 → `661ba7efb`):
- `002edef26` fix(cli) search snippets (PR #2910 head)
- `f4f6a07b5` Merge pull request #2910 (Fixes #2909)
- `74afc3d1b` fix(mcp) profile slot write (PR #2949 head)
- `02a1ab352` Merge pull request #2949 (Fixes #2948). I resolved a CHANGELOG conflict by keeping both entries.
- `661ba7efb` test(hook) attach request timeout (Fixes #2890), by Qwen, reviewed

**release/3.8** (`origin/release/3.8` cc5c4f559 → `8839d643f`):
- `1fe5c00dc` Merge branch 'main' into release/3.8. This is the forward merge, per the branch model. I resolved the CHANGELOG conflict by appending main's Fixed entries after release's, with blank-line separators to match that section's style.
- `8839d643f` Merge pull request #2921 (Fixes #2920), a clean merge

`main` stays an ancestor of `release/3.8`. I checked that the #2949 change landed correctly in release's `write_page_in_scope_with_trust`.

## Tests and gates run

- `cargo fmt --all -- --check`: passes on both branches.
- `cargo clippy -p ai-memory-cli -p ai-memory-mcp --all-targets -- -D warnings` with the **pinned 1.95** toolchain: passes on both branches. The mise shim ignores `RUSTUP_TOOLCHAIN` and runs 1.100.1, which fails on the untouched `ai-memory-consolidate` (`clippy::chunks_exact_to_as_chunks`, `auto_improve_schedule.rs:756`). That failure exists on main already and is not caused by this batch.
- `cargo t -p ai-memory-mcp`: main 1000/1000 passed, release/3.8 1039/1039 passed.
- `cargo t -p ai-memory-cli` on release/3.8: 3274 passed, 47 failed. A baseline run on untouched `origin/release/3.8` in a separate worktree produced an **identical** list of 47 failures, so they are environmental (git identity and remote config, the pre-push hook, `jail_toggles_e2e`, and similar). There are no regressions. On main, Qwen reported a failure set identical to the clean main baseline.
- `cargo t -p ai-memory-cli -E 'test(/search|attach/)'` on main: 35/35 passed, including the new #2910 and #2890 tests.
- `git diff --check`, `scripts/check-changelog-sections.sh`, `scripts/check-changelog-frozen.sh origin/<base>`: all pass on both ranges.
- The #2921 bite check is described above.

## Cross-commit review (pr-post-audit mindset)

- `origin/main..main`: 6 files, +165/−11. `origin/release/3.8..release/3.8`: 9 files, +271/−19. Every hunk maps to one of the four tickets, and nothing stray is included.
- Interactions: none. Security-boundaries rows 6c and 32 are edited separately and do not conflict.
- Docs and CHANGELOG are complete for the three user-visible fixes. The #2890 change is exempt.
- The working trees are clean and the temporary worktree has been removed.

## Intended remote actions (blocked by the sandbox, not executed)

```
git push origin main            # 661ba7efb
git push origin release/3.8     # 8839d643f
gh issue close 2909 2948 2920 2890 (auto-closed by the Fixes trailers once pushed; comment with the SHA)
gh pr comment 2910/2949/2921 "Merged locally as <merge sha>, thanks"  (PRs show as merged once pushed)
gh workflow run ci --ref release/3.8   # ci.yml does not run on pushes to release/*
gh workflow run windows --ref main     # #2890 touches a Windows-sensitive test; confirm the flake is gone
```

No version bump, tag or release, as instructed.
