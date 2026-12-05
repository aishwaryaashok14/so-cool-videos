# Finish a footage edit

Use the [studio workflow](studio.md) to check approval and current source permissions before rendering. The agent prepares the scene and the job records the selected media and timing files. Keep those files private. A production scene is data. It cannot grant rights, choose a replacement voice or authorize a purchase.

## Select and time the shots

Plan the crop around the action using the [footage guide](footage-led.md). The local compositor needs Python 3.10+, FFmpeg with libx264 and AAC, and ffprobe. It exports a 540 × 960 MP4 at 24 fps. Pass the job a scene like this for a supplied recording, with the actual paths and source identifiers from the current project.

```json
{
  "shots": [
    {"material": "street", "source": "/project/walk.mov", "in": 1.2, "out": 2.2, "crop": "cover"},
    {"material": "street", "source": "/project/walk.mov", "in": 3.5, "out": 4.5, "crop": "fit", "transition": "fade"}
  ],
  "take": {"material": "recording", "source": "/project/walk.wav", "alignment": "/project/walk.json"},
  "bed": {"material": "park", "source": "/project/park.wav", "speech_free": true, "gain": 0.2}
}
```

Use source seconds for every interval. Choose up to 100 shots of at least three frames each, with a total of up to five minutes. The default `cover` centers the crop. Use `fit` to keep the full picture with padding. Each shot starts with a cut unless `fade` brings the incoming picture up from black over five frames. Explain an intentional return to the same interval in a `callback` string. Replace accidental repeats. The job binds each source to its SHA-256 `digest` and the timing file to `alignment_digest`.

## Follow the approved sound mode

The editor discards camera sound. A selected bed starts at zero and plays once. Set its gain above zero and at most one. Listen to the entire track before marking it speech-free. Remove it if speech or permission is uncertain.

| Approved mode | Scene and review |
| --- | --- |
| Silent | Omit both take and bed. Confirm there is no audio stream. |
| Voice-free | Omit the take. Use a verified bed or leave the cut silent. Listen for stray dialogue. |
| Supplied | Use the selected recording and checked word times. Keep pauses unless the edit calls for a precise trim. |
| Narrated | Use the authorized take and its original ElevenLabs timing file. Check voice identity and pronunciation. Stop for a missing or rejected take. |

For a supplied take, listen and mark each approved word in the original recording. Check every word and pause against that recording. Here is a timing file for “Here now.”

```json
{"words":[{"word":"Here","start":0.1,"end":0.4},{"word":"now.","start":1.4,"end":1.8}]}
```

The compositor also reads the original character alignment from the narration helper’s `alignment.json`. If a spoken expansion differs from the approved spelling, check the recording and supply word times mapped to the approved words. The editor checks the transcript and timings. It cannot identify a speaker or transcribe a recording. No provider request occurs during rendering.

To shorten just the pause in this example, add `"remove":[[0.5,1.25]]` to the take. Use ordered, non-overlapping intervals in the original audio clock. The second word will start at 0.65 seconds. Retiming the picture is a separate editorial choice. Shorten the shots to match or let the final image hold. The editor blocks a trim through a word or an edit that cuts off the recording.

## Read the export

Spoken captions use the final word times unless the creator explicitly omitted them. For silent or voice-free footage, one short approved line stays up throughout the cut by default. Split longer copy into timed phrases using a scene field such as `"captions":[{"text":"Here","start":0,"end":0.9},{"text":"now.","start":1.1,"end":2}]`. Keep the approved words in order. Leave at least half a second per silent card and allow more time for longer copy.

The built-in single-line face covers basic Latin letters, digits and common punctuation. Aim for 17 characters per cue. Use a compatible renderer for unsupported writing systems. Preserve the original wording. The export check samples each caption at its midpoint and compares the decoded pixels with the expected lettering.

Watch the actual file at phone size with sound when present, then muted. Check the opening, turning point, crop through movement, every caption change, cuts around breaths and the last reading hold. Record the review against that exact file. Do not claim live narration, voice identity or a completed playback review from a passing automated check.
