# Why Bread Rises · Paper Desk

**[Watch the final reel](Why-Bread-Rises-Paper-Desk.mp4)** · [Watch the 53-second visual preview](Why-Bread-Rises-Paper-Desk-Preview.mp4) · [Read the exact approved voiceover](approved.txt)

![Opening, gas release, rise and final butter gesture](export-check.jpg)

## From the brief to the finished reel

1. **Brief and research.** The request was “Make a reel about why bread rises. Paper Desk style.” We followed one visible hole from toast back to dough. Mixing introduces small air pockets, carbon dioxide produced by yeast expands them, and baking sets the structure. This determined both the explanation and the paper mechanism. [Bread aeration and dough rheology](https://research.manchester.ac.uk/en/publications/bread-aeration-and-dough-rheology-an-introduction/)
2. **Writing and approval.** We revised the voiceover with the shared writing guide. It opens with “Pick a hole in this slice of toast. How did it get there?” and closes with butter melting where a bubble used to be. The user approved the exact 130 words in [approved.txt](approved.txt) before production.
3. **Art and visual cut.** We used the blue desk and photographed-style pinch cutout from the memory example. We generated a matching pointing pose, a lino-print toast slice and six separate printed props. The renderer cuts a hole through the toast and constructs the dough, bowl, labels and accordion-like gluten web as paper layers. We built the [visual preview](Why-Bread-Rises-Paper-Desk-Preview.mp4) with estimated caption timing and paper sounds while voice export was pending.
4. **ElevenLabs.** The public demo let us audition the words. In the signed-in studio, we generated and downloaded a [Roger take](elevenlabs-roger.mp3) with Eleven Multilingual v2 at about 0.94 speed. The take runs 41.69 seconds. We stretched it at 0.88× tempo with pitch preserved to leave room for the physical actions. The [paced narration](narration.wav) runs 47.36 seconds.
5. **Timing and animation.** We checked the transcript against the approved words. An isolated check of the opening question resolved a recognition error around “did it.” We aligned each sentence to the recording, attached each word to a timestamp and drove the hand, prop and caption cues from those words. The 130 ordered pairs in [aligned.json](aligned.json) are start and end times in seconds, matched one-to-one to the whitespace-delimited words in the approved script. The optional [alignment script](align_take.py) records how the timings were obtained for this take.
6. **Sound and export.** We placed quiet, close slides and taps at contact and release, mixed them beneath the voice, then encoded H.264 video and AAC audio. Both streams run **48.375 seconds** at **1080 × 1920**, **24 fps**, with **48 kHz** audio. The final measured about **−16.2 LUFS** integrated and **−1.4 dBTP**. We checked the final frames, caption timing, opening question and the last reading hold. The final sleeve-continuity pass checked the full reach on both sides.

## Shot cues

| Time in final | Spoken cue | Physical action |
| --- | --- | --- |
| 0.00–5.41 s | “Pick a hole … How did it get there?” | An index finger selects one opening in the toast. The hold gives the viewer time to find it. |
| 5.41–9.92 s | “When you mix bread dough …” | Fingers catch the toast’s edge and fold it back. The bowl and a slip marking the tiny air pockets appear. |
| 9.92–20.59 s | “Yeast feeds on sugars … carbon dioxide” | The yeast packet and sugar arrive above an enlarged pocket. Blue gas counters slide into the pocket as it grows. |
| 20.59–27.70 s | “Gluten forms a stretchy web …” | Paper folds open around the pocket. A fingertip traces the expanding edge. |
| 27.70–37.28 s | “Mark the height … risen past the mark” | A red stroke marks the starting height. The fingers pinch a tab to raise the dough while the mark stays in place. |
| 37.28–40.97 s | “In the oven …” | A paper oven and a small toast cutout connect the bubbles to the baked crumb. |
| 40.97–48.38 s | “The next morning …” | The opening toast returns in register. A paper knife leaves a butter curl on the original hole. The final note holds after the voice ends. |

## Direct the visual assets

The following production briefs describe the source art for another model or a human collaborator.

- **Desk and hands.** Keep the overhead camera registered to the same blue cutting grid. Leave the strip of stationery along the top. Run the matching sleeve continuously off the entry edge at maximum reach. The [sleeve extension](sleeve.py) samples navy fabric from the same cutout and carries its texture and shadow into both left- and right-hand reaches. Match the pointing pose to the existing medium-brown pinch hand, navy cuff and upper-left light. A point selects the toast hole, while a pinch grips the paper edge or lift tab.
- **Toast.** Make one warm, lino-printed sourdough cross-section with a cream cut-paper edge, amber crumb and darker crust. Keep it on transparency. Cut the hero hole through the print so the actual blue grid shows through. Preserve its position for the butter payoff.
- **Props.** Produce six isolated cream-edged cutouts on a two-row, three-column transparent sheet. Put yeast, sugar and a rounded butter knife across the top, with the butter curl, oven and wheat below. Give each cell room for a clean crop.
- **Diagram.** Draw the bowl, dough and gluten web in the renderer. Pin the original height marker to the desk. Make the dough grow upward as the hand lifts the tab. Keep the lower caption lane clear.

## Open the editable parts

| Files | Use |
| --- | --- |
| [Mat](desk.png), [pinch](hand.png), [point](pointing.png), [toast](toast.png), [printed props](pieces.png) | Original production artwork. The prop sheet contains yeast, sugars, a butter knife, a butter curl, an oven and wheat. |
| [craft.py](craft.py), [film.py](film.py) | Paper grain, lettering, shadows, crops, hand positions, cue-driven animation and word captions. |
| [sound.py](sound.py), [paper sounds](foley.wav), [mixed sound](mix.wav) | Foley generator, 48 kHz effects stem and voice-plus-foley mix before final loudness processing. |
| [Rendered picture](picture.mp4), [12-frame review sheet](review.jpg), [final export samples](export-check.jpg) | Silent picture and visual checks at different points in the edit. |

## Rebuild the reel

Install FFmpeg with `ffmpeg` and `ffprobe` on your PATH, and use Python 3.10 or newer. The original macOS render uses Bradley Hand, Marker Felt and Avenir Next. Where those fonts are unavailable, install DejaVu Sans and DejaVu Serif for the fallback lettering. The checked-in MP4 preserves the original typography.

From this directory:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python rebuild.py
python rebuild.py --preview
```

The outputs are `build/bread-final.mp4` and `build/bread-preview.mp4`. The first rebuild uses the retained MP3 and alignment. The preview uses the initial estimated word timings. Both render from the source images and generate the paper sounds locally. You can pass `--output /path/to/new.mp4` to either command. The checked-in exports are preserved.

To inspect or rerun the optional alignment stage, use an environment with OpenAI Whisper and PyTorch, then run `python align_take.py`. Its default output is `build/aligned.json`. The sentence boundaries and final speech end are specific to Roger’s recorded take. Align a new recording against its own pauses before syncing a new edit.
