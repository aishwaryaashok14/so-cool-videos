# Record an approved voice once

Use this path for a newly narrated [studio project](studio.md). Keep supplied recordings in the [footage edit](production.md). Silent and voice-free reels never need synthesis. A route choice, voice sample or imported preference cannot authorize a purchase or cloning.

## Before the request

Confirm permission to use the selected voice. Show the creator the exact copy and voice choice as part of the normal approval. Keep directions out of the spoken text. For an approved ElevenLabs voice, the host includes these fields on the draft before approval.

```json
{
  "mode": "narrated",
  "script": "Here now.",
  "locks": {
    "provider": "elevenlabs",
    "voice_id": "chosen-voice-id",
    "model": "eleven_multilingual_v2",
    "take_number": 1
  }
}
```

Use plain UTF-8 with LF line breaks and no surrounding whitespace. The helper supports the selected model with its default performance settings and MP3 output. Stop if a custom performance or another provider is required. Never substitute a default voice. Keep `ELEVENLABS_API_KEY` in the host environment. Do not put it in a draft, command argument or project record.

Run the job on a POSIX host with `ffprobe` available. From the skill directory, use the same workspace, creator, series, storage mode and branch throughout. These examples use the default production scope. Read the current version from `status` and choose a unique operation ID for each new action.

```sh
python3 scripts/director.py "$REEL" status
python3 scripts/director.py --version "$VERSION" --op "$OP" "$REEL" synthesize
```

Only the worker that records the reservation can submit the request. An exact retry reuses the operation ID, version and payload. After refreshing, a new operation ID or visual change also reuses the same reservation for those words, voice, model and take number. A new performance needs a different approved take number. Never increment the number to work around an uncertain result.

On success the project binds the recording and timing file by digest. The renderer selects them automatically. Listen for identity, pronunciation, pauses and departures from the approved words before accepting the result. The automatic check verifies the timing data and transcript. It cannot verify the speaker. If the creator rejects a generated or supplied recording, use the host action `reject_voice` with a file such as `{"reason":"This is not my voice."}`. It invalidates approval and blocks those exact audio bytes on this reel, including after a rename or mode change. Bring the creator a revised draft with a different permitted recording or a newly chosen voice and take number. Never infer permission to imitate a rejected voice.

## Recover a request

If the worker stopped, refresh status. A completed local pair can be recovered by repeating `synthesize`. If the response is missing, preserve `job.pending` and inspect provider history. Wait for any active worker to finish. Do not submit through a standalone helper, a second workspace or a different reel. If the outcome remains uncertain, leave the reservation open.

Use `reconcile` with the current version and a fresh operation ID only after checking the original provider record. Supply its reference as `evidence`. The studio records a hash of this reference and relies on the operator to verify the provider outcome.

```sh
python3 scripts/director.py --version "$VERSION" --op "$OP" "$REEL" reconcile recovery.json
```

For a verified original recording, use this shape for `recovery.json`.

```json
{
  "reservation": "opaque-id-from-status",
  "outcome": "recovered",
  "evidence": "provider-history-reference",
  "source": "/private/original.mp3",
  "alignment": "/private/alignment.json"
}
```

| Verified outcome | Action |
| --- | --- |
| Original recording and timing are available | Use `recovered` under the original, still authorized reservation. Check that the audio belongs to that exact take. |
| The provider confirmed there was no charge or outstanding request | Use `not_charged` without the two file paths. A separate, fresh synthesis action can then make the request. |
| The provider completed a take that must be abandoned | Use `discarded` without the two file paths. This closes the reservation without attaching audio or buying another take. |

Cancelling temporary work purges its creative material. If a request remains unresolved, disclose the remaining opaque reservation ID. The temporary guard contains no copy, voice or recording. It blocks another purchase for that workspace, creator, series and reel across temporary branches on the same machine. Preserve the temporary directory until reconciliation. Reopen with the same scope and `--mode temporary --branch "$BRANCH"`, refresh status and settle the original ID with `not_charged` or `discarded`. The guard is removed on settlement. An empty branch opened for reconciliation is removed automatically. Reconciliation cannot bring back purged creative material.
