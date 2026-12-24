# Setup and running

## Requirements

- **OS:** Linux, with [bubblewrap](https://github.com/containers/bubblewrap) (`bwrap`), `socat`, `git`, `curl`, `rsync` and Python 3.11 or newer.
- **Strata:** installed. These runs used control 0.1.51 on the 5090, and 0.1.45.3 `hip-halo` on the Strix Halo.
- **Basalt (`v0.5.7` for Inkling 2 Mini + Qwen3.8):** see [Basalt on the 5090](#basalt-on-the-5090) below.
- **opencode:** version 2.1.4 (Qwen3.8 runs) or 2.4.2 (Inkling 2 Mini runs). The sandbox binds the native binary, not the Node launcher. Its default path assumes a [mise](https://mise.jdx.dev) install; point `OPENCODE_BINARY` at your own copy if it lives elsewhere.
- **Model files:** GGUF + Strata MTP draft for Qwen3.8; single-file `.basalt` (`jesdga/Inkling-2-Mini-Basalt`) or `.strata` (`strata-engine/Inkling-2-Mini-Strata`, `SQ-20`) for Inkling 2 Mini.

## Environment overrides

| Variable | Used by | Default |
|---|---|---|
| `STRATA` | `run_quality.sh`, `run_hard.sh` | `~/.local/share/strata/components/control/0.1.51/bin/strata` |
| `OPENCODE_BINARY` | all coding canaries | the mise opencode 2.1.4 native binary |
| `REPS` | `run_hard.sh` | `3` |
| `BASALT_DIR` | `run_basalt.sh` | `~/Projects/local-llm/basalt/src` (a built Basalt checkout) |
| `BASALT_PY` | `run_basalt.sh` | `~/Projects/local-llm/basalt/venv/bin/python` |
| `REPS` | `run_basalt.sh` | `3` |
| `STRIX_HOST` | `run_strix.sh`, `strix_relay.sh` | `192.168.0.90` |
| `STRIX_PY`, `STRIX_STRATA` | `run_strix.sh` | the Strata 0.1.45.3 terminal install on the Strix |

## Server configs

All engine state, weights and serving configs live in `~/Projects/local-llm`
(see the repository README). The drivers take `LOCAL_LLM` (default
`~/Projects/local-llm`) and read configs from `$LOCAL_LLM/strata`.

Strata server configs are in [`configs/5090`](../configs/5090) and [`configs/strix`](../configs/strix). The drivers read the 5090 ones from `~/Projects/local-llm/strata/qwen-<version>.json`, so copy them there and edit the model and pack paths. That tree holds the models and packs (about 277 GB), so it lives outside this repository.

The key flags:
- **5090:**
  - `--vram-elastic --vram-reserve-mib 4096`, which leaves room for the desktop;
  - `--kv int8 --max-context 131072`;
  - `--spec 4` with the MTP draft.
- **Strix:**
  - `--resident-experts` (or `--resident-budget-gib 38` for Q4_K_XL);
  - `--kv int8 --max-context 131072`;
  - `STRATA_RESIDENT_HEADROOM_GIB=8`.

## Basalt on the 5090

[Basalt](https://github.com/jesdga95/basalt) is a Strata fork for Blackwell GPUs (sm_120, CUDA 13). It serves single-file `.basalt` packs instead of Strata's GGUF plus pack. Everything lives in `~/Projects/local-llm/basalt/`, outside this repository:

```sh
mkdir -p ~/Projects/local-llm/basalt && cd ~/Projects/local-llm/basalt
git clone https://github.com/jesdga95/basalt src
git -C src checkout v0.2.1        # pinned release; build as its README describes:
#   cd src && cmake -S . -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j
#   (needs CMake ≥3.24, a C++20 compiler, CUDA 13, and CMAKE_CUDA_ARCHITECTURES=120 for the 5090)
python3 -m venv venv
venv/bin/pip install -r src/requirements.txt
hf download jesdga/Qwen3.8-Flash-Next-Basalt \
  Qwen3.8-FN-GSQ-RCO-Q2_0.basalt Qwen3.8-FN-GSQ-RCO-IQ3_S.basalt \
  --local-dir models          # about 157 GB for both

```

**Engine version / pack format.** Pinned at **v0.2.1** (was commit `5554887`). v0.2.x reads `.basalt`
**format v2**; the packs on Hugging Face and any built before the bump are **v1**, and a v2 engine
refuses them (`.basalt version 1, this build reads version 2`). Upgrade each pack in place — byte-for-byte,
no re-quantizing, ~80 s and ~80 GB of free disk per pack — then swap it in:

```sh
cd ~/Projects/local-llm/basalt
venv/bin/python src/tools/migrations/basalt_v1_to_v2.py \
  models/Qwen3.8-FN-GSQ-RCO-IQ3_S.basalt models/IQ3_S.v2.basalt
mv models/Qwen3.8-FN-GSQ-RCO-IQ3_S.basalt{,.v1.bak}   # keep until verified
mv models/IQ3_S.v2.basalt models/Qwen3.8-FN-GSQ-RCO-IQ3_S.basalt
```

The `Q2_0` pack is still v1 — migrate it the same way before serving it on a v0.2.x+ engine.

### Inkling 2 Mini on Basalt `v0.5.7` and Strata `v0.2.22`

- **Basalt `v0.5.7` (5090):** prebuilt Linux x64 binaries (`basalt-v0.5.7-linux-x64.tar.gz`) support `jesdga/Inkling-2-Mini-Basalt` (`Inkling-2-Mini-NVFP4-MX8.basalt`, 19.6 GB) with `--kv fp8`, built-in DSpark drafting, and `--vision dynamic`. Basalt `v0.5.x` requires **v2 config files** (`"version": 2`, `"models": [...]`) and supports serving multiple models on one port with on-demand swapping. See [`configs/5090/basalt-inkling2-mini.json`](../configs/5090/basalt-inkling2-mini.json).
- **Strata `v0.2.22` (5090 & Strix Halo):** uses the dedicated `strata-inkling` shape engine (`0.1.69` CUDA 13 on the 5090, `0.1.67` `hip-halo` on Strix Halo) with `strata-engine/Inkling-2-Mini-Strata` (`Inkling-2-Mini-SQ-20.strata`, 19.35 GB). Export the chat template (`strata-inkling --export-tokenizer`) and build Strata's serve tokenizer directory with `tools/inkling_tokenizer.py --hf-json tokenizer.json --template chat_template.jinja --out <dir>`. See [`configs/5090/strata-inkling2-mini-sq20.json`](../configs/5090/strata-inkling2-mini-sq20.json) and [`configs/strix/inkling2-mini-sq20.json`](../configs/strix/inkling2-mini-sq20.json).

### `Muse Glimmer 1.5` & `DeepSeek-V4.1-Flash-1214` on Basalt `v0.11.0`

- **Engine:** build [`jesdga95/basalt`](https://github.com/jesdga95/basalt) `main` (`v0.11.0`, commit `f3718cabeb+`) on Blackwell (`sm_120`, CUDA 13.5 + AVX-512) with `cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBASALT_MODELS="museglimmer;deepseek41" && cmake --build build -j"$(nproc)"` (compiles a single `bin/basalt` serving both architectures and provisions `.venv` via `uv sync --locked`).
- **Weights:**
  - `Muse-Glimmer-1.5-30B-NVFP4.basalt` (`19.31 GB` / `17.98 GiB`, Apache 2.0 — lossless repack of [`meta-models/Muse-Glimmer-1.5-30B-NVFP4`](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4) + [`meta-models/Muse-Glimmer-1.5-30B-NVFP4-assistant`](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4-assistant) DFlash-2 16-token block drafter + 50-layer ViT-G/14 vision/video tower) from [`jesdga/Muse-Glimmer-1.5-Basalt`](https://huggingface.co/jesdga/Muse-Glimmer-1.5-Basalt).
  - `DeepSeek-V4.1-Flash-1214-STQ-1.750bpw-v2.basalt` (`300.09 GB` / `279.48 GiB`, MIT — `122.1 GiB` active weights + `150.2 GiB` `Q6_K` Engram streamed directly from NVMe with `0 GiB` RAM via `ple-io: "direct"`, native `1214` `MXFP8/BF16` trunk, `Q8_0` `DSpark` drafter, and `BF16` vision projector) from [`florian862-art/DeepSeek-V4.1-Flash-1214-STQ-Basalt`](https://huggingface.co/florian862-art/DeepSeek-V4.1-Flash-1214-STQ-Basalt). Both packs are archived in `HF_HOME=/mnt/gigachad/hf-cache` and staged onto local NVMe (`~/Projects/local-llm/basalt/models/`) — mandatory for `DeepSeek` so `O_DIRECT` Engram and cold-expert reads hit local PCIe NVMe (`~7 GB/s`) rather than NFS.
- **Configs (`version: 2`):**
  - `Muse Glimmer 1.5`: [`configs/5090/basalt-muse-glimmer-1.5.json`](../configs/5090/basalt-muse-glimmer-1.5.json) (`16.3–18.0 GiB` GPU footprint, `0 GB` host RAM offload, `kv: "int8"`, `spec: 16`).
  - `DeepSeek-V4.1-Flash-1214`: [`configs/5090/basalt-deepseek-v4.1-flash-1214.json`](../configs/5090/basalt-deepseek-v4.1-flash-1214.json) (exact routing) and [`configs/5090/basalt-deepseek-v4.1-flash-1214-tuned.json`](../configs/5090/basalt-deepseek-v4.1-flash-1214-tuned.json) (`kv: "fp8"`, `ple-io: "direct"`, `vram-reserve-mib: 4608`, `ram-reserve-mib: 8192`, `route-prior: 0.1`, `route-tail-skip: 5`, `max-running: 2`, `conversation-cache-mib: 1024` with `conversation-cache-page-lock: "off"`).

### `Qwen4-35B-A3B` (`unsloth/Qwen4-35B-A3B-GGUF` `UD-IQ4_NL`) on mainline `llama.cpp`

- **Engine:** build mainline [`ggml-org/llama.cpp`](https://github.com/ggml-org/llama.cpp) (`1.1.0-dev`, commit `59b7165+`) in `~/Projects/local-llm/llama.cpp` with `-DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=120`. (At Qwen4 release time, Strata `v0.2.25` had no Qwen4 support and Basalt `v0.6.2` / PR `#1242` had only pre-weight scaffolding.)
- **Weights:** download `UD-IQ4_NL/*` (`33.1 GB` across two shards: `21.58 GB` core 35B MoE + 2B MTP head in shard 1, `11.52 GB` 20B Engram in shard 2) from [`unsloth/Qwen4-35B-A3B-GGUF`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) into `HF_HOME=/mnt/gigachad/hf-cache` and stage onto local NVMe (`~/Projects/local-llm/models/qwen4-35b-a3b/UD-IQ4_NL/`) so `mmap` page faults hit local NVMe rather than NFS.
- **Required flags on the 5090:** `--spec-type draft-mtp --spec-draft-n-max 2 -ngl 999 -fa on --jinja -np 1 -c 131072 -ctk q8_0 -ctv q8_0 --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0`. Note `-np 1` keeps the full 131k context for the benchmark slot while preserving `4.98 GiB` free VRAM; `llama-server` enables preserved thinking (`--reasoning-preserve`) automatically for Qwen4's chat template, keeping prefix caching intact across multi-step `opencode` tool calls. See [`configs/5090/llamacpp-qwen4-35b-a3b-iq4_nl.json`](../configs/5090/llamacpp-qwen4-35b-a3b-iq4_nl.json).
- **Strix Halo (`gfx1151` ROCm 7.2.1):** build mainline `llama.cpp` with `-DGGML_HIP=ON -DAMDGPU_TARGETS="gfx1151" -DCMAKE_POSITION_INDEPENDENT_CODE=ON` (`local/llamacpp-rocm:qwen4`) and run with `HSA_OVERRIDE_GFX_VERSION=11.5.1`, `GGML_HIP_NO_VMM=1`, and `-lm dio` (direct I/O prevents GTT `mmap` lockups on Strix Halo) plus `-ctkd q8_0 -ctvd q8_0`. See [`configs/strix/llamacpp-qwen4-35b-a3b-iq4_nl.json`](../configs/strix/llamacpp-qwen4-35b-a3b-iq4_nl.json).

### `Qwen4-35B-A3B` (`strata-engine/Qwen4-35B-A3B-Strata` `Balanced`) on Strata `v0.2.26`

- **Engine:** [`Niko1221/Strata`](https://github.com/Niko1221/Strata) release [`v0.2.26`](https://github.com/Niko1221/Strata/releases/tag/v0.2.26) introduces Qwen4 support via `strata-control` `0.1.74` and the standalone `strata-q4-lite` `0.1.74` binary (`cuda13` on the RTX 5090, `hip-halo` on the Strix Halo). Extract `strata-control-0.1.74-linux-x86_64.tar.gz` **without** `--strip-components=1` (the archive has no top-level wrapper folder).
- **Weights & tokenizer:** download `Qwen4-35B-A3B-Balanced.strata` (`22.64 GB`, `4.85 bpw` QAT, `0.0266` KL), `Qwen4-35B-A3B-PLE-Q4.gguf` (`11.52 GB` CPU/NVMe `mmap` Engram), `Qwen4-35B-A3B-MTP.strata` (`0.38 GB`), and `tokenizer/*` from [`strata-engine/Qwen4-35B-A3B-Strata`](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata) into `HF_HOME=/mnt/gigachad/hf-cache`, stage the model files onto local NVMe for benchmarking (`models/`), and build Strata's serve tokenizer folder via `strata_tokenizer.extract_hf(..., pre="qwen35")`.
- **Config rules (`arch: "qwen4exp_q4_lite"`):** pass `--model`, `--ple-gguf`, `--max-ctx 131072`, `--kv int8`, and (on the 5090) `--vram-reserve 4608` in `"args"`. Configure MTP via top-level JSON keys `"qwen4_mtp": "<path>/Qwen4-35B-A3B-MTP.strata"` and `"qwen4_mtp_mode": "on"` (Control translates these to `--mtp <path> --spec 2`; do **not** put `--mtp` inside `"args"`, which Control interprets as Qwen3.8's MTP directory). Note `qwen4_dialect.py` only accepts `reasoning_effort` values `"off"`, `"low"`, `"high"` (default), and `"xhigh"` (rejecting `"medium"`/`"max"`), and standalone `.strata` Linux builds in `0.2.26` have `STRATA_BUILD_FLAG_READY["vision"] = False`. See [`configs/5090/strata-qwen4-35b-a3b-balanced.json`](../configs/5090/strata-qwen4-35b-a3b-balanced.json) and [`configs/strix/strata-qwen4-35b-a3b-balanced.json`](../configs/strix/strata-qwen4-35b-a3b-balanced.json).

### Looped Qwen3.8 Flash-Next (`sliderforthewin/Looped-Qwen3.8-Flash-Next`) on `alesha-pro/Strata`

- **Adapter:** [`sliderforthewin/Looped-Qwen3.8-Flash-Next`](https://huggingface.co/sliderforthewin/Looped-Qwen3.8-Flash-Next) (`ckpt_final.safetensors` + `ckpt_final.json`, 281 MB) overlays `T=2` middle-layer recurrence (`L16..31` looped twice) onto frozen `Qwen3.8-Flash-Next` (`IQ3_S` Strata pack + GGUFs + refusal vector) with 0 GB extra base memory.
- **Engine:** build [`alesha-pro/Strata`](https://github.com/alesha-pro/Strata) (`feat/looped-qwen4exp`) with `-DSTRATA_ENABLE_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=120`.
- **Required flags on the 5090:** pass `--loop-adapter <path>/ckpt_final.safetensors --loop-passes 2 --lookup-max-t 8` (looped GDN commit limits verify windows to 8 tokens) and `--vram-reserve-mib 5120` (accounts for the FP32 loop adapter and extra `T=2` state buffers while keeping >4 GiB desktop VRAM free). See [`configs/5090/strata-looped-qwen-iq3_s.json`](../configs/5090/strata-looped-qwen-iq3_s.json).

The server configs are [`configs/5090/basalt-q2_0.json`](../configs/5090/basalt-q2_0.json) and [`basalt-iq3_s.json`](../configs/5090/basalt-iq3_s.json). Model paths in them are relative to the config file. The key settings:
- `kv: int8` and `max-context: 131072`, the same as the Strata runs;
- `vram-reserve-mib: 4608`. Basalt counts its scratch space against this reserve. At 4096, free VRAM came out at about 4.0 GB with the desktop running, so it was raised to keep a margin;
- the defaults for everything else, including MTP speculative decoding and experts kept in system RAM. IQ3_S needs about 42 GB of free RAM.

`basalt serve` needs absolute paths for `--python`; the driver passes them.

### Image input (vision)

The `jesdga/Qwen3.8-Flash-Next-Basalt` packs already embed the vision projector (`vision/mmproj` +
`vision/text_vocab` sections survive the v1→v2 migration), so no external mmproj is needed. Vision is a
**server** option, not an engine flag, and it is **off unless you ask for it**. Two settings turn it on:

- `"vision": "dynamic"` — the image encoder runs inside the engine on the main GPU, borrowing expert-cache
  slots only while it reads an image (no resident VRAM cost; load is per-image). `"cpu"` or a GPU number
  (sidecar via `bin/basalt-vision`) are the other modes; booleans are refused.
- `"lazy": false` on Basalt `v0.2.x`–`v0.5.x` (where `lazy: true` dropped image input). **On Basalt `v0.10+`, `"lazy": true` preserves `"vision": "dynamic"` (images + FFmpeg video)** while starting unloaded at `0 MB` VRAM and waking on the first request (`--lazy` only drops external sidecar encoders). `idle-unload` also preserves `--vision` across unload/reload cycles.

A minimal vision-enabled serving config (`~/.config/basalt/qwen-iq3_s.json` on this box, port 8080, also
carrying the refusal-direction control vector):

```json
{ "server": { "model": "…/Qwen3.8-FN-GSQ-RCO-IQ3_S.basalt", "gpu": "0", "port": 8080,
              "lazy": false, "idle-unload": 600, "vision": "dynamic" },
  "engine": { "max-context": 262144, "kv": "int8", "vram-reserve-mib": 4608 } }
```

Verify: the startup log should print `vision mode=dynamic gpu=0 … load=per-image`, and an OpenAI
`chat/completions` call with an `image_url` returns a real answer (a solid-red test image → "Red").
This survives `idle-unload`: after the engine unloads and the next request reloads it, the log shows
`weights loaded … images=on` and images still work.

### Running it as a user service

Live serving on this machine runs **both `Muse Glimmer 1.5` (`30B NVFP4` + `DFlash-2` + ViT-G/14 vision/video) and `DeepSeek-V4.1-Flash-1214` (`763B STQ-1.750bpw-v2` + `DSpark` + BF16 vision)** in the hardened `local/basalt:muse-glimmer-1.5` Docker container (Basalt `v0.11.0` `f3718cabeb` + CUDA 13.5 + AVX-512 + FFmpeg 9) managed by `~/Projects/local-llm/basalt/compose.yaml` and supervised by `~/.config/systemd/user/basalt.service`. Configured via `~/.config/basalt/muse-glimmer-1.5.json` (`version: 2`, `lazy: true`, `max-loaded-models: 1`), it serves three selectable router presets on `127.0.0.1:8080` (`/v1/chat/completions`, `/v1/responses`, `/v1/messages`) with automatic on-demand model swapping:

- **`muse-glimmer-1.5-30b-nvfp4` (`512K` `int8` KV — default fast daily driver):** `524,288` (`512K`) `int8` KV (`~715K` Qwen4-equivalent tokens; `6.9 KiB/tok`, KLD `0.0493`, `+5%` faster decode than `nvfp4`), **`4` concurrent continuous-batching slots** (`max-running: 4`), `spec: 16` (`DFlash-2`), parallel tool-call grammar, `vision: "dynamic"` (images + video), and `vram-reserve-mib: 1024` (`~8.5–9.7 GiB` free VRAM at normal context lengths, `0 GB` host RAM offload).
- **`muse-glimmer-1.5-30b-1m` (`1M` `nvfp4` KV — full `1,048,576` native context):** Meta's hybrid KV recipe (`3.7 KiB/tok` `nvfp4` global + `fp16` sliding rings; KLD `0.0538`), `max-running: 4`, `spec: 16`, `vision: "dynamic"`, `vram-reserve-mib: 1024`.
- **`deepseek-v4.1-flash-1214` (`512K` `fp8` KV — 763B MoE + NVMe-streamed Engram deep thinker):** `524,288` (`512K`) `fp8` MLA KV (`992 bytes/tok` = `0.48 GiB` at full `512K`), `ple-io: "direct"`, `vram-reserve-mib: 4608` (elastic VRAM expert cache fits even alongside heavy desktop 3D apps/games), `ram-reserve-mib: 8192`, `route-prior: 0.1`, `route-tail-skip: 5`, `max-running: 2`, and `vision: "dynamic"` (images).
- **Per-model persistent conversation KV caches:** `16 GiB` DDR5 RAM + `16 GiB` NVMe disk tiers per `Muse Glimmer 1.5` preset (`/cache/conversations-512k-int8`, `/cache/conversations-1m-nvfp4`) and `2 GiB` pageable RAM (`conversation-cache-page-lock: "off"`) + `8 GiB` NVMe disk tier for `DeepSeek-V4.1-Flash-1214` (`/cache/conversations-deepseek-v41`), persisting long conversations (`>=8,192` tokens) across model swaps, `idle-sleep`, `idle-unload`, and container restarts.
- **On-demand lifecycle:** `lazy: true` (`0 MB` VRAM and `0 MB` model RAM at boot), `idle-sleep: 900` on Muse Glimmer, `idle-unload: 3600` on all presets, and `basalt-unload` (`~/Projects/local-llm/bin/basalt-unload` -> `~/.local/bin/basalt-unload`, `-s` for live VRAM + RAM status) for immediate manual release with `auto_load` preserved.
- **OpenCode integration (`~/.config/opencode/opencode.json`):** exposed under provider `basalt-5090` (`timeout` / `headerTimeout: 1800000` [30 min], `chunkTimeout: 600000` [10 min]) as `basalt-5090/muse-glimmer-1.5-30b-nvfp4` (`512K`), `basalt-5090/muse-glimmer-1.5-30b-1m` (`1M`), and `basalt-5090/deepseek-v4.1-flash-1214` (`512K`), plus selectable via `--model` in `/local-llm` (`delegate_llm.py`). See `~/Projects/local-llm/README.md` for the container recipe and hardening details.

## Building packs

Strata serves each version from a pack built from its GGUF:

| Version | Tools |
|---|---|
| Q2_0 | `strata_pack.py build`, then `pack_index.py` and `strata_tokenizer.py` |
| IQ3_XXS, IQ3_S | `iq_pack.py` |
| UD-Q4_K_XL (Unsloth) | `iq_pack.py --compat-bf16` |

[`bench/strix_build_pack.sh`](../bench/strix_build_pack.sh) has the exact commands used on the Strix. It deliberately builds into its own folder. Strata's `setup.py --data-dir` moves model files from other installs on the same drive, so it was avoided on a shared machine.

## Running

### 5090

```sh
bench/run_quality.sh q2_0 iq3_xxs iq3_s      # quality canary, one run per version
REPS=3 bench/run_hard.sh q2_0 iq3_s          # hard canary, three runs per version
```

Both drivers:
- start one server per version on port 18082, and refuse to start if that port is already in use;
- check that the server reports the expected model name before any test runs;
- stop the server's whole process group when they finish or are interrupted;
- skip runs that already have a completed report, so a stopped batch can be resumed.

For Basalt:

```sh
REPS=3 bench/run_basalt.sh q2_0 iq3_s       # speed canary, then three hard runs per version
```

It works the same way as the Strata drivers, and writes to `results/basalt/<version>-speed` and `results/basalt/<version>-hard-r<n>`.

To run a single canary against a server that is already up:

```sh
python3 bench/hard_canary.py --base-url http://127.0.0.1:18082/v1 \
  --model qwen3.8-flash-next-q2_0 --label my-run --output results/hard/my-run
```

To see the long first prompt without running anything, add `--print-prompt`.

### Strix Halo

```sh
bench/run_strix.sh q2_0 iq3_xxs iq3_s
```

For each version it:
1. runs the speed canary on the Strix itself, then copies the report back;
2. starts the server on the Strix, port 18083;
3. runs the quality canary here, sandboxed as usual, against that server.

That Strix's sshd sets `AllowTcpForwarding no`, so `ssh -L` won't work. Instead:
- a local `socat` listener runs [`bench/strix_relay.sh`](../bench/strix_relay.sh) for each connection;
- the relay carries the bytes over an SSH command, reusing one shared SSH connection.

The Strix normally hosts the non-coding benchmark's IQ3_S server on port 18081. It was stopped for these runs and restored afterwards; see [`results/strix/restore-18081.md`](../results/strix/restore-18081.md).

## Gotchas found along the way

- **Long prompts:** Linux limits a single command-line argument to 128 KiB. Prompts longer than 64 KiB are passed to opencode as an attached read-only file (`--file`).
- **Out-of-memory killer:** `systemd-oomd` kills the whole tmux scope under memory pressure. Run long batches detached with `setsid nohup`.
- **Remote launches:** `cd dir && setsid server &` over ssh keeps ssh's pipes open, so ssh never returns. Use `cd dir; setsid server > log 2>&1 < /dev/null &`.
- **Killing processes:** `pkill -f pattern` can match the shell that runs it. Kill by PID or process group instead.
- **"server was started without image input (--vision)":** the server is text-only. Vision is off by default; set `"vision": "dynamic"` (on Basalt `v0.2.x`–`v0.5.x`, also set `"lazy": false`; on Basalt `v0.10+`, `"lazy": true` works alongside `"vision": "dynamic"` — see [Image input](#image-input-vision)). The projector is already in the pack, so no `--vision-mmproj` is needed.
- **`.basalt version 1, this build reads version 2`:** the engine was upgraded across the format bump (v0.2.x) but the pack is still v1. Migrate it with `tools/migrations/basalt_v1_to_v2.py` (see [Engine version / pack format](#basalt-on-the-5090)); it does not re-quantize.
- **`hf download --include "UD-IQ4_NL/*" "mmproj-BF16.gguf"` skips `--include`:** `huggingface_hub` treats extra arguments after `--include <pattern>` as explicit positional filenames and logs `Ignoring '--include' since filenames have been explicitly set`. Pass `--include` once per pattern (`--include "UD-IQ4_NL/*" --include "mmproj-BF16.gguf"`) or run separate commands.
- **`llama-server` auto-parallel slots & Qwen4 `reasoning_effort`:** pass `-np 1` explicitly so `-c 131072` allocates the full 131k context to a single slot rather than splitting across auto-parallel slots; also avoid sending `{"chat_template_kwargs": {"reasoning_effort": "off"}}` alone to Qwen4's Jinja template (causes HTTP 500 in `llama-server`).
