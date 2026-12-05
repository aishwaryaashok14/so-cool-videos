# Use the private studio

Start new work with [the shared director](reel-loop.md). The commands below document the underlying tools and older histories. On a new brief, freeze the initial interpretation before using context. Keep director projects on the same versioned path through approval, production and review. Standalone cut, copy and finish helpers do not provide managed job recovery.

## Start and recall

Run the packaged helper from the user's project working directory. Set S to the absolute path to scripts/studio.py in this skill. Use the same project root throughout. Use Python 3.10 or newer. FFmpeg and ffprobe are needed for frame previews, media inspection, selects and export checks. Plain boards and history use only the standard library. Without execution, follow the editorial workflow in chat and say which records or checks could not be saved.

Choose a stable creator, series and reel slug from the brief and project context. Reuse them across revisions. Never mix accounts. Keep local state out of shared deliverables. Default to the project's .reel-studio directory, or pass an explicit private --root. Do not commit private history or publish boards containing media. Respect requests to skip memory.

```sh
studio() { python3 "$S" --creator studio-owner --series field-notes "$@"; }
studio context closing-time street observation
studio inspect footage/door.mov footage/shop.mp4 --samples 7 --out .reel-studio/closing/selects
```

Read the returned preferences, prior cases, evidence and current decisions. Check research_queue for unresolved techniques, old sources and repeated revision patterns. Investigate the ones that affect this brief. Search by a few relevant tags. With no tags, list the latest entries. Use history REEL for a prior case's complete route, draft, decisions, feedback, timeline and review. Only transfer a lesson when the underlying problem is comparable. A proposal alone is weak evidence. Keep analytics separate from taste.

Open selects.html and media.json, inspect frames and listen where needed. Use only relevant permitted paths. An unreadable file is reported separately. An earlier export may be used as a labeled reference. Never treat it as raw material without checking.

For portable taste rules, separate drafting inputs and the optional blind benchmark, follow [creative exploration](exploration.md). A study export stays separate from this production history.

## Record the decision

Use the existing conversation, footage and brief. Keep the creator's workflow unchanged. Capture only relevant details. If memory is off, work in a temporary root and discard the temporary records after delivering the requested output.

**Before proposing options.** Run context with known dimensions, for example `studio context closing-time street --intent anticipation --audience neighbours --mode silent`. Include `--override pace` for a current exception and carry the same key into the plan's `overrides`. Inspect three results.

- `preferences` contains active rules with source event, reel, series and reason. Read `exceptions` for rules displaced by current instructions, missing conditions, more specific instructions or unresolved conflicts.
- `observations` recalls up to eight same-series decisions and local edits, prioritising shared intent, tags and other context. Look at the order and label the creator encountered. Old feedback with no recorded board has unknown context and can supply a question for the edit. Never let an example become a standing rule on its own.
- `cases` includes the alternatives and any recorded omissions. The top direction is the agent's proposal unless the creator explicitly chose it. Keep approval, preference, audience performance and technical checks separate.

**While building.** Add these optional fields to the plan. Keep the agent's guesses out of the creator's words. Omit unknown fields. Use a short repeatable intent and mark its source as `creator` or `inferred`. Only record an `instinct` the creator supplied before seeing suggestions. Include a discarded idea only if it was actually considered and left off the board.

```json
{
  "runtime": {
    "intent": "anticipation",
    "intent_source": "inferred",
    "situation": "A neighbourhood shop is closing for the night.",
    "materials": "A half-lowered shutter and an exchange at the counter.",
    "constraints": "Keep the customer's face out of frame.",
    "hypothesis": "Waiting for the parcel may make the final gesture clearer.",
    "explore": "Try staying outside the shop."
  },
  "discarded": [
    {"title": "The view from the till", "reason": "That angle exposes the customer's face."}
  ]
}
```

The private board event stores the context, candidate scores, alternatives, omissions and evidence IDs. Its `trace` compares the same candidates with and without the preference adjustment, before any explicit selection. When the order differs, check what a prior rule would displace and whether the current purpose justifies that. The comparison cannot detect bias in the original generation of ideas. Keep private notes out of the visible story text.

**When presenting.** Use the integer `board` returned by the final board command. Record the actual offered titles in order, including options accessible in a delivered comparison board. Put the title explicitly recommended in `label`, or use JSON null when no recommendation was shown. Rendering alone provides no evidence of exposure. If delivery ends the turn, log it from the delivered message at the next turn before recording the response or revising. An offer never proves the creator inspected every option.

```sh
studio observe closing-time .reel-studio/closing/offer.json
studio observe closing-time .reel-studio/closing/response.json
```

For example, the first file might contain `{"board":12,"offered":["Under the shutter","At the counter"],"label":"Under the shutter"}`. Use the returned presentation event ID in the second file, for example `{"board":12,"presentation":13,"action":"picked","title":"At the counter","words":"I like seeing the parcel first."}`. Use the real IDs and exact titles.

**When the creator responds.** Record `picked`, `retained`, `rejected` or `reworked` with the offered title, `own` for an independent alternative, or `none` for explicit rejection of all options. Include the actual words for a rework or independent alternative. Preserve other volunteered reasons when available. Silence, a revision request without a clear choice and permission to render are insufficient to infer a pick. Use ordinary feedback for individual changes. A decision never grants script approval or changes scoring by itself.

**Review the pilot.** Run `studio pilot --out .reel-studio/pilot.html` for a private offline snapshot across this creator’s series. Regenerate it after a session. Omit `--out` for JSON only. It tracks the first ten new reels with instrumented boards. Counts cover distinct reels with presentations, responses, completed exports and any change in ranking. Revisions stay on the same reel. Use `history` on a reel to inspect its evidence. These are coverage and ranking checks. Testing influence or long-term changes in creative range requires independent, controlled comparisons.

## Build the board

Write the plan JSON yourself in the private project directory. The creator only supplies their story. This one-route example shows the schema. For open briefs include distinct alternatives in directions. Use a registered "material" ID and "at" (seconds) for director previews. The standalone board helper also accepts a permitted local "clip" path and "at". Add "label" for context and "references" with label/url pairs to a route. Use real references. Set "missing" to a plain-language asset gap when appropriate.

```json
{
  "brief":"The last customer before closing", "audience":"Neighbours",
  "takeaway":"The shopkeeper still knows the order.", "tags":["street","observation"],
  "mode":"silent", "directions":[{
    "title":"Under the shutter", "arc":"One observed gesture",
    "opening":"A shutter stops halfway.", "treatment":"Footage-led documentary",
    "emotion":"Familiarity", "edit":"Stay on the exchange in real time.",
    "ending":"The shutter finally touches the ground.",
    "why":"The gap gives us a reason to wait for the last order.",
    "traits":{"pace":"natural","primary":"footage"},
    "scores":{"story":4,"visual":4,"feasibility":3,"emotion":4,"freshness":3},
    "beats":[{"action":"Hold the half-open gap."},{"action":"A parcel passes through."},{"action":"Let the shutter close."}]
  }]
}
```

Use mode narrated, supplied, silent or voice-free. Give each route comparable traits using keys from context. A current instruction can exempt preference keys via top-level "overrides":["pace"]. Use "chosen" with an exact title only for a user choice. Submit the plan without a script first if ranking is uncertain. Then set "draft_for" to the winning title, "script" to exact approved-or-proposed words (empty string for wordless), and "seconds" to the runtime estimate. Set "omit_captions":true only on explicit request. Run board again. A script attached to the wrong route fails. Keep the returned revision with the displayed draft.

```sh
studio board closing-time .reel-studio/closing/plan.json --out .reel-studio/closing/directions.html
studio history closing-time
```

Return the board and the script in chat. Use only the one normal script approval. After actual approval run `studio approve closing-time REVISION` with the exact returned revision. For already approved copy record that exact draft and approval directly. For fresh narration, run `studio copy closing-time --out take-source/approved.txt` and pass that exact file to narrate.py. The helper refuses stale approvals and other audio modes. Never infer consent from ranking, opening the board, a style choice or a review. Keep ordinary production adjustments in the edit manifest without resubmitting the board. A new spoken draft needs new approval.

## Record feedback and outcomes

Capture corrections in the creator's words, plus a short reusable key and value. A specific change defaults to this reel. Use --scope series or --scope creator only for an explicit broader preference or clear repeated evidence. Use --avoid for a rejected trait. Use `--when intent=anticipation`, `--when mode=silent`, `--when audience=neighbours` or `--when tag=street` for an explicitly conditional instruction. Conditions use exact matches after normalising case and whitespace. Multiple different conditions must all match. Scope takes priority in reel, series, creator order. At a given scope, more conditions win. Equally specific conflicting matches leave the key unscored. A new value replaces the same key, scope and condition set. Use `clear` with the same conditions to retire a single rule. Without conditions it retires the key across that scope. Do not convert a technical fault into a style preference. Add a regression test for recurring defects.

```sh
studio feedback closing-time pace hold "Give the reveal room in silent street stories" --scope series --when mode=silent --when tag=street
studio feedback closing-time pace natural "Keep the breath before the shutter falls"
studio feedback closing-time music added "I add my own music for this series" --scope series --avoid
studio feedback closing-time pace clear "Let the action decide the pace"
```

After approval, use a JSON edit manifest. Optional reusable selects are a silent, padded rough cut, suitable for checking continuity. Use the chosen production guide to finish the picture and sound. In shots use source-video seconds, for example {"shots":[{"source":"door.mov","in":1.2,"out":3.6}]}. Add a "callback" reason for an intentional reuse. Include actual source ranges whenever available. For generated animation retain the renderer and cue list instead.

```sh
studio cut closing-time edit.json --out selects.mp4
studio check closing-time edit.json
studio finish closing-time edit.json
studio outcome closing-time metrics.json
```

Add "export" with the final MP4 path. For captioned narration include "alignment" as one [start,end] pair per whitespace-delimited approved word and "captions" as actual renderer cues [{"text":"One order","start":0.1,"end":0.9}]. Use the final performance, mapping expansions back to original spelling. For languages without whitespace group units consistently and inspect visually. The helper checks declared timings, missing audio, silent mode, geometry, source ranges and drift. It cannot see burned text, hear a performance or verify a claim. Repair errors, inspect warnings and recheck. For finish include "review" describing the actual sound-on and muted checks and "lesson" explaining what to reuse or change. Preserve rejected routes and the approved script locally.

When real analytics arrive use {"platform":"instagram","window":"7d","observed":"YYYY-MM-DD","metrics":{"plays":1200,"saves":18,"completion_pct":42}} with actual values only. Other supported metrics include reach, shares, replays, retention_3s_pct, dropoff_s, average_watch_s and satisfaction_5. Context computes medians from at least two reels per platform, time window and length group, using the last recorded snapshot per reel and window. Saves and shares use reach as the denominator. Compare like windows, visibility, audience and duration. Look for drop-offs near edit points, compare save/share rates with the same denominator and keep creator satisfaction separate. A single result suggests an experiment. Never turn correlation into a rule.

## Grow the reference collection

When a brief exposes an unfamiliar technique, a stale source, a recurring failure or a reference the user likes, look up relevant originals and process notes during research. Review the actual material when accessible. Log what was visible, what was only reported, a specific edit, its purpose and a failure condition. Never send a private brief or unreleased footage as a public query. Prefer an original with a concrete move over an engagement leaderboard. Refresh on these triggers or a direct research request. No daemon runs in the background.

Run `studio reference closing-time ref.json` with url, observed (YYYY-MM-DD), tags (array), technique, use_when, limitation and status candidate. For a matching later brief, test the move against the same beat without it using existing material or an approved edit. Document "test" and "result" and re-submit with status tested if it helped. Retire failures with status retired. Only tested entries appear as reusable techniques. Candidate links remain research leads. Keep shared guide changes deliberate, with a repeatable example, reviewed evidence, and a new benchmark. Respect the dated Instagram research criteria for claims about formats.
