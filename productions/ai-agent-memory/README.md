# How AI Agents Use Memory · Paper Desk

[Watch the reel](How-AI-Agents-Use-Memory.mp4) · [Read the timed script](segments.json) · [View the shot sheet](sheet.jpg)

The desk is split into Monday and Friday. On Monday, someone asks for three bullets with blockers first. A hand files that preference under the user’s profile. On Friday, the hand retrieves it for a fresh chat and the launch update appears in the requested order.

This earlier prototype used Kokoro’s `af_heart` voice. Its original [voice recording](vo.wav), [finished mix](mix.wav), [word timing](words.json), desk, hand, robot and rendering scripts are included. New narrated reels use ElevenLabs. The [bread example](../why-bread-rises/README.md) shows the complete current workflow.

To render the saved prototype on macOS, install the Python dependencies listed for the bread example, make FFmpeg available, and run `python film.py memory-rebuild.mp4` from this directory. This uses the retained recording and mix. The historical `voice.py`, `intro.py`, `align.py` and `foley.py` preserve the original production stages. Regenerating the Kokoro narration separately requires the Kokoro ONNX model and voices used by those scripts.
