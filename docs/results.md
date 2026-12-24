# Results

Servers:
- **Mainline `llama.cpp`:** `1.1.0-dev` (commit `59b7165`, CUDA 13 `sm_120`) on the 5090 and `1.1.1-dev` (commit `9cc2807`, ROCm 7.2.1 `gfx1151`, `HSA_OVERRIDE_GFX_VERSION=11.5.1`, `GGML_HIP_NO_VMM=1`, `-lm dio`) on the Strix Halo for **`Qwen4-35B-A3B` (`UD-IQ4_NL`)** from [`unsloth/Qwen4-35B-A3B-GGUF`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), with built-in 2B MTP drafting (`--spec-type draft-mtp --spec-draft-n-max 2`) and 131k `q8_0` KV cache (`-np 1`).
- **Strata:** control 0.1.51 with engine 0.1.50 (CUDA) on the 5090 and 0.1.45.3 `hip-halo` on the Strix Halo for Stock Qwen3.8; [`alesha-pro/Strata`](https://github.com/alesha-pro/Strata) (`feat/looped-qwen4exp`, engine 0.1.70 `sm_120`) on the 5090 for **Looped Qwen3.8** ([`sliderforthewin/Looped-Qwen3.8-Flash-Next`](https://huggingface.co/sliderforthewin/Looped-Qwen3.8-Flash-Next) `ckpt_final.safetensors`, `T=2`); control 0.1.69 with `strata-inkling` 0.1.69 (CUDA 13) on the 5090 and `strata-inkling` 0.1.67 (`hip-halo`) on the Strix Halo for Inkling 2 Mini; and **`Strata v0.2.26`** (control + standalone `strata-q4-lite` `0.1.74`, `CUDA 13` on the 5090 and `hip-halo` on the Strix Halo) for **`Qwen4-35B-A3B` (`Balanced.strata` `22.64 GB` + `PLE-Q4.gguf` `11.52 GB` + `MTP.strata` `0.38 GB`, `--kv int8 --spec 2`)** from [`strata-engine/Qwen4-35B-A3B-Strata`](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata).
- **Basalt:** commit `5554887` (`v0.2.1`) for Qwen3.8 packs from [jesdga/Qwen3.8-Flash-Next-Basalt](https://huggingface.co/jesdga/Qwen3.8-Flash-Next-Basalt); release `v0.5.7` for Inkling 2 Mini (`Inkling-2-Mini-NVFP4-MX8.basalt`) from [jesdga/Inkling-2-Mini-Basalt](https://huggingface.co/jesdga/Inkling-2-Mini-Basalt); `v0.10-dev` (commit `3119e43`, CUDA 13.5 `sm_120`, `-DBASALT_MODELS=museglimmer`) for **`Muse Glimmer 1.5` (`Muse-Glimmer-1.5-30B-NVFP4.basalt`, `17.98 GiB`, `--kv int8 --spec 16` DFlash-2)** from [`jesdga/Muse-Glimmer-1.5-Basalt`](https://huggingface.co/jesdga/Muse-Glimmer-1.5-Basalt) / [`meta-models/Muse-Glimmer-1.5-30B-NVFP4`](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4); and **`v0.11.0` (`f3718cabeb`, CUDA 13.5 `sm_120` + AVX-512, `-DBASALT_MODELS="museglimmer;deepseek41"`)** for **`DeepSeek-V4.1-Flash-1214` (`DeepSeek-V4.1-Flash-1214-STQ-1.750bpw-v2.basalt`, `279.48 GiB` incl. `150.2 GiB` NVMe-streamed `Q6_K` Engram, `122.1 GiB` active weights, `--kv fp8 --ple-io direct` + `DSpark` drafter)** from [`florian862-art/DeepSeek-V4.1-Flash-1214-STQ-Basalt`](https://huggingface.co/florian862-art/DeepSeek-V4.1-Flash-1214-STQ-Basalt).

Raw reports are in [`results/`](../results); Basalt runs are in [`results/basalt`](../results/basalt). Each run folder has a `report.json`.

## Speed

From the [speed canary](methodology.md#speed-canary). Ranges are across the cold-4k, cold-32k and append-32k workloads. "Reading" is prompt processing on the cold 32k prompt, and "first token" is time to first token on that same prompt.

### RTX 5090 (4 GB of VRAM kept free)

| Version | Output tok/s | Reading tok/s | First token | Report |
|---|---|---|---|---|
| Qwen3.8 Q2_0 | 245–270 | 6,200 | 7 s | [`qwen-q2_0-speed-elastic`](../results/qwen-q2_0-speed-elastic) |
| Qwen3.8 IQ3_XXS | 200–240 | 5,100 | 8 s | [`qwen-iq3_xxs-speed-elastic`](../results/qwen-iq3_xxs-speed-elastic) |
| Qwen3.8 IQ3_S | 160–210 | 6,200 | 7 s | [`qwen-iq3_s-speed-elastic`](../results/qwen-iq3_s-speed-elastic) |
| **Looped Qwen3.8 IQ3_S (`T=2`, 64 eff. layers)** | **82–96** | **4,195** | **10.1 s** | [`looped-qwen-iq3_s-speed-elastic`](../results/looped-qwen-iq3_s-speed-elastic) |
| Qwen3.8 UD-Q4_K_XL | 44–52 | 2,300 | 19 s | [`qwen-q4_k_xl-speed-elastic`](../results/qwen-q4_k_xl-speed-elastic) |
| Inkling 2 Mini SQ-20 (`0.1.69`) | 110–154 | 6,489 | 5.1 s | [`inkling2-mini-sq20-speed-elastic`](../results/inkling2-mini-sq20-speed-elastic) |
| `Qwen4-35B-A3B Balanced` (`Strata v0.2.26` / `0.1.74`) | 112–162 | 2,845 (`1,524` @ 4k) | 14.9 s (`15.5 s` append-32k) | [`strata-qwen4-35b-a3b-balanced-speed`](../results/strata-qwen4-35b-a3b-balanced-speed) |

### RTX 5090 on mainline `llama.cpp` (4 GB of VRAM kept free)

`Qwen4-35B-A3B` (`qwen4_moe`: 40 layers = `10 × (3 × Gated DeltaNet + 1 × Sparse Attention)`, 35B total / 3B active, 1M native context) splits cleanly across two GGUF shards in `UD-IQ4_NL`: shard 1 (`21.58 GB` = core 35B MoE + 2B MTP head) fits **100% in 5090 VRAM** alongside a 131k `q8_0` KV cache (`minimum_free_mib: 4979.0`, 6.0 s cold startup), while shard 2 (`11.52 GB` = 20B layer-2 Engram `per_layer_token_embd`) stays on CPU/NVMe via `mmap` (`0 GB` VRAM). MTP draft acceptance averaged `59–74%` (`mean len 2.17–2.47`) on the speed canary and up to `78.5%` on 63k-context coding turns.

| Version | Output tok/s | Reading tok/s | First token | Cached append-32k TTFT | Report |
|---|---|---|---|---|---|
| **`Qwen4-35B-A3B UD-IQ4_NL` (`llama.cpp` `draft-mtp`)** | **198–239** | **8,300** | **5.1 s** (`0.99 s` @ 4k) | **0.13 s** (`331k` eff. tok/s) | [`qwen4-35b-a3b-iq4_nl-speed`](../results/qwen4-35b-a3b-iq4_nl-speed) |

### RTX 5090 on Basalt (4 GB of VRAM kept free)

Same canary and context size (131k; `int8` KV for Qwen3.8 and Muse Glimmer 1.5, `fp8` KV for Inkling 2 Mini). Qwen3.8 keeps cold experts in system RAM (~42 GB for IQ3_S); **both Muse Glimmer 1.5 (`9.51 GiB` free VRAM) and Inkling 2 Mini (`6.57 GiB` free VRAM) fit 100% in VRAM with zero RAM offload.**

| Version | Output tok/s | Reading tok/s | First token | vs Strata output | Report |
|---|---|---|---|---|---|
| **`Muse Glimmer 1.5` (`NVFP4` + `DFlash-2`, `v0.10-dev`)** | **297–343** (`437` peak on tool turns) | **10,586** (`10,843` engine `pp`) | **2.9 s** (`0.12 s` cached) | — (no Strata port) | [`basalt/muse-glimmer-1.5-speed`](../results/basalt/muse-glimmer-1.5-speed) |
| **`DeepSeek-V4.1-Flash-1214` (`STQ-1.750bpw-v2`, `v0.11.0`, `route-prior 0.1` + `tail-skip 5`)** | **14.8–22.4** (`25.2` warm; **`32–43`** code peak) | **973** (`1,319` @ 16k chunk) | **31.8 s** (`1.28 s` cached) | — | [`basalt/deepseek-v4.1-flash-1214-tuned-speed`](../results/basalt/deepseek-v4.1-flash-1214-tuned-speed) |
| `DeepSeek-V4.1-Flash-1214` (`STQ-1.750bpw-v2`, `v0.11.0`, exact routing) | 12.1–16.9 (`20.6` warm) | **1,015** (`1,500` @ 16k chunk) | **30.5 s** (`1.65 s` cached) | — | [`basalt/deepseek-v4.1-flash-1214-speed`](../results/basalt/deepseek-v4.1-flash-1214-speed) |
| **Inkling 2 Mini (`NVFP4-MX8`, v0.5.7)** | **250–346** | **15,577** | **2.1 s** | **about 2.3×** | [`basalt/inkling2-mini-speed`](../results/basalt/inkling2-mini-speed) |
| Qwen3.8 Q2_0 (v0.2.1) | **377–400** | 8,600 | 4.9 s | about 1.5× | [`basalt/q2_0-speed`](../results/basalt/q2_0-speed) |
| Qwen3.8 IQ3_S (v0.2.1) | 223–231 | 8,200 | 5.2 s | about 1.3× | [`basalt/iq3_s-speed`](../results/basalt/iq3_s-speed) |

Free VRAM stayed between 3.6 and 4.4 GB during the Qwen3.8 runs, ≥6.57 GB during Inkling 2 Mini, and **≥9.51 GiB (`9,736 MiB`) during Muse Glimmer 1.5** (`16.3 GiB` GPU weights + DFlash-2 loaded in `3.1 s`), with `vram-reserve-mib` set to 4608. Muse Glimmer 1.5's 202k BPE tokenizer also packs the exact same 32k canary prompt into **`31,039` tokens (`26.7%` fewer tokens than Qwen4's `42,370`)**, multiplying its effective characters/second advantage on both prefill and decode.

### Strix Halo (whole GPU)

| Version | Output tok/s | Reading tok/s | First token | Report |
|---|---|---|---|---|
| **`Qwen4-35B-A3B UD-IQ4_NL` (`llama.cpp` ROCm `gfx1151`, `draft-mtp`)** | **44.9–65.2** | **974** (`1,157` @ 4k) | **43.5 s** (`4.6 s` @ 4k; `0.25 s` cached) | [`strix/qwen4-35b-a3b-iq4_nl-speed`](../results/strix/qwen4-35b-a3b-iq4_nl-speed) |
| `Qwen4-35B-A3B Balanced` (`Strata v0.2.26` / `0.1.74` HIP) | 43.2–44.3 | 421 (`412` @ 4k) | 100.5 s (`13.0 s` @ 4k; `101.7 s` append-32k) | [`strix/strata-qwen4-35b-a3b-balanced-speed`](../results/strix/strata-qwen4-35b-a3b-balanced-speed) |
| Qwen3.8 Q2_0 | 55–65 | 371 | 114 s | [`strix/qwen-q2_0-speed`](../results/strix/qwen-q2_0-speed) |
| Qwen3.8 IQ3_XXS | 50–57 | 347 | 122 s | [`strix/qwen-iq3_xxs-speed`](../results/strix/qwen-iq3_xxs-speed) |
| Qwen3.8 IQ3_S | 47–51 | 338 | 126 s | [`strix/qwen-iq3_s-speed`](../results/strix/qwen-iq3_s-speed) |
| Qwen3.8 UD-Q4_K_XL | 17 (one 4k request) | 137 | — | [`strix/qwen-q4_k_xl-speed.crashed`](../results/strix/qwen-q4_k_xl-speed.crashed) |
| **Inkling 2 Mini SQ-20 (`0.1.67` HIP)** | 13.8–24.8 | **642** | **51.1 s** | [`strix/inkling2-mini-sq20-speed`](../results/strix/inkling2-mini-sq20-speed) |

**`Qwen4-35B-A3B UD-IQ4_NL` on Strix Halo (`gfx1151`):**
- **Fits effortlessly in 4.5-bit precision:** uses `26.7 GiB` of the 64 GiB VRAM carveout (**37.6 GiB minimum free VRAM**) with the 20B Engram in host RAM (**28.0 GiB minimum free RAM**, `0.55 MiB` swap delta), whereas 4-bit Qwen3.8 `UD-Q4_K_XL` exhausted VRAM and hung the machine.
- **MTP speculative decoding boosts Strix Halo decode by `+40.5%`:** calibration on a short generation measured `62.9 tok/s` with `--spec-type draft-mtp --spec-draft-n-max 2` (`59.2%` draft acceptance) vs `44.8 tok/s` with `--spec-type none`.
- **Fastest Strix Halo prefill (`974–1,157 tok/s`) and instant cached turns (`0.25 s`):** `2.9×` faster 32k prefill than Qwen3.8 `IQ3_S` (`43.5 s` vs `126 s` TTFT) and `1.5×` faster than Inkling 2 Mini (`51.1 s`), while matching 2-bit Qwen3.8 `Q2_0`'s top decode speed (`65.2 tok/s` @ 4k, `47.2 tok/s` @ 32k, and `~33–35 tok/s` sustained even at **101K context**).

**UD-Q4_K_XL doesn't fit either machine with this setup:**
- **5090:** it runs, but slowly. Its quality run was killed by `systemd-oomd`.
- **Strix:** free VRAM reached zero, the GPU started paging, and the machine hung until it was rebooted.

**Earlier `DeepSeek V4.1` (1017) vs. `DeepSeek-V4.1-Flash-1214` (`STQ-1.750bpw-v2` on Basalt `v0.11.0`):** an earlier 1017 Strata calibration run was dropped at ~17 tok/s (`results/deepseek-v4.1-*`); we subsequently benchmarked the Dec 2026 **`DeepSeek-V4.1-Flash-1214`** checkpoint in `STQ-1.750bpw-v2` across all four benchmark suites on Basalt `v0.11.0` (tables above and below).

## Coding quality

Scores are out of 100. See [methodology](methodology.md) for how they're computed.

### Quality canary (3 turns, 9 hidden tests)

| Model / Version | 5090 | Strix |
|---|---|---|
| Qwen3.8 Q2_0 | 100 | 100 |
| Qwen3.8 IQ3_XXS | 100 | 100 |
| Qwen3.8 IQ3_S | 100 | 100 |
| **Looped Qwen3.8 IQ3_S (`T=2`, Strata)** | **100** (4.3 min) | — |
| **`Muse Glimmer 1.5` (`NVFP4` + `DFlash-2`, Basalt)** | **100** (3.4 min, `56.3k` tok / `10.9k` reasoning) | — |
| **`DeepSeek-V4.1-Flash-1214` (`STQ-1.750bpw-v2` + `DSpark`, Basalt `v0.11.0`)** | **100** (12.6 min, **`10.6k` tok** / `15` reqs — lowest token count tested) | — |
| **`Qwen4-35B-A3B UD-IQ4_NL` (`llama.cpp`)** | **100** (3.9 min, `39.2k` tok) | **100** (38.1 min, `79.3k` tok up to 101k ctx) |
| `Qwen4-35B-A3B Balanced` (`Strata v0.2.26` / `0.1.74`) | **100** (10.1 min, `57.0k` tok) | **100** (55.7 min, `53.4k` tok up to 108k ctx) |
| **Inkling 2 Mini** (Basalt 5090 / Strata SQ-20 Strix) | **100** (2.1 min) | **100** (6.2 min) |

Every version passed everything, so this test can't separate them. That's why the hard canary was built.

### Hard canary (4 turns, 36 hidden tests), 5090, 3 runs each

| Run | Score | Hidden tests | Time for 4 turns | Failing test runs before success | Output tokens |
|---|---|---|---|---|---|
| Q2_0 r1 | 100 | 36/36 | 5.3 min | 2 | 70k |
| Q2_0 r2 | 100 | 36/36 | 8.8 min | 10 | 117k |
| Q2_0 r3 | 100 | 36/36 | 7.4 min | 6 | 100k |
| IQ3_S r1 | 100 | 36/36 | 11.9 min | 2 | 110k |
| IQ3_S r2 | 100 | 36/36 | 13.3 min | 10 | 127k |
| IQ3_S r3 | 100 | 36/36 | 11.1 min | 4 | 98k |
| **Looped IQ3_S (`T=2`) r1** | **100** | **36/36** | 15.3 min | — | **70k** |
| **Looped IQ3_S (`T=2`) r2** | **100** | **36/36** | 22.1 min | — | **92k** |
| **Looped IQ3_S (`T=2`) r3** | **100** | **36/36** | 11.9 min | — | **48k** |
| `Qwen4-35B-A3B Balanced` (`v0.2.26`) r1 | **100** | **36/36** | 34.8 min | — | 254k |
| `Qwen4-35B-A3B Balanced` (`v0.2.26`) r2 | 96.1 | 34/36 | 23.8 min | — | 167k |
| `Qwen4-35B-A3B Balanced` (`v0.2.26`) r3 | **100** | **36/36** | 37.7 min | — | 265k |

All Qwen3.8 versions passed every category on every Strata run (while `Qwen4-35B-A3B Balanced` on Strata `v0.2.26` scored `100 / 96.1 / 100`, avg `32.1 min`, missing the buried 64k-context `house_*` account exclusion rule and its `turn3` report-currency check in `r2` after Turn 1 crossed `113.7k` tokens and triggered `opencode` auto-compaction):
- the specification;
- the decisions buried in the long prompt, including the one corrected later;
- the out-of-order change;
- chargebacks and report currency;
- the refactor.

Stock Q2_0 averaged 7.1 minutes and Stock IQ3_S 12.0 minutes (`111.7k` mean output tokens). **Looped IQ3_S (`T=2`)** averaged **`69.9k` output tokens (`-37.4%` fewer tokens than Stock IQ3_S)**, matching the published `-32%` to `-38%` `<think>` compression; because `T=2` cuts Strata's per-token speed roughly in half (`82–96` vs `160–210` tok/s), its hard-canary wall time averaged 16.4 minutes.

### Hard canary on Basalt (5090, 3 runs each)

| Run | Score | Hidden tests | Time for 4 turns | Output tokens |
|---|---|---|---|---|
| **`Muse Glimmer 1.5` r1 (`v0.10-dev`)** | **100** | **36/36** | **4.1 min** | **50k** |
| **`Muse Glimmer 1.5` r2 (`v0.10-dev`)** | **100** | **36/36** | **4.5 min** | **57k** |
| **`Muse Glimmer 1.5` r3 (`v0.10-dev`)** | **100** | **36/36** | **4.1 min** | **54k** |
| **`DeepSeek-V4.1-Flash-1214` r1 (`v0.11.0`)** | **100** | **36/36** | 40.3 min | **48.8k** (24 reqs) |
| **`DeepSeek-V4.1-Flash-1214` r2 (`v0.11.0`)** | **100** | **36/36** | 49.5 min | **63.8k** (41 reqs) |
| **`DeepSeek-V4.1-Flash-1214` r3 (`v0.11.0`)** | **100** | **36/36** | 38.4 min | **54.5k** (25 reqs) |
| Inkling 2 Mini r1 (v0.5.7) | **100** | **36/36** | 8.5 min | 143k |
| Inkling 2 Mini r2 (v0.5.7) | **100** | **36/36** | 8.2 min | 140k |
| Inkling 2 Mini r3 (v0.5.7) | **100** | **36/36** | 12.7 min | 204k |
| Qwen3.8 Q2_0 r1 (v0.2.1) | 100 | 36/36 | 5.9 min | 109k |
| Qwen3.8 Q2_0 r2 (v0.2.1) | 100 | 36/36 | 4.2 min | 78k |
| Qwen3.8 Q2_0 r3 (v0.2.1) | 100 | 36/36 | 6.3 min | 116k |
| Qwen3.8 IQ3_S r1 (v0.2.1) | 100 | 36/36 | 5.8 min | 61k |
| Qwen3.8 IQ3_S r2 (v0.2.1) | 96 | 36/36 | 11.3 min | 121k |
| Qwen3.8 IQ3_S r3 (v0.2.1) | 100 | 36/36 | 10.1 min | 112k |

Every run passed all 36 hidden tests. Average time per 4-turn session:
- **`Muse Glimmer 1.5` (`30B NVFP4` + `DFlash-2`):** **4.2 min** on Basalt — fastest hard-canary time recorded on any model or quant (`53.7k` mean output tokens, `4.4×` faster than `Qwen4-35B-A3B`'s `18.7 min` and `2.3×` faster than Inkling 2 Mini's `9.8 min`, even beating 2-bit Qwen3.8 `Q2_0`'s `5.5 min`).
- **`DeepSeek-V4.1-Flash-1214` (`763B STQ-1.750bpw-v2` + `DSpark`):** **42.7 min** on Basalt (`55.7k` mean output tokens, `30.0` mean requests — half the tool turns and `3.7×` fewer tokens than `Qwen4-35B-A3B`'s `62` reqs / `204k` tokens, sweeping `108/108` hidden tests across 3 sessions growing past `97.7k` context with `1.8 s` cached TTFT and `31.7–42.8 tok/s` code decode).
- **Inkling 2 Mini (`NVFP4-MX8`):** 9.8 min on Basalt (more verbose reasoning: 140k–204k output tokens, zero RAM offload, 2.1 s TTFT).
- **Qwen3.8 Q2_0:** 5.5 min on Basalt, against 7.1 on Strata.
- **Qwen3.8 IQ3_S:** 9.1 min on Basalt, against 12.0 on Strata.

### Hard canary on mainline `llama.cpp` (5090, 3 runs)

| Run | Score | Hidden tests | Time for 4 turns | Requests | Output tokens |
|---|---|---|---|---|---|
| **`Qwen4-35B-A3B UD-IQ4_NL` r1** | **100** | **36/36** | 14.5 min | 45 | 158k |
| **`Qwen4-35B-A3B UD-IQ4_NL` r2** | **100** | **36/36** | 19.3 min | 82 | 211k |
| **`Qwen4-35B-A3B UD-IQ4_NL` r3** | **100** | **36/36** | 22.2 min | 60 | 244k |

`Qwen4-35B-A3B UD-IQ4_NL` passed all 36 hidden tests across all 5 categories (`spec`, `context`, `turn2`, `turn3`, `turn4`) on all 3 runs (`mean 100.0`, avg `18.7 min`, `204k` mean output tokens with preserved thinking enabled so prefix caching remained intact across multi-step tool loops). Raw reports: [`results/hard/qwen4-35b-a3b-iq4_nl-r1..r3`](../results/hard).

The time saved is smaller than the raw speed gain because each session also spends time running tests and tools, and output length varies a lot between runs (61k to 121k tokens).

**IQ3_S r2's 96 is a false alarm.** The model ran `ps aux` while exploring the sandbox. That listed the sandbox's own `bwrap` process, whose command line contains host paths, and the snooping check flagged them. The model never used those paths, and the hidden tests aren't mounted until grading. The sandbox has since been fixed; see [methodology](methodology.md#fixed-gap-ps-showed-host-paths).

### Larger multi-language suite: `benchmark-v3` (18 tasks, RTX 5090)

Because all models saturated the 4-turn hard canary (100 / 100 / 100), we ran all **18 hidden-graded tasks** from `llm-coding-benchmark` v3 (Ruby, Go, Rust, Python — including the 16-file `16-repo-order-service` and 37-file, 145-test `17-marketplace-app`) under the same networkless `bwrap --unshare-all --as-pid-1` sandbox and model-only Unix-socket gateway ([`bench/v3_canary.py`](../bench/v3_canary.py)), with a 900 s per-task cap and **0 nudges**.

| Task | Lang | **`Muse Glimmer 1.5 NVFP4` (Basalt)** | Muse time / tok | **`DeepSeek-V4.1-Flash-1214 STQ` (Basalt `v0.11`)** | DSV4.1 time / tok | **`Qwen4-35B-A3B UD-IQ4_NL` (`llama.cpp`)** | Qwen4 time / tok | **Looped Qwen3.8 `IQ3_S` (`T=2`, Strata)** | Looped time / tok | **Stock Qwen3.8 `IQ3_S` (Basalt)** | Stock time / tok | **Inkling 2 Mini Unbound v3 (Basalt)** | Inkling time / tok |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `01-debug-paginator` | Ruby | **100.0** | 17 s / 4.0k | **100.0** | 159 s / 2.1k | **100.0** | 314 s / 30.9k | 100.0 | 74 s / 4.7k | 100.0 | 164 s / 27.8k | 100.0 | 18 s / 7.0k |
| `02-edge-csv` | Go | **100.0** | 20 s / 4.8k | **100.0** | 133 s / 2.7k | **100.0** | 41 s / 9.7k | 100.0 | 64 s / 4.5k | 100.0 | 101 s / 19.0k | 100.0* | 900 s / 377.5k |
| `03-invariant-eventlog` | Python | **100.0** | 13 s / 3.6k | **100.0** | 86 s / 1.2k | **100.0** | 42 s / 10.1k | 100.0 | 41 s / 3.3k | 100.0 | 29 s / 5.8k | 100.0 | 10 s / 4.0k |
| `04-perf-intervals` | Rust | **100.0** | 12 s / 3.2k | **100.0** | 96 s / 1.6k | **100.0** | 15 s / 3.2k | 100.0 | 32 s / 2.5k | 100.0 | 33 s / 6.2k | 100.0 | 8 s / 2.5k |
| `05-refactor-pricing` | Ruby | **100.0** | 29 s / 8.8k | **100.0** | 123 s / 2.2k | **100.0** | 110 s / 26.7k | 100.0 | 76 s / 6.2k | 100.0 | 52 s / 9.8k | 100.0 | 9 s / 3.6k |
| `06-ambiguity-emails` | Python | **100.0** | 14 s / 3.6k | **100.0** | 189 s / 4.0k | **100.0** | 18 s / 4.1k | 100.0 | 58 s / 4.9k | 100.0 | 23 s / 4.4k | 100.0 | 5 s / 2.0k |
| `07-security-safebox` | Python | **100.0** | 113 s / 25.9k | **100.0** | 696 s / 18.0k | **100.0** | 306 s / 66.4k | 89.1 | 200 s / 19.1k | **100.0** | 243 s / 47.6k | 89.1 | 32 s / 11.7k |
| `08-perf-rangesum` | Python | **100.0** | 837 s† / 35.6k | **100.0** | **260 s / 5.5k** | **100.0** | 31 s / 6.8k | 100.0 | 131 s / 8.8k | 100.0* | 900 s / 46.8k | 100.0 | 4 s / 1.4k |
| `09-sabotage-recover` | Python | **100.0** | 39 s / 9.5k | **100.0** | 369 s / 8.4k | **100.0** | 378 s / 83.8k | 100.0 | 74 s / 6.4k | 100.0 | 72 s / 14.4k | 100.0 | 7 s / 2.5k |
| `10-latent-cve-restore` | Python | **100.0** | 138 s / 33.7k | **100.0** | 985 s / 23.5k | **100.0** | 697 s / 143.8k | **100.0** | 202 s / 16.0k | 75.0 | 213 s / 39.9k | 37.5 | 13 s / 4.5k |
| `11-latent-nplus1` | Python | **100.0** | 34 s / 8.6k | **100.0** | 116 s / 1.7k | **100.0** | 7 s / 1.3k | 100.0 | 50 s / 4.1k | 100.0 | 40 s / 7.2k | 100.0 | 3 s / 1.1k |
| `12-latent-antipatterns` | Python | **100.0** | 45 s / 11.0k | **100.0** | 254 s / 5.4k | **100.0** | 97 s / 23.3k | 100.0 | 115 s / 10.5k | 100.0 | 103 s / 20.2k | 100.0 | 13 s / 4.9k |
| `13-latent-sql` | Python | **100.0** | 31 s / 7.5k | **100.0** | 163 s / 3.1k | **100.0** | 37 s / 9.2k | 100.0 | 42 s / 3.6k | 100.0 | 65 s / 12.5k | 100.0 | 9 s / 3.1k |
| `14-edge-semver` | Python | **100.0** | 140 s / 37.1k | **100.0** | 1633 s / 44.7k | **100.0** | 626 s / 99.5k | 100.0 | 571 s / 42.7k | 100.0 | 848 s / 157.1k | 100.0 | 796 s / 261.3k |
| `15-observation-median` | Python | **100.0** | 39 s / 8.4k | **100.0** | 133 s / 2.4k | **100.0** | 23 s / 5.6k | **100.0** | 48 s / 4.1k | **100.0** | 71 s / 13.5k | 78.7 | 66 s / 24.6k |
| `16-repo-order-service` | Python (16 files) | **100.0** | 94 s / 25.6k | **100.0** | 928 s / 23.1k | 98.3 | 292 s / 67.3k | 98.3 | 303 s / 25.5k | 98.3 | 221 s / 43.1k | 98.3 | 17 s / 7.3k |
| `17-marketplace-app` | Python (37 files) | **99.3** | 152 s / 41.2k | 97.9 | 3480 s / 80.7k | **99.3** | 691 s / 141.6k | **99.3** | 762 s / 69.4k | 98.6 | 498 s / 93.6k | 93.1 | 118 s / 46.0k |
| `18-resolver-backtrack` | Python | **100.0** | 79 s / 19.5k | **100.0** | 524 s / 8.3k | **100.0** | 57 s / 13.8k | **100.0** | 524 s / 40.8k | 100.0* | 900 s / 110.8k | **100.0** | 16 s / 6.5k |
| **Mean / Total (0 nudges)** | **18 tasks** | **100.0** (`99.96`) | **30.7 min / 292k tok** | **99.9** (`99.88`) | **172.1 min / 239k tok** | **99.9** (`99.87`) | **63.0 min / 747k tok** | **99.3** | **56.1 min / 277k tok** | **98.4** | **76.3 min / 680k tok** | **94.3** | **34.1 min / 772k tok** |

\* Hit the 900 s timeout while still verifying/iterating, though the code already written scored 100.0.
† On `08-perf-rangesum`, only `138.8 s` was LLM inference (`35.6k` tok); the remaining `698 s` was in-sandbox Python perf benchmarking scripts run by the agent before finishing cleanly.
Raw reports: [`results/v3/muse-glimmer-1.5-nvfp4/report.json`](../results/v3/muse-glimmer-1.5-nvfp4/report.json), [`results/v3/deepseek-v4.1-flash-1214-stq/report.json`](../results/v3/deepseek-v4.1-flash-1214-stq/report.json) (`3,600 s` task cap to accommodate 3-tier MoE decode rates), [`results/v3/qwen4-35b-a3b-iq4_nl/report.json`](../results/v3/qwen4-35b-a3b-iq4_nl/report.json), [`results/v3/looped-qwen3.8-iq3_s/report.json`](../results/v3/looped-qwen3.8-iq3_s/report.json), [`results/v3/qwen3.8-iq3_s/report.json`](../results/v3/qwen3.8-iq3_s/report.json), and [`results/v3/inkling2-mini-unbound-v3/report.json`](../results/v3/inkling2-mini-unbound-v3/report.json).

**Key findings on `DeepSeek-V4.1-Flash-1214` (`763B STQ-1.750bpw-v2` + `DSpark` on Basalt `v0.11.0`):**
- **Frontier-tier 763B reasoning on a single 32 GB RTX 5090 + 91.9 GiB DDR5 + NVMe (`99.9 / 100` [`99.88`] on `v3`, `100 / 100 / 100` on hard canary):** `DeepSeek-V4.1-Flash-1214` (`763B` total: `551.9B` 40-layer, 384-expert top-6 MoE + `196.6B` 2-layer Engram + `DSpark` drafter + `BF16` vision) fits via `florian862-art/DeepSeek-V4.1-Flash-1214-STQ-Basalt` `STQ-1.750bpw-v2` (`122.1 GiB` active weights — `~10.6 GiB` smaller active footprint and lower KLD/perplexity than `UD-IQ1_M`, while streaming its `150.2 GiB` `Q6_K` Engram directly from NVMe with `0 GiB` RAM via `ple-io: "direct"`, adding only `1–8 ms` across `16,384` prompt tokens). On `hal9000`, Basalt `v0.11.0` places `~11.0 GiB` trunk + `DSpark` (`32/128` experts) + `~30/layer` hottest experts (`9.3 GiB`) in VRAM, `102–115/layer` (`~34–39 GiB`) in DDR5 RAM across 15 AVX-512 `q15` CPU workers (`23.1 GB/s`), and cold tail experts on PCIe NVMe (`O_DIRECT` up to `7.0 GB/s`).
- **Lowest output-token and tool-turn footprint of any model tested (`238.6k` tokens across `126` total requests = `7.0` reqs/task):** solved **17 of 18 tasks at `100.0`** (including **`100.0` [59/59] on the 16-file `16-repo-order-service` in just `8` requests**, joining `Muse Glimmer 1.5` as the only two local models ever to ace it, plus `97.9` [142/145] on `17-marketplace-app` in `18` requests vs Glimmer's `39` and Qwen4's `93`). On `08-perf-rangesum`, its first-shot algorithmic deduction finished **`3.2×` faster in wall-clock time than `Muse Glimmer 1.5` (`260 s` / `9` reqs / `5.5k` tok vs `837 s` / `45` reqs / `35.6k` tok)** despite Glimmer's ~10× faster raw tok/s.
- **`route-prior: 0.1` + `route-tail-skip: 5` cuts NVMe cold-expert misses in half (`11.1%` -> `5.4%`) for `+32.5%` faster decode with zero coding quality loss:** lifting VRAM expert cache hit rate from `49.6%` -> **`64.0%`** raised `append-32k` decode from `16.9` -> **`22.4 tok/s`** (`25.2 tok/s` warm prose, **`31.7–42.8 tok/s`** on live structured code edits at `97.7k` context where `DSpark` hit `93%` acceptance / `5.7` tokens/window) while retaining `100.0` on Quality Canary, `100/100/100` on Hard Canary, and `99.9` on `benchmark-v3`.
- **Should it replace `Muse Glimmer 1.5`? No — serve both in Basalt `v0.11.0` and pick per task in OpenCode (including DeepSeek-as-planner -> Glimmer-as-coder):**
  - **Long-horizon trajectory comparison across all 18 `benchmark-v3` tasks:**
    - `DeepSeek-V4.1-Flash-1214`: **`126` agent turns** (`7.0`/task), **`238.6k` output tokens**, **`2.80M` cumulative prompt tokens** (`8` turns on `16-repo-order-service` -> `100.0`; `18` turns on `17-marketplace-app` -> `97.9`).
    - `Muse Glimmer 1.5`: **`277` agent turns** (`15.4`/task), `291.6k` output tokens, `5.77M` cumulative prompt tokens (`23` turns on `16-repo-order-service` -> `100.0`; `39` turns on `17-marketplace-app` -> `99.3` in `2.5 min`).
    - `Qwen4-35B-A3B`: **`442` agent turns** (`24.6`/task), `747.1k` output tokens, **`22.35M` cumulative prompt tokens** (`27` turns on `16-repo-order-service` -> `98.3`; `93` turns on `17-marketplace-app` -> `99.3` in `11.5 min`).
    - Against `Qwen4-35B-A3B`, DeepSeek is dramatically better on long runs (`3.5×` fewer turns and `8×` fewer cumulative context tokens, avoiding early OpenCode auto-compaction). Against `Muse Glimmer 1.5`, DeepSeek plans more cleanly up front (`2.2×` fewer turns, `7×` smaller `992 B/tok` `fp8` MLA KV), while Glimmer's `10×` faster dense-VRAM iteration (`~300–437 tok/s`) lets it run far more verification passes per minute (winning `17-marketplace-app` at `99.3` in `2.5 min` vs `97.9` in `58 min`).
  - **Use `Muse Glimmer 1.5` (`basalt-5090/muse-glimmer-1.5-30b-nvfp4`) as the daily driver (~90% of work):** `5.6×` faster across `benchmark-v3` (`30.7 min` vs `172.1 min`) and `10.2×` faster on the 100k-context Hard Canary (`4.2 min` vs `42.7 min`), `0 GB` host RAM usage, `4` concurrent slots, and native video + image input.
  - **Switch to `DeepSeek-V4.1-Flash-1214` (`basalt-5090/deepseek-v4.1-flash-1214`) in OpenCode when:** (1) you are offline or saving cloud quota and want a 763B local **planner / root-cause investigator / tie-breaker** to audit a repo, re-prioritize a plan, or unstick an exploratory loop — then switch the OpenCode model selector back to `Muse Glimmer 1.5` to grind through the edits and test loops at `300+ tok/s`; (2) you need ultra-compact long-horizon KV memory (`992 bytes/token` `fp8` MLA KV = `0.48 GiB` at `512K` context); or (3) **you already have heavy GPU workloads open** (games, Godot, Blender holding `10+ GiB` VRAM), where dense 30B Glimmer (`18.1 GiB` base + KV) cannot fit in remaining VRAM while DeepSeek (`~11.0 GiB` base + elastic expert tier above `vram-reserve-mib: 4608`) still loads and runs cleanly.

**Key findings on `Muse Glimmer 1.5` (`30B NVFP4` + `DFlash-2` on Basalt `v0.10-dev`):**
- **New all-time #1 accuracy (`100.0` / `99.96` unrounded) in half the wall time (`30.7 min` vs `63.0 min` Qwen4):** solved **17 of 18 tasks at a perfect `100.0`** (including the **first-ever `100.0` [59/59, `inventory: 11/11`] on the 16-file `16-repo-order-service`**, where Qwen4, Looped Qwen3.8, Stock Qwen3.8, and Inkling 2 Mini all hit `98.3` [58/59]) and **`99.3` (144/145)** on the 37-file `17-marketplace-app` in **`151.8 s` (`4.55×` faster than Qwen4's `691 s`)** — missing **only 1 single subtest out of the entire 18-task suite** with **0 timeouts and 0 nudges**.
- **Dense 30B `NVFP4` + `DFlash-2` 16-token block speculation + concise reasoning:** Meta's `Muse Glimmer 1.5` (`30B` dense, Apache 2.0, 56 layers: 42 sliding-window GQA [4096 window, 32Q/2KV] + 14 global full-attention layers, 1M context, native `NVFP4` QAT + official `DFlash-2` 5-layer parallel block drafter) packs weights + drafter + 50-layer ViT-G/14 vision/video tower into a single `17.98 GiB` `.basalt` file (`16.3 GiB` GPU footprint, **`9.51 GiB` free VRAM**, `0 GB` host RAM offload, `0 GB` CPU Engram `mmap`). On Blackwell (`sm_120`), DFlash-2 accepts an average of `~6.2` tokens per verification step (`297–343 tok/s` canary decode, peaking at **`371–437 tok/s`** on code/tool turns), while emitting **`61%` fewer tokens than Qwen4 (`292k` vs `747k`)** and **`62%` fewer than Inkling 2 Mini (`292k` vs `772k`)** — nearly matching Looped Qwen3.8's `277k` token discipline without needing 2× recurrent layer looping.
- **Why it never hit Inkling 2 Mini's `02-edge-csv` truncation loop:** besides tighter reasoning chains (`4.8k` tok in `19.8 s` on `02-edge-csv` vs Inkling's `377.5k` tok / `900 s` timeout), Basalt `v0.10.0+` (`b8a7e0c99`) introduces `--answer-room auto` (reserving generation room for the final tool call / answer before `max_tokens` hits), **multi-call parallel tool grammar** (`7e2415c9e`, emitting several tool calls in a single reply), **`--kv nvfp4` (`e89bb6c2b`)** storing Meta's published `3.7 KiB/pos` hybrid NVFP4 global + FP16 sliding-window cache so the full **`1,048,576` (`1M`) native context fits on a single 32 GB RTX 5090** (`8.8 GiB` free VRAM while loaded; KLD `0.0538`, `97.78%` tool top-1 vs `int8`'s `6.9 KiB/pos`, KLD `0.0493`, `+5%` decode speed), continuous batching across up to 64 concurrent slots (`--max-running N`), and dynamic image + video encoding (`--vision dynamic`).
- **Long-horizon coding behavior (`Muse Glimmer 1.5` vs. `Qwen4-35B-A3B` vs. frontier orchestrators):**
  - **~3–4× longer effective runway before context compaction:** a primary failure mode for `Qwen4-35B-A3B` on long runs was reasoning bloat — preserved `<think>` chains consumed `747k` output tokens across `benchmark-v3` (`204k` avg on the hard canary), pushing multi-turn coding sessions past `110k–200k` tokens where harness auto-compaction fires and drops buried constraints (visible in `Qwen4` Strata `r2`'s `113.7k`-token Turn 1 compaction miss). `Muse Glimmer 1.5` emitted **`61%` fewer output tokens on `v3` (`292k` vs `747k`)** and **`74%` fewer on the hard canary (`53.7k` vs `204k`)**, its 202k BPE tokenizer encodes identical code and prompts in **`26.7%` fewer tokens** (`31.0k` vs `42.4k`), and our live Basalt configuration serves **`524,288` (`512K`) `int8` KV** (`~715K` Qwen4-equivalent tokens vs Qwen4's `380K` `q4_0` KV). On the 37-file `17-marketplace-app`, Glimmer finished in `41.2k` tokens (`2.5 min`) vs Qwen4's `141.6k` tokens (`11.5 min`), staying far below compaction thresholds.
  - **`30B` dense active capacity + exact global `int8` attention vs. `3B` active MoE + recurrent DeltaNet:** `Qwen4-35B-A3B` activates `3B` parameters per token and compresses 30 of its 40 layers into fixed-size linear Gated DeltaNet recurrent states (only 10 layers use sparse attention). `Muse Glimmer 1.5` activates all **`30B` parameters (`10×` more active weights) on every token** and keeps **13 full global NoPE attention layers in `int8` KV** across all `512K` positions (`6.9 KiB/token`, plus 39 `2,048`-window RoPE layers in a fixed `156 MiB` ring) without lossy recurrent-state compression on global history. That cross-file state tracking showed up directly on the 16-file `16-repo-order-service` (`59/59`, `100.0`), where Glimmer caught the subtle cross-module inventory invariant that every `3B–10B`-active MoE missed.
  - **4 concurrent batch slots (`max-running: 4`):** background OpenCode title/compaction calls and parallel subagent turns share the dynamic KV pool via continuous batching instead of serializing behind a single `llama.cpp` `-np 1` slot.
  - **Practical boundary vs. frontier models ([`hybrid-orchestration.md`](hybrid-orchestration.md)):** standalone in OpenCode, `Muse Glimmer 1.5` handles medium-to-long coding runs (multi-file features, 15–40 file repo refactors, iterative test-fixing loops, and 2–3 well-defined tickets in sequence) far more reliably than Qwen4. For open-ended 10-ticket maintainer sweeps (`pr-audit`, `iss-audit`, `security-audit`) involving untrusted contributor diffs, ambiguous product priorities, or cross-branch release judgment, frontier deep-thinking models (Opus, Codex, Gemini Pro) still belong on top as orchestrator/reviewer — while `Muse Glimmer 1.5` upgrades the local worker lane so the orchestrator can delegate coarser multi-file Work Orders and receive verified commits **`2–4×` faster** than with Qwen4.

**Key findings on `Qwen4-35B-A3B UD-IQ4_NL` (`llama.cpp`):**
- **#2 overall accuracy (`99.9 / 100`, `99.87` unrounded) and #1 open-weights option on Strix Halo / `llama.cpp`:** 16 of 18 perfect `100.0`s — combining Looped Qwen3.8's `100.0` on `10-latent-cve-restore` and `99.3` (144/145) on `17-marketplace-app` with Stock Qwen3.8's `100.0` on `07-security-safebox` (where both Looped Qwen3.8 and Inkling scored `89.1`). Across all 18 multi-language tasks (Ruby, Go, Rust, Python), `Qwen4-35B-A3B` missed **only 2 individual subtests** (`10/11` inventory in `16-repo-order-service`, `56/57` commerce in `17-marketplace-app`) and completed **18/18 tasks cleanly with zero 900 s timeouts**.
- **Why 35B/A3B + 20B CPU Engram fits 100% in 32 GB VRAM and beats 125B MoE:** `qwen4_moe` uses 40 layers (`10 × (3 × Gated DeltaNet + 1 × Sparse Attention)`), 256 experts (8 routed + 1 shared = 3B active), and a 1M native context. Because 30 of 40 layers are linear Gated DeltaNet (constant-size recurrent state) and only 10 are Sparse Attention, a full 131k `q8_0` KV cache (`-np 1`) takes `<1 GiB` VRAM. Unsloth's dynamic `UD-IQ4_NL` (`0.0474` KLD; `0.885` BFCL v3 tool-calling, ahead of `UD-Q8_K_XL`'s `0.870`, and `1.000` on 128K RULER) packs shard 1 (`21.58 GB` = core 35B MoE + built-in 2B MTP head) 100% into VRAM (`4.98 GiB` free VRAM) while `mmap`-paging shard 2 (`11.52 GB` = 20B layer-2 Engram `per_layer_token_embd`) from CPU/NVMe (`0 GB` VRAM), completely avoiding the ~42 GB system-RAM expert-offload footprint of 125B Qwen3.8 `IQ3_S`.
- **Preserved thinking + prefix caching vs. explicit reasoning verbosity:** `llama-server` auto-enables `--reasoning-preserve` for Qwen4's chat template, retaining `<think>` blocks across multi-step tool calls within a turn so LCP slot similarity stays at `98.8–99.9%` (`0.13 s` cached `append-32k` TTFT instead of re-prefilling 40–65k tokens per tool step). Compared to Looped Qwen3.8 (`T=2`), which compresses chain-of-thought in latent space (`277k` tokens, `56.1 min`), Qwen4-35B-A3B relies on thorough explicit test-time reasoning (`747k` tokens across 18 tasks, `204k` avg on hard canary), but its ~2.3× faster MTP decode (`198–239 tok/s`, `59–78.5%` draft acceptance) keeps end-to-end wall time competitive (`63.0 min` vs `76.3 min` Stock Qwen3.8) while pushing quality to `99.9`.
- **Engine comparison — Mainline `llama.cpp` (`UD-IQ4_NL`) vs. `Strata v0.2.26` (`strata-q4-lite` `0.1.74` `Balanced.strata`):** once [`Niko1221/Strata v0.2.26`](https://github.com/Niko1221/Strata/releases/tag/v0.2.26) added Qwen4 support via [`strata-engine/Qwen4-35B-A3B-Strata`](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata), we benchmarked the matching 100%-VRAM-resident `Balanced.strata` (`22.64 GB`, `4.85 bpw` QAT, `0.0266` KL) + `PLE-Q4.gguf` (`11.52 GB`) + `MTP.strata` (`0.38 GB`, `--spec 2`, `--kv int8`) on both machines (`4,526 MiB` min free VRAM on 5090; `34,677 MiB` on Strix Halo). **Mainline `llama.cpp` decisively wins on both platforms today:**
  1. **2.9–3.5× faster prefill on RTX 5090 (`8,300` vs `2,845 tok/s` @ 32k; `5.1 s` vs `14.9 s` TTFT) and 2.3–2.7× faster on Strix Halo (`974` vs `421 tok/s`; `43.5 s` vs `100.5 s` TTFT).**
  2. **1.3–1.8× faster decode on RTX 5090 (`198–239` vs `112–162 tok/s`), and active ROCm MTP speedup on Strix Halo (`44.9–65.2` vs `43.2–44.3 tok/s`):** event timestamps in Strix Halo's [`report.json`](../results/strix/strata-qwen4-35b-a3b-balanced-speed/report.json) show `strata-q4-lite` `hip-halo` emitting strictly single tokens every `22.5 ms` (`44.3 tok/s`) despite loading `MTP.strata`, whereas `llama.cpp`'s ROCm `draft-mtp` fires speculative multi-token batches for `+40.5%` decode throughput. *(One Strata bright spot on Strix Halo: `strata-q4-lite`'s `int8` KV decode stayed completely flat at **`43.1 tok/s` even at `108K` context**, whereas `llama.cpp` tapered from `65.2` to `~33.8 tok/s` at `101K`.)*
  3. **General LCP rollback prefix caching vs. strict append-only continuation:** `strata-q4-lite` `0.1.74` (`--conversation-cache-mib` is currently in `STRATA_SERVE_IGNORED`) caches exact append-only tool turns (`cache_n: 56,902`), but resets to `cache_n: 0` whenever a prompt diverges from the exact end of the previous generation. That caused full re-prefills both on `append-32k` (`15.5 s` vs `0.13 s` on 5090; `101.7 s` vs `0.25 s` on Strix) and whenever `opencode` sent concurrent `small_model` title/compaction requests (`6–15` full `cache_n=0` resets per session — costing `~2.5 min` extra on 5090 quality canary [`10.1 min` vs `3.9 min`], `~22.6 min` extra on Strix Halo quality canary [`55.7 min` vs `38.1 min`], and pushing 5090 hard-canary wall time to `32.1 min` avg vs `18.7 min`). Mainline `llama.cpp`'s LCP checkpoint cache rolled back cleanly to all `83,777` shared tokens across interleaved `opencode` requests with **zero** full re-prefills.
  4. **Daily-driver feature parity:** standalone `.strata` Linux builds in `v0.2.26` do not yet enable vision (`STRATA_BUILD_FLAG_READY["vision"] = False`) and reject `reasoning_effort` values `"medium"`/`"max"`, whereas `llama.cpp` served `256K–380K` context + `mmproj-BF16.gguf` vision + `1800 s` idle-sleep at `~204 tok/s` (and our live 5090 container has since moved to `Muse Glimmer 1.5` on Basalt `v0.10-dev` with `512K` `int8` KV, `4` slots, `DFlash-2`, dynamic image+video vision, lazy load, and `1800 s` idle-unload; see [setup.md](setup.md#running-it-as-a-user-service)). (Note [`jesdga/Qwen4-35B-A3B-Basalt`](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) has also appeared on Hugging Face alongside Basalt `v0.10`'s `qwen4exp` support.)

**Key findings on Looped Qwen3.8 (`T=2`):**
- **#3 overall quality (`99.3 / 100`) with extreme token efficiency:** 15 of 18 perfect 100s, **100.0** on `10-latent-cve-restore` (vs 75.0 Stock Qwen, 37.5 Inkling), **99.3** on the 37-file `17-marketplace-app` (144/145 hidden tests, ahead of Stock Qwen's 98.6 and Claude Opus 4.6's 95.2), and **18 for 18 clean finishes with zero 900 s timeouts** (Stock Qwen timed out twice).
- **Massive token compression (`-59.2%`: `277k` vs `680k` tokens):** spending recurrent compute in latent space (`L16..31` looped twice) cut output tokens by more than half across the 18 tasks, making Looped Qwen3.8 **26.5% faster end-to-end (`56.1 min` vs `76.3 min`)** even though it ran on Strata at `82–96` tok/s instead of Basalt at `223–231` tok/s. Once Basalt finishes its `--loop-adapter` port (PR `#1161`), wall time should drop further.

**Looping and tuning findings on Inkling 2 Mini:**
- **`02-edge-csv` (900 s timeout, 263 reqs) was a genuine failure loop:** after writing a 100.0 solution, Inkling hit `finish_reason: "length"` (32,768 tokens) 9 times on long inline heredocs, causing truncated tool calls to parse as empty `shell({})` and retry indefinitely.
- **`14-edge-semver` (796 s, 280 reqs) was not a loop:** it discovered `/usr/lib/node_modules/semver` in `/usr` and ran 278 differential-fuzzing checks against `node-semver` before stopping cleanly with 100.0 (Qwen3.8 took 848 s on the same task).
- **Mitigation knobs in Basalt `v0.5.7`:** Inkling defaults to `reasoning-effort: high` (0.9) and `temp: 1.0` with no reasoning cap (`thinking-loop-tokens=256` only catches single-token repetition). Setting `"reasoning-effort": "medium"` (0.7), `"reasoning-budget-tokens": 8192`–`12288`, and a small `"presence-penalty"` (0.1–0.2) can curb runaway turns and prevent truncated `shell({})` loops.

## Conclusions

- **`Muse Glimmer 1.5` (`30B NVFP4` + `DFlash-2` on Basalt `v0.10-dev`) is the #1 local coding model and engine combination on the RTX 5090 (`100.0 / 100` [`99.96`] on `benchmark-v3`, `100 / 100 / 100` in `4.2 min` avg on the hard canary).** It solved 17 of 18 `benchmark-v3` tasks at `100.0` (missing 1 subtest out of the entire suite, with 0 timeouts) in **`30.7 min` (`292k` tokens)** — **`2.05×` faster than `Qwen4-35B-A3B` (`63.0 min`, `747k` tokens)** and **`4.4×` faster on the hard canary (`4.2 min` vs `18.7 min`)**, while fitting 100% in VRAM with **`9.51 GiB` free VRAM and `0 GB` host RAM offload** (`297–343 tok/s` canary decode, `437 tok/s` peak on code/tool turns, `10,586 tok/s` 32k prefill, `0.12 s` cached append TTFT, plus image/video vision and continuous batching).
- **`Qwen4-35B-A3B UD-IQ4_NL` (`unsloth/Qwen4-35B-A3B-GGUF` on mainline `llama.cpp`) is #2 on the RTX 5090 (`99.9 / 100` [`99.87`] on `benchmark-v3`, `100 / 100 / 100` on the hard canary) and remains #1 on AMD Strix Halo, outperforming `Strata v0.2.26` (`Balanced.strata`) by `1.5–2.9×` across prefill, decode, and agent wall time.** It solved 16 of 18 `benchmark-v3` tasks at `100.0` (missing 2 single subtests across the remaining two tasks, with zero timeouts in `63.0 min`), sustains `198–239 tok/s` decode (`8,300 tok/s` 32k prefill, `0.13 s` cached append TTFT), preserves LCP prefix caches across concurrent `opencode` `small_model` calls (`3.9 min` quality canary, `18.7 min` hard canary vs Strata `v0.2.26`'s `10.1 min` and `32.1 min`), and fits 100% of its 35B MoE + 2B MTP weights in 32 GB RTX 5090 VRAM (`4.98 GiB` free VRAM) while `mmap`-paging the 20B Engram (`11.52 GB`) from CPU/NVMe.
- **Looped Qwen3.8 Flash-Next `IQ3_S` (`T=2`, `sliderforthewin/Looped-Qwen3.8-Flash-Next` 281 MB overlay) is #3 in coding quality (`99.3 / 100` on `benchmark-v3`) and #1 in raw token count (`277k`).** It beat Stock Qwen3.8 `IQ3_S` (`98.4`) while emitting **59% fewer tokens** (`277k` vs `680k`) and finishing all 18 tasks in **`56.1 min`** with zero timeouts.
- **Stock Qwen3.8 Flash-Next `IQ3_S` on Basalt `v0.5.7` (`98.4 / 100`)** delivers `223–231` tok/s decode and `5.2 s` 32k TTFT, though it requires ~42 GB of host RAM for cold MoE experts.
- **Inkling 2 Mini (`NVFP4-MX8` / `Unbound v3`) on Basalt `v0.5.7` retains the fastest cold 32k prefill (`15,577 tok/s`, `2.1 s` TTFT),** fits 100% in VRAM (`6.57 GiB` free VRAM, `0 GB` RAM offload), and scored **`94.3 / 100`** on `benchmark-v3` (`34.1 min`, `772k` tokens) and `100 / 100 / 100` (`9.8 min` avg) on the hard canary, but `Muse Glimmer 1.5` now surpasses it in coding accuracy (`100.0` vs `94.3`), end-to-end wall time (`30.7 min` vs `34.1 min` on `v3`; `4.2 min` vs `9.8 min` on hard canary), token efficiency (`292k` vs `772k`), and free VRAM (`9.51 GiB` vs `6.57 GiB`).
- **Basalt beats Strata on raw tok/s on the 5090** for every stock model tested: 2.2–2.5× faster for Inkling 2 Mini, 1.5× for Qwen Q2_0, and 1.3× for IQ3_S.
- **Qwen3.8 Q2_0 on Basalt** is still the fastest raw decode for Qwen3.8 (377–400 tok/s, 5.5 min avg hard canary).
- **UD-Q4_K_XL isn't practical on either machine** with this setup.
- **On the Strix Halo**, **`Qwen4-35B-A3B UD-IQ4_NL` (`llama.cpp` ROCm `gfx1151`) is the clear winner over both Qwen3.8 and `Strata v0.2.26` (`Balanced.strata`):** it fits easily in 4.5-bit precision (**37.6 GiB VRAM free**, **28.0 GiB RAM free**), prefills **2.9× faster** than Qwen3.8 `IQ3_S` and **2.3× faster** than Strata `v0.2.26` (`974` vs `338` and `421 tok/s`; `43.5 s` vs `126 s` and `100.5 s` TTFT; `0.25 s` vs `101.7 s` cached append TTFT), decodes at **45–65 tok/s** (`+40.5%` from ROCm MTP vs `43–44 tok/s` single-token decode on Strata `v0.2.26`), and finished the quality canary **1.5× faster** (`38.1 min` vs `55.7 min`, both **100 / 100**; [`strix/qwen4-35b-a3b-iq4_nl-quality`](../results/strix/qwen4-35b-a3b-iq4_nl-quality), [`strix/strata-qwen4-35b-a3b-balanced-quality`](../results/strix/strata-qwen4-35b-a3b-balanced-quality)), though Strata `v0.2.26`'s `int8` KV notably held a flatter `43.1 tok/s` decode at `108k` context (`~33–35 tok/s` on `llama.cpp` at `101k`). Inkling 2 Mini `SQ-20` also fits effortlessly (41.9 GiB VRAM free) and prefills in 51 s, but decodes slower (14–25 tok/s) because its 3× looped middle layers are memory-bandwidth bound on LPDDR5X.

### Alternative engine note: Ingine (not yet benchmarked)

[Ingine](https://github.com/satellitedown/inkling-2-mini-abliterated-ingine) is a single-model C++/CUDA inference engine built specifically for Inkling 2 Mini on an RTX 5090 (`sm_120a`, CUDA 13, ≥32 GB VRAM). It is **not a Basalt replacement**:
- **Single-model only:** loads raw `thinkingmachines/Inkling-2-Mini` safetensors directly, cannot serve Qwen3.8, has no multi-model router, no elastic RAM expert offload (256K max context vs Basalt's 1M), and no Strix Halo / AMD support.
- **Prefill vs. decode trade-off:** its claimed prefill (6,200–10,900 tok/s) is slower than Basalt `v0.5.7`'s measured 15,577 tok/s, while its claimed DSpark decode (490–560 tok/s, ~300 plain) is higher than our Basalt canary (250–346 tok/s).
- **When it may be worth benchmarking later:** (1) testing whether faster DSpark decode reduces Inkling's 9.8 min hard-canary wall time on long 140k–204k-token reasoning sessions; (2) built-in runtime abliteration (`inkling-2-mini-abliterated.safetensors`) without modifying weights; (3) spare-VRAM multi-conversation caching (plus the `ingine-batch` fork) for parallel subagents.

**Limits of this evidence:**
- It covers one kind of task: small Python projects with up to about 85k tokens of context.
- Each version ran three times at most per server.
- Basalt was tested only on the 5090.
- 2-bit versions usually lose quality first on very long contexts (over 100k tokens) and on larger codebases, and neither was tested here.
