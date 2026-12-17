# piper_cuda

CUDA-enabled Windows build of [Piper](https://github.com/OHF-Voice/piper1-gpl) 1.9.2
with a Piper 1.2.x-compatible command line.

This repository contains the compatibility-wrapper source, voice models and
test helpers, and third-party license texts. Prebuilt Windows binaries are
published in the Releases section of this repository:
[piper_cuda v1.9.2](https://github.com/rainman74/piper_cuda/releases/tag/v1.9.2)
(`piper_exe-1.9.2_x86_64.zip`).

## Contents

- `piper-cli-src/` — source of `piper-cli.exe` and `piper.exe`: a wrapper that
  maps Piper 1.2.x options (`-q`, `--json-input`, `--output_file`, ...) to the
  Piper 1.9.x `piper_tts` command line. The standalone `piper.exe` is built
  from this with PyInstaller. It accepts `-v`/`--version` for the version.
- `_test_speakers.py` — generates WAVs for every speaker of every multi-speaker
  voice, reading `_test_text.json` and `voices/*.onnx` + `*.onnx.json`.
  Pass `--cuda` to use CUDA and `--limit N` for a quick partial run.
- `_test_voices.cmd` — runs `_test_speakers.py`, then generates one WAV per
  single-speaker voice with the language-appropriate text from `_test_text.json`.
- `_test_text.json` — test sentences keyed by locale (`de_DE`, `en_GB`).
- `voices/` — Piper voice models (`.onnx`, stored with Git LFS), their
  `.onnx.json` configs, per-voice `.MODEL_CARD` files and voice license texts.
  See `voices/README.md` for the license of each voice.
- `onnxruntime_providers_cuda.dll` — ONNX Runtime 1.32.0 CUDA execution
  provider for Windows x64 (MIT), stored with Git LFS. Required for `--cuda`.
- `licenses/` — third-party license texts and notices for the software bundled
  in the released `piper.exe` and `onnxruntime_providers_cuda.dll`.
- `THIRD_PARTY_NOTICES.txt` — component overview for the release binaries.
- `LICENSE` — GNU GPL v3.0 text.

Local-only (ignored by Git): `venv/`, `_test_wavs/`, `*.exe`, all `*.dll`
except `onnxruntime_providers_cuda.dll`, build artifacts and the private push
script `.___PUSH___.cmd`.

## CUDA runtime

`piper.exe` works standalone for CPU synthesis. For `--cuda`, the following
DLLs must be next to it:

- `onnxruntime_providers_cuda.dll` (in this repository and in the release zip;
  from `onnxruntime-gpu==1.32.0`)
- CUDA 13 runtime: `cublas64_13.dll`, `cublasLt64_13.dll`, `cudart64_13.dll`,
  `nvrtc64_130_0.dll`, `nvrtc-builtins64_135.dll`
- cuDNN 9 for CUDA 13: `cudnn64_9.dll`, `cudnn_adv64_9.dll`,
  `cudnn_cnn64_9.dll`, `cudnn_engines_precompiled64_9.dll`,
  `cudnn_engines_runtime_compiled64_9.dll`, `cudnn_engines_tensor_ir64_9.dll`,
  `cudnn_ext64_9.dll`, `cudnn_graph64_9.dll`, `cudnn_heuristic64_9.dll`,
  `cudnn_ops64_9.dll`

Installing the two official NVIDIA SDKs provides these runtime DLLs:
- [NVIDIA CUDA Toolkit 13.x](https://developer.nvidia.com/cuda-toolkit-archive) — CUDA Runtime, cuBLAS/cuBLASLt and NVRTC
- [NVIDIA cuDNN 9.x](https://developer.nvidia.com/cudnn-downloads) — cuDNN 9 runtime, CUDA 13 build

Place the runtime DLLs next to `piper.exe` or make them available on `PATH`.
CUDA 12 libraries alone are not sufficient for this build.

## Build outline

The release executable was built on Windows x64 with Python 3.12,
`piper-tts==1.9.2`, `pyinstaller==6.22.3` and `onnxruntime-gpu==1.32.0`:

1. Install `piper-tts==1.9.2`, `pyinstaller==6.22.3` and `piper-cli-src/` into
   a fresh Python 3.12 environment; replace `onnxruntime` with
   `onnxruntime-gpu==1.32.0`.
2. Remove `onnxruntime_providers_cuda.dll` and `onnxruntime_providers_tensorrt.dll`
   from the build environment's `onnxruntime/capi` so only the ONNX Runtime core
   is embedded.
3. Build with PyInstaller:
   `python -m PyInstaller --onefile --console --name piper --icon NONE --collect-all piper_tts --collect-all piper --collect-all onnxruntime --copy-metadata piper-tts --hidden-import piper_tts.__main__ piper-cli-src\piper_entry.py`
4. Put the unmodified `onnxruntime_providers_cuda.dll` from `onnxruntime-gpu==1.32.0`
   next to the built `piper.exe`.

## Licenses

The wrapper source and helper scripts are licensed under GPL-3.0-or-later (see
`LICENSE`). Piper is GPL-3.0-or-later; see `licenses/piper1-gpl/`. The license
texts and notices of all third-party components included in the released
binaries are collected under `licenses/`; the overview is in
`THIRD_PARTY_NOTICES.txt`. NVIDIA CUDA and cuDNN are subject to NVIDIA's own
license terms.

Voice models are not covered by the GPL. Each voice has its own license, stated
in its `.MODEL_CARD` file and summarized in `voices/README.md`. Check those
terms before commercial use or redistribution.
