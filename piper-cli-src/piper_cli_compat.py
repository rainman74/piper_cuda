"""piper-cli.exe - Piper 1.9.x with the CLI of Piper 1.2.x.

The original piper.exe (1.2.x) took its text from stdin and offered options such
as -q, --output_raw, --output_file, --length_scale, --json-input and
--espeak_data.  Piper 1.9.x (piper-tts) renamed a few options, dropped -q and
--json-input and uses a different default output.  This wrapper accepts the old
options and runs the new "python -m piper_tts" with translated arguments.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
import wave
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
CHILD_ENV = "PIPER_CLI_CHILD"

HELP = """usage: piper-cli.exe [options]

Piper 1.9.x text-to-speech with the command line options of Piper 1.2.x.
Text is read from standard input (one utterance per line).

options:
   -h        --help              show this message and exit
   -m  FILE  --model       FILE  path to onnx model file
   -c  FILE  --config      FILE  path to model config file (default: model path + .json)
   -f  FILE  --output_file FILE  path to output WAV file ('-' for stdout)
   -d  DIR   --output_dir  DIR   path to output directory
   --output_raw                  output raw audio to stdout as it becomes available
   -s  NUM   --speaker     NUM   id of speaker (default: 0)
   --noise_scale           NUM   generator noise (default: 0.667)
   --length_scale          NUM   phoneme length (default: 1.0)
   --noise_w               NUM   phoneme width noise (default: 0.8)
   --sentence_silence      NUM   seconds of silence after each sentence (default: 0.2)
   --espeak_data           DIR   accepted for compatibility (Piper 1.9 bundles espeak-ng)
   --tashkeel_model        FILE  accepted for compatibility (Arabic handled internally)
   --json-input                  stdin input is lines of JSON instead of plain text
   --debug                       print DEBUG messages to the console
   -q       --quiet              disable logging

Additional Piper 1.9.x options:
   -i  FILE  --input-file FILE   read input text from files
   --cuda                        use CUDA (onnxruntime-gpu)
   --volume NUM                  volume multiplier (default: 1.0)
   --no-normalize                disable volume normalization
   --data-dir DIR                voice directory
   --extra-models-dir DIR        directory for extra models
   --output-dir-naming NAME      timestamp|text (for --output_dir)
   -v        --version           show version

JSON input: each input line is an object with "text"; optional "speaker" (name),
"speaker_id" (number) and "output_file" (path).
"""

# Old name -> canonical new option.
VALUE_OPTIONS = [
    ("config", "-c", "--config"),
    ("speaker", "-s", "--speaker"),
    ("noise_scale", "--noise-scale", "--noise-scale"),
    ("length_scale", "--length-scale", "--length-scale"),
    ("noise_w", "--noise-w-scale", "--noise-w-scale"),
    ("sentence_silence", "--sentence-silence", "--sentence-silence"),
    ("volume", "--volume", "--volume"),
    ("data_dir", "--data-dir", "--data-dir"),
    ("extra_models_dir", "--extra-models-dir", "--extra-models-dir"),
    ("output_dir_naming", "--output-dir-naming", "--output-dir-naming"),
]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    p.add_argument("-h", "--help", action="store_true")
    p.add_argument("-v", "--version", action="store_true")
    p.add_argument("-m", "--model")
    p.add_argument("-c", "--config")
    p.add_argument("-f", "--output_file", "--output-file", dest="output_file")
    p.add_argument("-d", "--output_dir", "--output-dir", dest="output_dir")
    p.add_argument("--output_raw", "--output-raw", dest="output_raw", action="store_true")
    p.add_argument("-s", "--speaker", type=int)
    p.add_argument("--noise_scale", "--noise-scale", dest="noise_scale", type=float)
    p.add_argument("--length_scale", "--length-scale", dest="length_scale", type=float)
    p.add_argument("--noise_w", "--noise-w", "--noise-w-scale", "--noise_w_scale", dest="noise_w", type=float)
    p.add_argument("--sentence_silence", "--sentence-silence", dest="sentence_silence", type=float)
    p.add_argument("--espeak_data", "--espeak-data", dest="espeak_data")
    p.add_argument("--tashkeel_model", "--tashkeel-model", dest="tashkeel_model")
    p.add_argument("--json-input", "--json_input", dest="json_input", action="store_true")
    p.add_argument("--debug", action="store_true")
    p.add_argument("-q", "--quiet", action="store_true")
    # Piper 1.9.x additions.
    p.add_argument("-i", "--input_file", "--input-file", dest="input_file", nargs="+")
    p.add_argument("--cuda", action="store_true")
    p.add_argument("--volume", type=float)
    p.add_argument("--no-normalize", dest="no_normalize", action="store_true")
    p.add_argument("--data-dir", dest="data_dir")
    p.add_argument("--extra-models-dir", dest="extra_models_dir")
    p.add_argument("--output-dir-naming", dest="output_dir_naming")
    return p


def _app_dirs() -> list[str]:
    """Directories that contain the app's DLLs (CUDA/cuDNN, external CUDA
    execution provider).  For the venv launcher this is the parent of venv/,
    for the frozen piper.exe it is the exe's directory."""
    dirs: list[str] = []

    def add(path: Path) -> None:
        try:
            p = str(path.resolve())
        except Exception:
            return
        if Path(p).is_dir() and p not in dirs:
            dirs.append(p)

    add(Path(sys.argv[0]).parent)
    exe = Path(sys.executable)
    add(exe.parent)
    if not FROZEN:
        add(exe.parent.parent)
    return dirs


_DLL_DIR_HANDLES: list = []


def _add_dll_dirs(dirs: list[str]) -> None:
    if os.name != "nt" or not hasattr(os, "add_dll_directory"):
        return
    for d in dirs:
        try:
            _DLL_DIR_HANDLES.append(os.add_dll_directory(d))
        except Exception:
            pass


def piper_argv(*args: str) -> list[str]:
    """Command that starts Piper 1.9.x.  In a frozen piper.exe this is the exe
    itself (it switches to the Piper CLI when PIPER_CLI_CHILD=1); in the venv
    launcher it is this module, which then runs Piper in-process."""
    if FROZEN:
        return [sys.executable, *args]
    return [sys.executable, "-m", "piper_cli_compat", *args]


def _ensure_cuda_provider_registered() -> None:
    """The standalone piper.exe ships the onnxruntime core but deliberately does
    not embed the ~180 MB CUDA provider.  Load onnxruntime_providers_cuda.dll
    from the app folder (next to piper.exe) instead."""
    try:
        import onnxruntime as ort
    except Exception:
        return
    try:
        bundled = Path(ort.__file__).resolve().parent / "capi" / "onnxruntime_providers_cuda.dll"
        if bundled.is_file():
            return  # onnxruntime registers its bundled provider on import
        for d in _app_dirs():
            lib = Path(d) / "onnxruntime_providers_cuda.dll"
            if lib.is_file():
                try:
                    ort.register_execution_provider_library("CUDAExecutionProvider", str(lib))
                except Exception:
                    pass
                return
    except Exception:
        pass


def run_piper_tts(args: list[str]) -> int:
    """Run the Piper 1.9.x CLI in this process (used by the frozen piper.exe)."""
    _add_dll_dirs(_app_dirs())
    _ensure_cuda_provider_registered()
    try:
        sys.stdin.reconfigure(encoding="utf-8")
    except Exception:
        pass
    import piper_tts.__main__ as piper_main_module

    old_argv = sys.argv
    sys.argv = [old_argv[0], *args]
    try:
        piper_main_module.main()
    except SystemExit as exc:
        code = exc.code
        return code if isinstance(code, int) else (0 if code is None else 1)
    finally:
        sys.argv = old_argv
    return 0


def base_command(a: argparse.Namespace, unknown: list[str]) -> list[str]:
    cmd = piper_argv("-m", a.model)
    if a.config:
        cmd += ["-c", a.config]
    if a.speaker is not None:
        cmd += ["-s", str(a.speaker)]
    if a.noise_scale is not None:
        cmd += ["--noise-scale", str(a.noise_scale)]
    if a.length_scale is not None:
        cmd += ["--length-scale", str(a.length_scale)]
    if a.noise_w is not None:
        cmd += ["--noise-w-scale", str(a.noise_w)]
    if a.sentence_silence is not None:
        cmd += ["--sentence-silence", str(a.sentence_silence)]
    if a.volume is not None:
        cmd += ["--volume", str(a.volume)]
    if a.no_normalize:
        cmd += ["--no-normalize"]
    if a.cuda:
        cmd += ["--cuda"]
    if a.data_dir:
        cmd += ["--data-dir", a.data_dir]
    if a.extra_models_dir:
        cmd += ["--extra-models-dir", a.extra_models_dir]
    if a.output_dir_naming:
        cmd += ["--output-dir-naming", a.output_dir_naming]
    if a.input_file:
        cmd += ["-i", *a.input_file]
    if a.debug:
        cmd += ["--debug"]
    cmd += unknown
    return cmd


def child_env() -> dict:
    """Piper 1.9.x decodes piped stdin with the Windows ANSI codepage (cp1252),
    which turns UTF-8 umlauts into mojibake and makes them sound wrong.  Enable
    Python's UTF-8 mode for the child so stdin is decoded as UTF-8."""
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env[CHILD_ENV] = "1"
    dirs = _app_dirs()
    if dirs:
        env["PATH"] = os.pathsep.join(dirs + ([env["PATH"]] if env.get("PATH") else []))
    return env


def run(cmd: list[str], text: str | None, quiet: bool) -> int:
    """Run the new Piper; text=None inherits stdin."""
    stderr = subprocess.DEVNULL if quiet else None
    if text is None:
        return subprocess.run(cmd, stdin=None, stderr=stderr, env=child_env()).returncode
    return subprocess.run(cmd, input=text.encode("utf-8"), stderr=stderr,
                          env=child_env()).returncode


def run_raw(cmd: list[str], text: str, quiet: bool) -> bytes:
    p = subprocess.run(cmd, input=text.encode("utf-8"), stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, env=child_env())
    if p.returncode != 0:
        if p.stderr:
            sys.stderr.buffer.write(p.stderr)
        raise SystemExit(p.returncode)
    if not quiet:
        # Piper logs to stderr; suppress it only when -q was given.
        sys.stderr.buffer.write(p.stderr)
    return p.stdout


def voice_config(a: argparse.Namespace) -> dict:
    path = Path(a.config if a.config else a.model + ".json")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def wav_rate(cfg: dict) -> int:
    return int((cfg.get("audio") or {}).get("sample_rate", 22050))


def write_wav(path: str, pcm: bytes, rate: int) -> None:
    if path == "-":
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(pcm)
        sys.stdout.buffer.write(buf.getvalue())
        sys.stdout.buffer.flush()
    else:
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(pcm)


def run_json(a: argparse.Namespace, unknown: list[str], base: list[str]) -> int:
    cfg = voice_config(a)
    speakers = cfg.get("speaker_id_map") or {}
    try:
        # JSON may contain raw UTF-8 umlauts; cmd redirects are bytes, not text.
        sys.stdin.reconfigure(encoding="utf-8")
    except Exception:
        pass
    objects = []
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        objects.append(json.loads(line))

    # Commands shared by all JSON items, without output options.
    no_output = []
    for tok in base:
        no_output.append(tok)
    # base has no output options anyway (base_command never adds -f/-d/--output-raw)

    accumulated: list[bytes] = []
    last_rc = 0
    for obj in objects:
        text = obj.get("text")
        if not isinstance(text, str):
            continue
        cmd = list(no_output)
        # Per-line overrides (old JSON modes).
        speaker_id = obj.get("speaker_id")
        if speaker_id is None and "speaker" in obj:
            speaker_id = speakers.get(str(obj["speaker"]))
        if speaker_id is not None:
            cmd = [t for i, t in enumerate(cmd)
                   if t != "-s" and (i == 0 or cmd[i - 1] != "-s")]
            # The filter above is awkward; rebuild instead:
            cmd = list(no_output)
            # remove any -s pair
            cleaned = []
            skip = False
            for i, t in enumerate(cmd):
                if skip:
                    skip = False
                    continue
                if t == "-s":
                    skip = True
                    continue
                cleaned.append(t)
            cmd = cleaned + ["-s", str(int(speaker_id))]
        for key, flag in (("noise_scale", "--noise-scale"), ("length_scale", "--length-scale"),
                          ("noise_w", "--noise-w-scale"), ("sentence_silence", "--sentence-silence")):
            if key in obj:
                cmd += [flag, str(obj[key])]

        out_file = obj.get("output_file")
        if out_file:
            rc = run(cmd + ["-f", str(out_file)], text, a.quiet)
            if rc:
                last_rc = rc
            continue
        if a.output_dir:
            rc = run(cmd + ["-d", a.output_dir], text, a.quiet)
            if rc:
                last_rc = rc
            continue
        if a.output_raw:
            rc = run(cmd + ["--output-raw"], text, a.quiet)
            if rc:
                last_rc = rc
            continue
        if a.output_file:
            accumulated.append(run_raw(cmd + ["--output-raw"], text, a.quiet))
            continue
        rc = run(cmd, text, a.quiet)
        if rc:
            last_rc = rc

    if accumulated:
        write_wav(a.output_file, b"".join(accumulated), wav_rate(cfg))
    return last_rc


def main() -> int:
    if os.environ.get(CHILD_ENV) == "1":
        # Frozen piper.exe child: the arguments are already the new Piper CLI.
        return run_piper_tts(sys.argv[1:])
    parser = build_parser()
    a, unknown = parser.parse_known_args()
    if a.help:
        sys.stdout.write(HELP.replace("piper-cli.exe", Path(sys.argv[0]).name, 1))
        return 0
    if a.version:
        subprocess.run(piper_argv("--version"), check=False, env=child_env())
        return 0
    if not a.model:
        parser.print_usage(sys.stderr)
        sys.stderr.write(f"{Path(sys.argv[0]).name}: error: the following arguments are required: -m/--model\n")
        return 2
    if a.espeak_data and not a.quiet:
        sys.stderr.write("piper-cli: --espeak_data is ignored (Piper 1.9 bundles espeak-ng data)\n")
    if a.tashkeel_model and not a.quiet:
        sys.stderr.write("piper-cli: --tashkeel_model is ignored (Arabic is handled internally)\n")

    if a.json_input:
        base = base_command(a, unknown)
        return run_json(a, unknown, base)

    cmd = base_command(a, unknown)
    # Output options are added here so base_command stays usable for JSON.
    if a.output_file:
        cmd += ["-f", a.output_file]
    elif a.output_dir:
        cmd += ["-d", a.output_dir]
    if a.output_raw:
        cmd += ["--output-raw"]
    if FROZEN:
        # Run in-process to avoid starting the onefile exe a second time.
        old_stderr = sys.stderr
        devnull = None
        try:
            if a.quiet:
                devnull = open(os.devnull, "w", encoding="utf-8")
                sys.stderr = devnull
            return run_piper_tts(cmd[1:])
        finally:
            sys.stderr = old_stderr
            if devnull is not None:
                devnull.close()
    return run(cmd, None, a.quiet)


if __name__ == "__main__":
    raise SystemExit(main())
