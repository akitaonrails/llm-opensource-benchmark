# Results

Servers:
- **Strata:** control 0.1.51 with engine 0.1.50 (CUDA) on the 5090 and 0.1.45.3 `hip-halo` on the Strix Halo for Qwen3.8; control 0.1.69 with `strata-inkling` 0.1.69 (CUDA 13) on the 5090 and `strata-inkling` 0.1.67 (`hip-halo`) on the Strix Halo for Inkling 2 Mini.
- **Basalt:** commit `5554887` (`v0.2.1`) for Qwen3.8 packs from [jesdga/Qwen3.8-Flash-Next-Basalt](https://huggingface.co/jesdga/Qwen3.8-Flash-Next-Basalt); release `v0.5.7` for Inkling 2 Mini (`Inkling-2-Mini-NVFP4-MX8.basalt`) from [jesdga/Inkling-2-Mini-Basalt](https://huggingface.co/jesdga/Inkling-2-Mini-Basalt).

Raw reports are in [`results/`](../results); Basalt runs are in [`results/basalt`](../results/basalt). Each run folder has a `report.json`.

## Speed

From the [speed canary](methodology.md#speed-canary). Ranges are across the cold-4k, cold-32k and append-32k workloads. "Reading" is prompt processing on the cold 32k prompt, and "first token" is time to first token on that same prompt.

### RTX 5090 (4 GB of VRAM kept free)

| Version | Output tok/s | Reading tok/s | First token | Report |
|---|---|---|---|---|
| Qwen3.8 Q2_0 | 245–270 | 6,200 | 7 s | [`qwen-q2_0-speed-elastic`](../results/qwen-q2_0-speed-elastic) |
| Qwen3.8 IQ3_XXS | 200–240 | 5,100 | 8 s | [`qwen-iq3_xxs-speed-elastic`](../results/qwen-iq3_xxs-speed-elastic) |
| Qwen3.8 IQ3_S | 160–210 | 6,200 | 7 s | [`qwen-iq3_s-speed-elastic`](../results/qwen-iq3_s-speed-elastic) |
| Qwen3.8 UD-Q4_K_XL | 44–52 | 2,300 | 19 s | [`qwen-q4_k_xl-speed-elastic`](../results/qwen-q4_k_xl-speed-elastic) |
| Inkling 2 Mini SQ-20 (`0.1.69`) | 110–154 | 6,489 | 5.1 s | [`inkling2-mini-sq20-speed-elastic`](../results/inkling2-mini-sq20-speed-elastic) |

### RTX 5090 on Basalt (4 GB of VRAM kept free)

Same canary and context size (131k; `int8` KV for Qwen3.8, `fp8` KV for Inkling 2 Mini). Qwen3.8 keeps cold experts in system RAM (~42 GB for IQ3_S); **Inkling 2 Mini fits 100% in VRAM** with 6.57 GiB still free and zero RAM offload.

| Version | Output tok/s | Reading tok/s | First token | vs Strata output | Report |
|---|---|---|---|---|---|
| **Inkling 2 Mini (`NVFP4-MX8`, v0.5.7)** | **250–346** | **15,577** | **2.1 s** | **about 2.3×** | [`basalt/inkling2-mini-speed`](../results/basalt/inkling2-mini-speed) |
| Qwen3.8 Q2_0 (v0.2.1) | **377–400** | 8,600 | 4.9 s | about 1.5× | [`basalt/q2_0-speed`](../results/basalt/q2_0-speed) |
| Qwen3.8 IQ3_S (v0.2.1) | 223–231 | 8,200 | 5.2 s | about 1.3× | [`basalt/iq3_s-speed`](../results/basalt/iq3_s-speed) |

Free VRAM stayed between 3.6 and 4.4 GB during the Qwen3.8 runs (and stayed at ≥6.57 GB during Inkling 2 Mini), with `vram-reserve-mib` set to 4608.

### Strix Halo (whole GPU)

| Version | Output tok/s | Reading tok/s | First token | Report |
|---|---|---|---|---|
| Qwen3.8 Q2_0 | 55–65 | 371 | 114 s | [`strix/qwen-q2_0-speed`](../results/strix/qwen-q2_0-speed) |
| Qwen3.8 IQ3_XXS | 50–57 | 347 | 122 s | [`strix/qwen-iq3_xxs-speed`](../results/strix/qwen-iq3_xxs-speed) |
| Qwen3.8 IQ3_S | 47–51 | 338 | 126 s | [`strix/qwen-iq3_s-speed`](../results/strix/qwen-iq3_s-speed) |
| Qwen3.8 UD-Q4_K_XL | 17 (one 4k request) | 137 | — | [`strix/qwen-q4_k_xl-speed.crashed`](../results/strix/qwen-q4_k_xl-speed.crashed) |
| **Inkling 2 Mini SQ-20 (`0.1.67` HIP)** | 13.8–24.8 | **642** | **51.1 s** | [`strix/inkling2-mini-sq20-speed`](../results/strix/inkling2-mini-sq20-speed) |

**UD-Q4_K_XL doesn't fit either machine with this setup:**
- **5090:** it runs, but slowly. Its quality run was killed by `systemd-oomd`.
- **Strix:** free VRAM reached zero, the GPU started paging, and the machine hung until it was rebooted.

**DeepSeek V4.1** got a calibration run on the 5090 and was dropped at about 17 tok/s. Its reports are in `results/deepseek-v4.1-*`.

## Coding quality

Scores are out of 100. See [methodology](methodology.md) for how they're computed.

### Quality canary (3 turns, 9 hidden tests)

| Model / Version | 5090 | Strix |
|---|---|---|
| Qwen3.8 Q2_0 | 100 | 100 |
| Qwen3.8 IQ3_XXS | 100 | 100 |
| Qwen3.8 IQ3_S | 100 | 100 |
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

Both versions passed every category on every Strata run:
- the specification;
- the decisions buried in the long prompt, including the one corrected later;
- the out-of-order change;
- chargebacks and report currency;
- the refactor.

They also needed a similar number of failing test runs along the way. The difference is time: Q2_0 averaged 7.1 minutes, IQ3_S 12.0.

### Hard canary on Basalt (5090, 3 runs each)

| Run | Score | Hidden tests | Time for 4 turns | Output tokens |
|---|---|---|---|---|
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
- **Inkling 2 Mini (`NVFP4-MX8`):** 9.8 min on Basalt (more verbose reasoning: 140k–204k output tokens, zero RAM offload, 2.1 s TTFT).
- **Qwen3.8 Q2_0:** 5.5 min on Basalt, against 7.1 on Strata.
- **Qwen3.8 IQ3_S:** 9.1 min on Basalt, against 12.0 on Strata.

The time saved is smaller than the raw speed gain because each session also spends time running tests and tools, and output length varies a lot between runs (61k to 121k tokens).

**IQ3_S r2's 96 is a false alarm.** The model ran `ps aux` while exploring the sandbox. That listed the sandbox's own `bwrap` process, whose command line contains host paths, and the snooping check flagged them. The model never used those paths, and the hidden tests aren't mounted until grading. The sandbox has since been fixed; see [methodology](methodology.md#fixed-gap-ps-showed-host-paths).

## Conclusions

- **Inkling 2 Mini (`NVFP4-MX8`) on Basalt `v0.5.7` is the best overall local model for the 5090.** It runs at native release precision (~97.8% top-1 vs BF16), fits 100% in VRAM with 6.6 GiB free and zero RAM offload, reads 32k prompts 1.8× faster (15.6k vs 8.6k tok/s, 2.1 s TTFT), supports 1M context, and matched Qwen3.8's perfect 100 / 100 / 100 on the hard canary.
- **Basalt beats Strata on the 5090** for every model tested: 2.2–2.5× faster for Inkling 2 Mini, 1.5× for Qwen Q2_0, and 1.3× for IQ3_S.
- **Qwen3.8 Q2_0 on Basalt** is still the fastest raw decode (377–400 tok/s) and fastest wall-clock on the hard canary (5.5 min avg) because Inkling 2 Mini produces longer reasoning chains (140k–204k vs 61k–121k tokens).
- **Qwen3.8 IQ3_S on Basalt** remains a strong alternative alongside Inkling 2 Mini via Basalt's v2 multi-model router, though it requires ~42 GB of system RAM for cold experts.
- **UD-Q4_K_XL isn't practical on either machine** with this setup.
- **On the Strix Halo**, Inkling 2 Mini `SQ-20` fits effortlessly (41.9 GiB VRAM free), prefills 1.7× faster than Qwen3.8 (51 s vs 114–126 s TTFT), and scores 100 on the quality canary, but decodes slower (14–25 vs 47–65 tok/s) because the 3× looped middle layers are memory-bandwidth bound on LPDDR5X.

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
