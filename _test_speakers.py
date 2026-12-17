from __future__ import annotations

import argparse
import json
import os
import sys
import wave
from pathlib import Path

APP = Path(__file__).resolve().parent
VOICES = APP / "voices"
OUT = APP / "_test_wavs"
TEXT_JSON = APP / "_test_text.json"
MULTI_LIST = OUT / "_multispeaker.txt"
SKIP_MODELS = {"de_DE-thorsten_emotional-medium"}


def find_language(name: str, texts: dict) -> str:
    prefix = name.split("-", 1)[0].lower()
    for key in texts:
        if key.lower() == prefix:
            return key
    raise KeyError(f"no text for language: {prefix}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cuda", action="store_true", help="use CUDA (onnxruntime-gpu)")
    parser.add_argument("--limit", type=int, default=0, help="only the first N speakers per voice (debug)")
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    with open(TEXT_JSON, encoding="utf-8") as f:
        texts = json.load(f)
    for lang, entry in texts.items():
        text_value = entry["text"] if isinstance(entry, dict) else str(entry)
        (OUT / f"_text_{lang}.txt").write_text(text_value.strip(), encoding="utf-8")

    if args.cuda:
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(str(APP))
        os.environ["PATH"] = str(APP) + os.pathsep + os.environ.get("PATH", "")

    from piper_tts.voice import PiperVoice, SynthesisConfig

    handled = []
    total_ok = 0
    total_errors = 0
    for model_path in sorted(VOICES.glob("*.onnx")):
        name = model_path.stem
        if name in SKIP_MODELS:
            continue
        config_path = VOICES / (name + ".onnx.json")
        with open(config_path, encoding="utf-8") as f:
            config = json.load(f)
        speaker_ids = sorted({int(v) for v in (config.get("speaker_id_map") or {}).values()})
        if len(speaker_ids) <= 1:
            continue
        handled.append(name)
        if args.limit > 0:
            speaker_ids = speaker_ids[: args.limit]
        try:
            lang = find_language(name, texts)
        except KeyError as exc:
            print(f"ERROR {name}: {exc}", flush=True)
            total_errors += 1
            continue
        entry = texts[lang]
        text = (entry["text"] if isinstance(entry, dict) else str(entry)).strip()
        short_name = name.split("-", 1)[1] if "-" in name else name
        out_dir = OUT / short_name
        out_dir.mkdir(parents=True, exist_ok=True)
        print(f"{name}: {len(speaker_ids)} speakers, model={model_path.name}, cuda={args.cuda}", flush=True)
        voice = PiperVoice.load(str(model_path), use_cuda=args.cuda)
        errors = 0
        for index, speaker_id in enumerate(speaker_ids, 1):
            out_path = out_dir / f"{lang}-{short_name}_{speaker_id:03d}.wav"
            try:
                syn_config = SynthesisConfig(speaker_id=speaker_id, sentence_silence=0.2)
                with wave.open(str(out_path), "wb") as wav_file:
                    voice.synthesize_wav(text, wav_file, syn_config)
                print(f"OK {index}/{len(speaker_ids)}: {out_path.name}", flush=True)
                total_ok += 1
            except Exception as exc:
                errors += 1
                total_errors += 1
                print(f"ERROR {index}/{len(speaker_ids)} speaker {speaker_id}: {exc}", flush=True)
        print(f"Done {name}: {len(speaker_ids) - errors} OK, {errors} errors", flush=True)

    MULTI_LIST.write_text("\n".join(handled) + ("\n" if handled else ""), encoding="utf-8")
    print(f"Done: {total_ok} OK, {total_errors} errors", flush=True)
    return 1 if total_errors else 0


if __name__ == "__main__":
    sys.exit(main())
