# Compare two cuts of one scene

Use Taste Lab when the question is about one editing decision. For example, a pottery student says she is learning to make bowls. Her friend immediately asks if she plans to sell them. How big should the price tag appear before the student replies? A larger tag might make the joke land sooner. A smaller one might leave more room for the viewer to discover it.

## Design the pair

Use two permitted, silent H.264 MP4s with the same constant frame rate, frame count, dimensions and yuv420p format. Start with the same script, characters, timing and footage. Change one variable in the source. For example, change the peak scale of the tag while keeping the position, font, colour and timing fixed. Watch both cuts and remove cues that might give away authorship or ranking.

Choose a zero-based frame interval that includes the edit and excludes the stop frame. Encode the shared lead and tail once and concatenate them with each independently encoded middle section using identical settings. Encoding the entire film twice can change neighbouring frames through compression. Check any unexpected difference before expanding the interval.

## Lock and share

The host runs this privately from the repo root with Python 3.10+, FFmpeg and ffprobe. The file names and pick below are an illustrative example with your own inputs. Pick 1 refers to the first **input** before display order is shuffled. Use a fresh folder for every comparison.

```sh
lab=plugins/reel-studio/skills/make-a-reel/scripts/taste_lab.py
run=.reel-studio/taste-lab/scene-01
python3 "$lab" prepare "$run" left.mp4 right.mp4 --window 96 139 \
  --factor "Size of the bowl" --pick 1 --reason "The rim stays visible as the spoon enters."
```

The helper checks frame timestamps and compares SHA-256 hashes of every decoded frame. It rejects identical cuts and differences outside the window. A human still checks what changed inside it. The helper removes container labels, shuffles the two cuts and commits to the order, movie hashes, rationale and pick with a random secret. Keep the full printed lock as a receipt. It lets you verify the eventual reveal against that commitment.

Share only **Taste-Lab.html** or the two numbered MP4s. The self-contained page embeds both films. Treat it like the source footage. Keep private.json, the command, logs and replies private. The page sends nothing and makes no permanent record. The viewer can answer in chat or save a JSON file. A choice can be 1, 2, both, neither or unsure.

## Record the blind answer before revealing

```sh
python3 "$lab" respond "$run" --file Taste-Lab-answer.json
```

For an explicit chat answer use `respond "$run" --lock "$lock" --choice both --note "…"` with the original full lock. Never supply an answer for the creator. The command checks the lock and films, writes the first answer once and returns the hidden recommendation and reason. Share those in plain language. If the creator volunteers a second reaction, use `followup` with the same lock and a fresh answer. The follow-up stays separate. A saved page can be reopened, so the host record is the authoritative first submission.

Keep responses local to this edit. Do not count them as approval, a standing preference, evidence of causation or an enrolled research participant. For a voluntary group study with consent, withdrawal and a control group, use [the study procedure](study-session.md).
