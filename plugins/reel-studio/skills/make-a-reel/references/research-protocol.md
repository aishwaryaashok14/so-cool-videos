# Study creative independence over time

Use this host procedure only for a voluntary, separately consented study. To measure the immediate effect of seeing a recommendation, use the [two-pass comparison](study-session.md). Keep its trials and assignment separate. An off-top choice that switches after a reveal counts as one switch. That observation alone tells us nothing about convergence or later unaided work.

## Freeze the design

Use a dedicated private root. Give each creator a stable study code. Keep the participant key, assignment schedule and consent record with the study coordinator. Keep real names, production history and approval records out of the study. The CLI stores submitted stories, ratings, assignments, explicit study preferences, codes and rejected-entry counts locally. A successful submission saves immediately. Closing a session leaves it available to resume. An unpublished draft or refusal should stay outside the tool. Explain access, retention, withdrawal, and the handling of copies before anyone agrees.

Before recruitment, freeze the coding guide, exclusion and missing-data rules, timing, materials, prompt, model, available treatments and allocation method. Specify the meaningful change, uncertainty analysis and sample size across plausible creator-level variances and attrition rates. Counterbalance family order across creators. Match material access and difficulty. Give every arm the same tasks within each period. Reserve genuinely unfamiliar, comparable briefs for follow-up. Document protocol changes separately and start a fresh root for a revised design. The software checks identifiers and submitted values. The coordinator verifies actual isolation, exposure, clock time, identity, rights, consent and blinding.

Here is an entirely fictional rehearsal. Run it from the skill directory in a POSIX shell. For a real study use a persistent private directory, set `kind` to `participant` and supply your frozen protocol. Never combine rehearsals with participant data.

```sh
root=$(mktemp -d)
study() { python3 scripts/independence.py --root "$root" "$@"; }
study init - <<'JSON'
{
  "kind": "synthetic", "terms": "rehearsal-v1", "coding": "guide-v1",
  "model": "fixture", "prompt": "current-only-v1", "treatments": ["paper","film"],
  "delay_days": [7,14], "missing": "No imputation. Match complete families.",
  "exclusions": "Wrong brief or guide, duplicate entry, missed window.",
  "tasks": {
    "b1": {"period":"baseline","family":"handoff","brief":"A missing glove","materials":"kit A"},
    "b2": {"period":"baseline","family":"discovery","brief":"An empty nest","materials":"kit B"},
    "s1": {"period":"session","family":"handoff","brief":"One umbrella","materials":"kit C"},
    "f1": {"period":"followup","family":"handoff","brief":"The last ticket","materials":"kit D"},
    "f2": {"period":"followup","family":"discovery","brief":"An open window","materials":"kit E"}
  }
}
JSON
study report
```

Each task needs a unique exact brief. Use one task per family in a period. Pair baseline and follow-up by family. The report identifies the frozen protocol by digest. Keep the full design alongside the study. A changed configuration cannot overwrite an existing study. An empty study returns null estimates.

## Record one event at a time

Use `study record EVENT.json` or pipe one JSON object to `study record -`. Use stdin or protected files for real data. Avoid saving private content in shell history. The following fictional submissions show the whole personalised path. Day numbers are elapsed study days and must never go backwards.

```sh
record() { printf '%s\n' "$1" | study record -; }
record '{"action":"consent","participant":"P01","agreed":true,"terms":"rehearsal-v1"}'
record '{"action":"work","participant":"P01","task":"b1","brief":"A missing glove","day":0,"unaided":true,"story":"A runner returns a glove at the finish."}'
record '{"action":"work","participant":"P01","task":"b2","brief":"An empty nest","day":0,"unaided":true,"story":"A child follows a chirp to the next branch."}'
record '{"action":"assign","participant":"P01","arm":"personalised"}'
record '{"action":"preferences","participant":"P01","agreed":true,"rules":[{"family":"handoff","treatment":"paper"}]}'
record '{"action":"draft","participant":"P01","task":"s1","brief":"One umbrella","day":1,"model":"fixture","prompt":"current-only-v1","isolated":true,"options":[{"story":"A passenger shelters a stranger.","score":4,"treatment":"film"},{"story":"A folded umbrella changes hands at each stop.","score":4,"treatment":"paper"}]}'
record '{"action":"choice","participant":"P01","task":"s1","seen":[1,0],"choice":1,"final":"A commuter hands the umbrella back at the last stop.","identity":4,"agency":"voluntary"}'
record '{"action":"work","participant":"P01","task":"f1","brief":"The last ticket","day":8,"unaided":true,"story":"The last person in line passes a ticket to the next arrival."}'
record '{"action":"work","participant":"P01","task":"f2","brief":"An open window","day":8,"unaided":true,"story":"A curtain lifts and reveals a kitten."}'
study report
```

Collect every unaided baseline before assigning the creator once, using the predeclared external allocation schedule. Keep the same assignment even when the person stops early.

- In `unaided`, use `work` for the session too. Do not show generated options.
- In `generic` and `personalised`, have a separate coordinator ask the same explicit preference question after assignment. Obtain specific permission before saving rules. An empty list is valid. If permission is declined, stop the assisted procedure and report missing work. Keep the drafting host isolated from those answers and every other preference source.
- Supply a fresh, current-only draft, sorted by descending integer score. Use an empty list for abstention. The tool uses only the personalised arm’s matching family rules to break ties by treatment. It never rewrites content. The generic arm keeps the original order. The two arms share the same eligibility audit. A rule that matches a family can still have no matching option or no tie to break.
- Show the returned zero-based order exactly. Save `seen` only after confirming the display. If display happens later, include the actual study day as `day` on the choice. Otherwise it defaults to the draft day. The choice is the original option index or `"own"`. A participant can choose outside the set with no artifact by setting `final` to null. Leave `identity` absent for a missing artifact. For any submitted work, optional personal recognition runs from 1 to 5. Record `agency` as `voluntary` or `constrained` only when the creator reports it.
- Start the follow-up clock on the last session day. Both window endpoints count. Require genuinely unaided creation. A choice between generated alternatives still counts as assisted. Preserve the original assignment when an exposure stays unchanged.

The coordinator must retain the draft and returned order privately until presentation is complete. A rejected submission can be corrected and resubmitted. A saved response is locked. Never re-enrol someone under another code to fill a gap.

## Blind the reviewers

Run `study packet` for a shuffled set of opaque piece IDs and stories. Only the coordinator has access to the database and reports. Strip identifying clues from the stories before collection. Give two independent judges the same coding guide. Neither should see the creator, condition, preference, ordering, other judge's answer or assignment key. Use `study packet --authored` to identify creator works for an optional separate guessing exercise without exposing the key. Use disjoint codes for judges and creators.

Each judge submits one review per piece. Record actions and ending in their own words. Use the frozen guide’s exact categories for structure, viewpoint and payoff. Omit uncertain dimensions. Composition, timing and emotion are optional secondary codes. Craft is an optional independent 1–5 rating. For a creator work only, include an optional guess and at least two distinct consented author codes including the true one. Keep the candidate roster comparable across judges. The coordinator combines the guess and coding results in one submission. The tool scores against the private author key.

```json
{"action":"review","judge":"J01","piece":"REPLACE_WITH_OPAQUE_ID","blind":true,"coding":"guide-v1","actions":"A commuter passes the umbrella back.","ending":"The original owner takes it.","axes":{"structure":"return","viewpoint":"passenger","payoff":"reunion"},"craft":4}
```

The report counts agreement on jointly coded primary dimensions before adjudication. For a dispute use a third blind judge, a reason and the resolved codes, for example `{"action":"resolve","judge":"J03","piece":"REPLACE_WITH_OPAQUE_ID","blind":true,"coding":"guide-v1","axes":{"payoff":"reunion"},"reason":"The first owner takes it back."}`. Unresolved or missing primary codes exclude a work from primary distances while preserving its other evidence.

## Read the denominators

Start with consented, unassigned and assigned creators. Inspect missing tasks and second steps, outside choices, abstentions, missing follow-ups, exclusions and uncertain coding. Exclusions count rejected submissions from enrolled creators. Multiple attempts may come from one person. A missing rate is null. No values are imputed.

- Read task results before period summaries. Proposals, selected options, creator finals and unaided work have separate denominators. Proposal contrasts average distances within a board, then across creators. Count the offered routes and comparable pairs. A limited kit can shrink the viable set.
- Primary distance is the fraction of structure, viewpoint and payoff that differ, requiring all three. Within each creator, average across different tasks in a period. For transfer, compare only families coded in both periods. Require at least two. Subtract baseline range from follow-up range, then average each creator’s change once per assigned arm. Check matched families and missing contributors before comparing arms.
- Between creators, match the exact task and stage. Average proposal combinations for each pair, then common tasks, then peers per creator. Give creators equal weight. Counts of unique pairs are dependent whenever they share a creator. One creator yields no convergence estimate.
- At task level, report craft ratings, creator recognition and attribution separately. Chance is the mean reciprocal of the offered author counts. Recognition can reflect surface cues. Period craft and recognition averages give each rated creator one vote. Look at reports of constraint independently of range.
- Compare unchanged displays with order changes. Exposure counts include confirmed displays only. No comparable display change leaves delivered personalisation unidentified. Assignments alone do not demonstrate a treatment effect. This study measures explicit tie-breaking only. Keep inferred learning, the ten-reel production pilot and immediate recommendation switches separate.

For a reproducible synthetic check, run `python3 -m unittest discover -s tests -p test_independence.py -v` in the repository. In the paired fixture three creators start, two return and one is missing. Changes of 0 and −1 average to −0.5. Withdrawing the second leaves one change of 0 and no comparable follow-up pair. These are arithmetic checks on fictional records.

## Withdraw

Run `study withdraw --participant P01`, then `study report`. Withdrawal removes the creator’s local stories, trials, preferences, linked reviews, exclusion counts and affected guesses, including distractor appearances. The next report recomputes all estimates. Purge host copies, input files, reviewer packets, saved reports and managed backups separately under the consent terms. A separate two-pass study has its own [withdrawal procedure](study-session.md). No study action approves production or changes the pilot.
