"""Render the Bezos narration book with Kokoro (open-source, local).

Usage:
    python generate.py --voice af_heart --speed 0.92

Produces audio/scene{ss}_{nn}.mp3 (one clip per sentence) and audio/manifest.json.
The player consumes the manifest to play clips in order with synced highlighting.
"""
import argparse, json, re, subprocess, sys, wave
from pathlib import Path

import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path(__file__).parent
AUDIO = ROOT / "audio"


def split_sentences(text: str):
    parts = re.findall(r"[^.!?]+[.!?]+(?=\s|$)|[^.!?]+$", text)
    return [p.strip() for p in parts if p.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default="af_heart")
    ap.add_argument("--speed", type=float, default=0.92)
    ap.add_argument("--lang", default="en-us")
    args = ap.parse_args()

    AUDIO.mkdir(exist_ok=True)
    scenes = json.loads((ROOT / "scenes.json").read_text(encoding="utf-8"))
    k = Kokoro(str(ROOT / "kokoro-v1.0.onnx"), str(ROOT / "voices-v1.0.bin"))

    manifest = {"voice": args.voice, "speed": args.speed, "scenes": []}
    total = 0.0
    for scene in scenes:
        clips = []
        s_idx = 0
        for para_i, para in enumerate(scene["text"]):
            for sent in split_sentences(para):
                name = f"scene{scene['id']}_{s_idx:02d}"
                wav = AUDIO / f"{name}.wav"
                mp3 = AUDIO / f"{name}.mp3"
                samples, sr = k.create(sent, voice=args.voice, speed=args.speed, lang=args.lang)
                sf.write(str(wav), samples, sr)
                subprocess.run(
                    ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "128k", str(mp3)],
                    check=True,
                )
                dur = len(samples) / sr
                wav.unlink(missing_ok=True)
                clips.append({"file": f"audio/{name}.mp3", "text": sent,
                              "para": para_i, "dur": round(dur, 2)})
                total += dur
                s_idx += 1
                print(f"  {name}  {dur:4.1f}s  {sent[:56]}...")
        manifest["scenes"].append({"id": scene["id"], "year": scene["year"],
                                    "title": scene["title"], "act": scene["act"],
                                    "clips": clips})
        print(f"scene {scene['id']} done ({len(clips)} clips)")

    manifest["total_sec"] = round(total, 1)
    (AUDIO / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nDONE — {len(scenes)} scenes, {total/60:.1f} min total, voice={args.voice}")


if __name__ == "__main__":
    sys.exit(main())
