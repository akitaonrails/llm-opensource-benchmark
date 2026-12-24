# llm-opensource-benchmark

**Which local open-weight model and quantization should I run for coding agents?**

This repo benchmarks **Muse Glimmer 1.5** (`meta-models/Muse-Glimmer-1.5-30B-NVFP4` / `jesdga/Muse-Glimmer-1.5-Basalt`, Meta's 29.6B dense multimodal Transformer + DFlash-2 16-token block drafter, Apache 2.0), **DeepSeek-V4.1-Flash-1214** (`florian862-art/DeepSeek-V4.1-Flash-1214-STQ-Basalt` `STQ-1.750bpw-v2`, DeepSeek's 763B total = 551.9B 384-expert top-6 MoE + 196.6B 2-layer NVMe-streamed Engram + DSpark drafter + BF16 vision, MIT), **Qwen4-35B-A3B** (`unsloth/Qwen4-35B-A3B-GGUF` `UD-IQ4_NL` on mainline `llama.cpp`, and `strata-engine/Qwen4-35B-A3B-Strata` `Balanced` on Strata `v0.2.26`; 35B total / 3B active + 2B MTP + 20B CPU Engram), **Qwen3.8 Flash-Next** (Stock Q2_0, IQ3_XXS, IQ3_S, UD-Q4_K_XL, plus **Looped Qwen3.8 Flash-Next `T=2`** via `sliderforthewin/Looped-Qwen3.8-Flash-Next`), and **Inkling 2 Mini** (Thinking Machines Lab's 26.4B / 3.4B-active looped MoE transformer, native NVFP4/MXFP8) on two home machines, using [opencode](https://opencode.ai) as the coding agent. The models are served by [Basalt](https://github.com/jesdga95/basalt) (Blackwell `sm_120` engine on the 5090, up to `v0.11.0`), mainline [`llama.cpp`](https://github.com/ggml-org/llama.cpp), and the Strata inference engine (`Niko1221/Strata` up to `v0.2.26`, plus `alesha-pro/Strata` for `--loop-adapter`):

| Machine | GPU memory | Notes |
|---|---|---|
| RTX 5090 desktop | 32 GB VRAM | 4 GB always kept free for the desktop |
| AMD Strix Halo (headless) | 64 GB VRAM + 31 GB GTT | whole GPU available |

## Where the local stack lives

Engines, weights and serving state are **not** part of this repository. They live
in `~/Projects/local-llm` (separate repo, `akitaonrails/local-llm`):

| Path | Contents |
|---|---|
| `local-llm/basalt/` | Live hardened Basalt `v0.11.0` container (`local/basalt:muse-glimmer-1.5` on `127.0.0.1:8080`) serving both `Muse Glimmer 1.5` and `DeepSeek-V4.1-Flash-1214` |
| `local-llm/basalt-v0.10-muse/` | Basalt `v0.11.0` (`sm_120` + AVX-512, `-DBASALT_MODELS="museglimmer;deepseek41"`) checkout and build |
| `local-llm/llamacpp/` | Retired `llama.cpp` Compose recipe (`profiles: ["manual"]`) |
| `local-llm/llama.cpp/` | Mainline `llama.cpp` CUDA (`sm_120`) build for `Qwen4-35B-A3B` |
| `local-llm/strata/` | Retired serving state plus the comparison run configs |
| `local-llm/models/` | Shared model archive (`/mnt/data/strata-models` is a compatibility symlink) |

The drivers read `LOCAL_LLM` (default `~/Projects/local-llm`), `BASALT_DIR`,
`BASALT_PY` and the per-variant configs from there. This repository owns only
the harness, configs and results.

## Goals

1. **Speed.** Measure how fast each version writes output, how fast it reads long prompts, and how long you wait for the first token. These are the numbers that decide whether an agent feels usable.
2. **Coding quality.** Find out whether lower-bit versions write worse code in a realistic multi-turn agent session with long context and changing requirements.
3. **Fair grading.** Grade with hidden tests in a sandbox the model can't escape or peek out of, so a high score means working code.

## Results at a glance

### Strata

| Model / Version | 5090 output | 5090 first token (32k prompt) | Strix output | Hard coding test (5090) |
|---|---|---|---|---|
| Qwen3.8 Q2_0 | 245–270 tok/s | 7 s | 55–65 tok/s | 100 / 100 / 100, avg 7.1 min |
| Qwen3.8 IQ3_XXS | 200–240 tok/s | 8 s | 50–57 tok/s | — |
| Qwen3.8 IQ3_S | 160–210 tok/s | 7 s | 47–51 tok/s | 100 / 100 / 100, avg 12.0 min |
| **Looped Qwen3.8 IQ3_S (`T=2`)** | **82–96 tok/s** | **10.1 s** | — | **100 / 100 / 100, avg 16.4 min (`-37%` tok); `99.3` on `v3` (`-59%` tok)** |
| Qwen3.8 UD-Q4_K_XL | 44–52 tok/s | 19 s | did not fit | did not fit |
| Inkling 2 Mini SQ-20 (`0.1.69`/`0.1.67`) | 110–154 tok/s | 5.1 s | 14–25 tok/s (51 s TTFT) | — |
| `Qwen4-35B-A3B Balanced` (`v0.2.26` / `0.1.74`) | 112–162 tok/s | 14.9 s (`2,845 tok/s`) | 43–44 tok/s (100.5 s TTFT) | 100 / 96.1 / 100, avg 32.1 min |

### Mainline `llama.cpp` (5090 & Strix Halo)

| Model / Version | 5090 output | 5090 first token (32k) | Strix output | Strix first token (32k) | Hard coding test (5090) | `benchmark-v3` (5090) |
|---|---|---|---|---|---|---|
| **`Qwen4-35B-A3B UD-IQ4_NL` (`draft-mtp`)** | **198–239 tok/s** | **5.1 s** (`8,300 tok/s`) | **45–65 tok/s** (`~34` @ 101k) | **43.5 s** (`974 tok/s`, `0.25 s` cached) | **100 / 100 / 100, avg 18.7 min** | **`99.9 / 100` (63.0 min, 0 timeouts)** |

### Basalt (5090 only)

| Model / Version | Output | First token (32k prompt) | RAM offload | Hard coding test | `benchmark-v3` (18 tasks) |
|---|---|---|---|---|---|
| **`Muse Glimmer 1.5 30B` (`NVFP4` + `DFlash-2`, v0.10/v0.11)** | **297–343 tok/s** (`437` peak) | **2.9 s** (`10.6k tok/s`, `0.12 s` cached) | **0 GB (9.5 GiB VRAM free)** | **100 / 100 / 100, avg 4.2 min** | **`100.0 / 100` (`99.96`, 30.7 min, 292k tok)** |
| **`DeepSeek-V4.1-Flash-1214 763B` (`STQ-1.750bpw-v2`, v0.11.0)** | **15–23 tok/s** (`32–43` code peak) | **31.8 s** (`973–1015 tok/s`, `1.28 s` cached) | **~34–42 GB RAM + NVMe** (`4.5+ GiB` VRAM free) | **100 / 100 / 100, avg 42.7 min (`55.7k` tok)** | **`99.9 / 100` (`99.88`, 172.1 min, 239k tok)** |
| **Inkling 2 Mini (`NVFP4-MX8`, v0.5.7)** | **250–346 tok/s** | **2.1 s** | **0 GB (6.6 GiB VRAM free)** | **100 / 100 / 100, avg 9.8 min** | `94.3 / 100` (34.1 min, 772k tok) |
| **Qwen3.8 Q2_0 (v0.2.1)** | **377–400 tok/s** | **4.9 s** | ~30 GB | **100 / 100 / 100, avg 5.5 min** | — |
| Qwen3.8 IQ3_S (v0.2.1 / v0.5.7) | 223–231 tok/s | 5.2 s | ~42 GB | 100 / 96* / 100, avg 9.1 min | `98.4 / 100` (76.3 min, 680k tok) |

\* All 36 hidden tests passed. The 4 points were lost to a false alarm in the snooping check; see [results](docs/results.md#hard-canary-on-basalt-5090-3-runs-each).

**Recommendation on the 5090: serve BOTH `Muse Glimmer 1.5` (`30B` dense `NVFP4` + `DFlash-2`) and `DeepSeek-V4.1-Flash-1214` (`763B` `STQ-1.750bpw-v2` + `DSpark`) on demand through one Basalt `v0.11.0` router (`max-loaded-models: 1`, `lazy: true`) so you can pick either model per task in OpenCode.**
- **Daily driver — `Muse Glimmer 1.5 30B` (`100.0 / 100` [`99.96`] on `benchmark-v3` in `30.7 min`, `100 / 100 / 100` hard canary in `4.2 min` avg, `0 GB` RAM offload):** **`5.6×` to `10×` faster in end-to-end wall-clock** than 3-tier DeepSeek (`297–343 tok/s` canary decode, `437+ tok/s` on tool turns, `10.6k tok/s` prefill, image + video vision), making it the clear default for interactive development, rapid edit-test loops, and `/local-llm` Work Order delegation.
- **Heavyweight 763B deep thinker — `DeepSeek-V4.1-Flash-1214` (`STQ-1.750bpw-v2` on Basalt `v0.11.0`, `99.9 / 100` [`99.88`] on `benchmark-v3`, `100 / 100 / 100` hard canary):** solved **17 of 18 `benchmark-v3` tasks at `100.0`** (joining `Muse Glimmer 1.5` as the **only two local models ever to solve `16-repo-order-service` at `100.0` [59/59]**, plus `97.9` [142/145] on `17-marketplace-app`) while generating **`238.6k` output tokens across `126` total requests (`7.0` requests/task avg; `10.6k` tokens on the quality canary)** — **the fewest tokens and fewest tool-call turns of any local model tested** (`-18%` fewer tokens than Glimmer, `-68%` fewer than Qwen4). Even at `15–23 tok/s` canary decode (`32–43 tok/s` on structured code edits at `97.7k` context with `route-prior: 0.1` + `route-tail-skip: 5` and `93%` DSpark acceptance), its 763B first-shot reasoning beat Glimmer `3.2×` in wall time on `08-perf-rangesum` (`260 s` / `9` reqs vs `837 s` / `45` reqs), uses only **`992 bytes/token`** in `fp8` MLA KV (`0.48 GiB` at `512K` context), and **fits alongside heavy desktop GPU workloads (`10+ GiB` used by games/Blender/Godot)** because its base GPU trunk + drafter needs only `~11.0 GiB` VRAM and sizes its GPU expert cache dynamically to whatever VRAM remains above `vram-reserve-mib: 4608`.
- **Other tested models:** `Qwen4-35B-A3B UD-IQ4_NL` (`99.9 / 100` [`99.87`], `63.0 min`, `747k` tok) remains #1 on AMD Strix Halo, Looped Qwen3.8 `IQ3_S` (`99.3`) is #4, Stock Qwen3.8 `IQ3_S` (`98.4`) is #5, and Inkling 2 Mini (`94.3`, `34.1 min`) is #6.
- **`Muse Glimmer 1.5 30B` (`jesdga/Muse-Glimmer-1.5-Basalt` `NVFP4` + `DFlash-2` on Basalt `v0.10-dev` `3119e43`, Apache 2.0):** scored **`100.0 / 100` (`99.96` exact mean = `1,799.3 / 18`)** across all 18 `benchmark-v3` tasks (**17/18 perfect `100.0`s** — the **first model ever to solve `16-repo-order-service` at `100.0` [59/59]**, plus **`99.3` [144/145]** on `17-marketplace-app` in `2.5 min` vs Qwen4's `11.5 min`, missing only **1 single subtest across the entire 18-task suite** with **0 timeouts**), finished **`2.05×` faster than Qwen4** (`30.7 min` vs `63.0 min`, and even faster than Inkling 2 Mini's `34.1 min`) using **`61%` fewer output tokens** (`292k` vs `747k`), swept the 64k 4-turn hard canary at **`100 / 100 / 100` in `4.2 min` avg** (**`4.4×` faster** than Qwen4's `18.7 min` and **`2.3×` faster** than Inkling 2 Mini's `9.8 min`), and sustains **`297–343 tok/s`** decode (`up to 437 tok/s` on tool turns, `10,586 tok/s` 32k prefill, `0.12 s` cached TTFT) in just `16.3 GiB` VRAM (**`9.51 GiB` free VRAM**, `0 GB` RAM offload).
- **`Qwen4-35B-A3B UD-IQ4_NL` (`unsloth/Qwen4-35B-A3B-GGUF` on mainline `llama.cpp`) vs. `Strata v0.2.26` (`Balanced.strata`):** on mainline `llama.cpp`, Qwen4 scored **`99.9 / 100`** across all 18 `benchmark-v3` tasks (**16/18 perfect 100s**, **98.3** on `16-repo-order-service` [58/59], **99.3** on `17-marketplace-app` [144/145], **0 timeouts and 0 nudges** in `63.0 min`), swept `100 / 100 / 100` on the 64k 4-turn hard canary (`18.7 min` avg), and sustains `198–239 tok/s` decode (`8,300 tok/s` 32k prefill, `0.13 s` cached append TTFT) on the 5090, plus `45–65 tok/s` decode (`974 tok/s` prefill, `0.25 s` cached, `38.1 min` quality canary) on Strix Halo. Testing **`Strata v0.2.26`** (`strata-q4-lite` `0.1.74` with `Qwen4-35B-A3B-Balanced.strata` + `PLE-Q4.gguf` + `MTP.strata`) on both machines showed `llama.cpp` remains **`2.9×` faster on 5090 prefill** (`8,300` vs `2,845 tok/s`), **`1.5×` faster on 5090 decode** (`198–239` vs `112–162 tok/s`), **`2.6×` faster on the 5090 quality canary** (`3.9` vs `10.1 min`), **`1.7×` faster on the 5090 hard canary** (`18.7` vs `32.1 min`, `100 / 100 / 100` vs `100 / 96.1 / 100`), and **`1.5×` faster on Strix Halo's quality canary** (`38.1` vs `55.7 min`) — largely because `strata-q4-lite` `0.1.74` lacks LCP rollback prefix caching (wiping its single KV/GDNA slot on `opencode`'s concurrent `small_model` calls), has not yet enabled HIP multi-token MTP verification (`43–44 tok/s`), and does not yet enable vision on `.strata` builds. (One Strata bright spot on Strix Halo: its `int8` KV decode held flat at `43.1 tok/s` even at `108K` context.)
- **Looped Qwen3.8 `IQ3_S` (`T=2`, `sliderforthewin/Looped-Qwen3.8-Flash-Next` 281 MB overlay on `alesha-pro/Strata`):** scored **99.3 / 100** across all 18 `benchmark-v3` tasks (**15/18 perfect 100s**, **99.3** on `17-marketplace-app`, **100.0** on `10-latent-cve-restore`, **18/18 clean finishes with 0 timeouts and 0 nudges**) while generating **59% fewer output tokens** (`277k` vs `680k`) and finishing **27% faster in wall time** (`56.1 min` on Strata vs `76.3 min` for Stock `IQ3_S` on Basalt) despite Strata's ~2.5× lower raw tok/s (`82–96` vs `223–231` tok/s).
- **Stock Qwen3.8 `IQ3_S` on Basalt `v0.5.7`:** scored **98.4 / 100** on `benchmark-v3` (ahead of Claude Opus 4.6's 95.2 baseline on `17-marketplace-app` with 98.6), with 223–231 tok/s interactive decode and 5.2 s TTFT (now retired on our 5090, replaced first by `local/llamacpp:qwen4` and now by `local/basalt:muse-glimmer-1.5`).
- **Inkling 2 Mini on Basalt `v0.5.7`:** **34.1 min** across all 18 `benchmark-v3` tasks (`94.3 / 100`), fits 100% in VRAM with **0–1 GB RAM offload** (vs ~42–47 GB RAM for Qwen3.8 `IQ3_S`), and prefills **1.8× faster** (15.6k tok/s).

Caveat: the coding tests cover small Python projects with up to about 85k tokens of context. Very long contexts and large codebases weren't tested.

Full numbers and discussion: **[docs/results.md](docs/results.md)**.
Hybrid commercial-orchestrator + local-Qwen4 maintainer workflow A/B study: **[docs/hybrid-orchestration.md](docs/hybrid-orchestration.md)**.

## What the tests are

- **Speed canary.** Cold 4k and 32k prompts, plus a follow-up on a 32k conversation. It records tokens per second, time to first token, and GPU memory and power.
- **Quality canary.** A three-turn opencode session that builds and fixes a log analyzer, graded by 9 hidden tests.
- **Hard canary.** A four-turn opencode session on a payment reconciler, graded by 36 hidden tests:
  - decisions are buried in a 64k-token transcript, one of them reversed later;
  - every amount must be exact to the cent;
  - later rule changes interact with earlier ones;
  - it ends with a refactor and an audit.

How they work, how they're scored, and how they're isolated: **[docs/methodology.md](docs/methodology.md)**.

## Quick start

You need Linux with `bwrap`, `socat` and Python 3.11+, plus Strata or Basalt, opencode (2.1.4 for Qwen3.8 runs, 2.4.2 for Inkling 2 Mini runs) and the model files. Details are in **[docs/setup.md](docs/setup.md)**.

```sh
# Copy and adapt a server config (model and pack paths)
mkdir -p .strata && cp configs/5090/qwen-q2_0.json .strata/

# Run the hard coding test three times on that version
REPS=3 bench/run_hard.sh q2_0

# Or the shorter quality canary
bench/run_quality.sh q2_0

# Basalt on the 5090: speed test plus three hard runs per version
REPS=3 bench/run_basalt.sh q2_0 iq3_s
```

Each run writes a `report.json` with the score, the result of every hidden test, and timings.

## Repository layout

| Path | What's there |
|---|---|
| [`bench/`](bench) | the canaries, the sandbox, and the run drivers (Strata and Basalt on the 5090, Strata on the Strix) |
| [`bench/fixture/`](bench/fixture) | the starting projects the model works on |
| [`bench/hard_oracle/`](bench/hard_oracle) | hidden tests for the hard canary |
| [`bench/hard_reference/`](bench/hard_reference) | reference solution that shows the hard canary is passable |
| [`configs/`](configs) | Strata and Basalt server configs used on each machine |
| [`results/`](results) | every run's report and logs; Basalt runs are in [`results/basalt`](results/basalt) |
| [`docs/`](docs) | [results](docs/results.md), [methodology](docs/methodology.md), [setup](docs/setup.md), [hybrid-orchestration](docs/hybrid-orchestration.md) |

Run folders leave out bulky files: the model's copy of the project, raw opencode streams and the long prompts. Add `--print-prompt` to a `bench/hard_canary.py` command to print the long prompt again.

## Related

- [llm-coding-benchmark](https://github.com/akitaonrails/llm-coding-benchmark), a larger coding benchmark across local and cloud models.
