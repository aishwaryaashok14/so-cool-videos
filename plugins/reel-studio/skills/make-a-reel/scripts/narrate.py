"""Generate one ElevenLabs take from an approved UTF-8 narration script."""
import argparse
import base64
import binascii
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


def narrate(script, voice_id, output, model, api_key):
    text = script.read_text(encoding="utf-8-sig").strip()
    if not text:
        raise ValueError("The approved narration file is empty.")
    if output.exists():
        raise ValueError("Choose a new take directory or reuse the existing recording.")
    output.parent.mkdir(parents=True, exist_ok=True)
    url = "https://api.elevenlabs.io/v1/text-to-speech/" + quote(voice_id, safe="")
    request = Request(
        url + "/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": model}).encode(),
        headers={"xi-api-key": api_key, "Content-Type": "application/json"},
        method="POST",
    )
    # Reserve the destination before synthesis so concurrent runs cannot purchase two takes.
    output.mkdir()
    try:
        with TemporaryDirectory(dir=output) as stage:
            folder = Path(stage)
            with urlopen(request, timeout=180) as response:
                result = json.load(response)
            audio = base64.b64decode(result["audio_base64"], validate=True)
            if not audio:
                raise ValueError("ElevenLabs returned an empty recording.")
            (folder / "voiceover.mp3").write_bytes(audio)
            alignment = {k: result.get(k) for k in ("alignment", "normalized_alignment")}
            (folder / "alignment.json").write_text(json.dumps(alignment, ensure_ascii=False), encoding="utf-8")
            (folder / "approved.txt").write_text(text, encoding="utf-8")
            for name in ("approved.txt", "alignment.json", "voiceover.mp3"):
                (folder / name).replace(output / name)
    except Exception:
        if not any(output.iterdir()):
            output.rmdir()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", type=Path, required=True, help="approved spoken words only")
    parser.add_argument("--voice-id", default=os.getenv("ELEVENLABS_VOICE_ID"))
    parser.add_argument("--model", default="eleven_multilingual_v2")
    parser.add_argument("--out", type=Path, required=True, help="new directory for a single take")
    args = parser.parse_args()
    key = os.getenv("ELEVENLABS_API_KEY")
    if not key or not args.voice_id:
        parser.exit(2, "Configure ELEVENLABS_API_KEY and choose an available voice with --voice-id.\n")
    try:
        narrate(args.script, args.voice_id, args.out, args.model, key)
    except HTTPError as error:
        parser.exit(1, f"ElevenLabs returned HTTP {error.code}. Check access, voice, model or quota.\n")
    except (OSError, URLError, ValueError, KeyError, binascii.Error) as error:
        parser.exit(1, f"Take could not be completed: {error}\n")
    print(args.out / "voiceover.mp3")


if __name__ == "__main__":
    main()
