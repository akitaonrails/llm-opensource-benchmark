# llm-opensource-benchmark

**Which local open-weight model and quantization should I run for coding agents?**

This repo benchmarks **Qwen3.8 Flash-Next** (Q2_0, IQ3_XXS, IQ3_S, UD-Q4_K_XL) and **Inkling 2 Mini** (Thinking Machines Lab's 26.4B / 3.4B-active looped MoE transformer, native NVFP4/MXFP8) on two home machines, using [opencode](https://opencode.ai) as the coding agent. The models are served by the Strata inference engine and, on the 5090, also by [Basalt](https://github.com/jesdga95/basalt), a Strata fork tuned for RTX 50-series GPUs:

| Machine | GPU memory | Notes |
|---|---|---|
| RTX 5090 desktop | 32 GB VRAM | 4 GB always kept free for the desktop |
| AMD Strix Halo (headless) | 64 GB VRAM + 31 GB GTT | whole GPU available |

## Where the local stack lives

Engines, weights and serving state are **not** part of this repository. They live
in `~/Projects/local-llm` (separate repo, `akitaonrails/local-llm`):

| Path | Contents |
|---|---|
| `local-llm/basalt/` | Live Basalt engine: checkout, venv, `.basalt` packs |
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
| Qwen3.8 UD-Q4_K_XL | 44–52 tok/s | 19 s | did not fit | did not fit |
| Inkling 2 Mini SQ-20 (`0.1.69`/`0.1.67`) | 110–154 tok/s | 5.1 s | 14–25 tok/s (51 s TTFT) | — |

### Basalt (5090 only)

| Model / Version | Output | First token (32k prompt) | RAM offload | Hard coding test |
|---|---|---|---|---|
| **Inkling 2 Mini (`NVFP4-MX8`, v0.5.7)** | **250–346 tok/s** | **2.1 s** | **0 GB (6.6 GiB VRAM free)** | **100 / 100 / 100, avg 9.8 min** |
| **Qwen3.8 Q2_0 (v0.2.1)** | **377–400 tok/s** | **4.9 s** | ~30 GB | **100 / 100 / 100, avg 5.5 min** |
| Qwen3.8 IQ3_S (v0.2.1) | 223–231 tok/s | 5.2 s | ~42 GB | 100 / 96* / 100, avg 9.1 min |

\* All 36 hidden tests passed. The 4 points were lost to a false alarm in the snooping check; see [results](docs/results.md#hard-canary-on-basalt-5090-3-runs-each).

**Recommendation on the 5090: Qwen3.8 Flash-Next `IQ3_S` on Basalt `v0.5.7` for maximum coding quality (98.4 on `benchmark-v3`), or Inkling 2 Mini for speed and low RAM (94.3 on `benchmark-v3`, 2.2× faster).**
- **On the larger 18-task `benchmark-v3` suite (Ruby, Go, Rust, Python, up to 37-file apps):** **Qwen3.8 `IQ3_S` scored 98.4 / 100** (15/18 perfect 100s, **98.6** on the 37-file `17-marketplace-app` — ahead of Claude Opus 4.6's 95.2 baseline), beating **Inkling 2 Mini Unbound v3 at 94.3 / 100** (13/18 perfect 100s, 93.1 on `17-marketplace-app`). Neither model needed any nudging.
- **Speed & memory trade-off:** Inkling 2 Mini is **2.2× faster overall** (34.1 min vs 76.3 min across all 18 tasks, and **3–12× faster** on non-looping tasks), fits 100% in VRAM with **0–1 GB RAM offload** (vs ~42 GB RAM for Qwen3.8 `IQ3_S`), and prefills **1.8× faster** (15.6k vs 8.2k tok/s). Qwen3.8 wins decisively on harder security, algorithmic, and large-app edge cases.
- **Basalt beats Strata on the 5090** across every model tested: 2.2–2.5× faster than Strata `0.1.69` for Inkling 2 Mini, 1.5× faster for Qwen Q2_0, and 1.3× faster for IQ3_S.

Caveat: the coding tests cover small Python projects with up to about 85k tokens of context. Very long contexts and large codebases weren't tested.

Full numbers and discussion: **[docs/results.md](docs/results.md)**.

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
| [`docs/`](docs) | [results](docs/results.md), [methodology](docs/methodology.md), [setup](docs/setup.md) |

Run folders leave out bulky files: the model's copy of the project, raw opencode streams and the long prompts. Add `--print-prompt` to a `bench/hard_canary.py` command to print the long prompt again.

## Related

- [llm-coding-benchmark](https://github.com/akitaonrails/llm-coding-benchmark), a larger coding benchmark across local and cloud models.
