# Review a possible preference

Draft an independent interpretation of the current story before looking at past choices. Keep that route available when viable. Use the [private studio](studio.md) to record exactly what the creator saw, any recommendation shown and the response. If memory is off, leave past choices out of the session.

## Offer a short trial

Check the inference's context, evidence, contrary choices and alternative explanations. Two different briefs with different sets of feasible options must isolate the same trait. Repeated presentations, accepting a recommendation, engagement numbers and production issues cannot establish that preference on their own. A contrary choice calls for review.

For example, the creator chose the longer pause in two silent street stories. Show the two decisions, the order with explicit rules and the proposed change on a fresh tie. Ask whether they want to try that tie break for the next three eligible briefs. Until they opt in, the hypothetical order stays in `shadow`.

Use the same private root, creator and series throughout. Set `D` to the installed `scripts/director.py` path. Read the current version with `python3 "$D" closing-time status`. Find the inference in the returned `hypotheses` list after drafting a board. Copy its ID into a private JSON file such as `control.json`.

```json
{"id":"replace-with-the-inference-id","decision":"trial"}
```

```sh
python3 "$D" --version "$VERSION" closing-time control control.json
```

Choose `decline` to dismiss the suggestion or `retire` to roll back a trial. Refresh the version before each change. Both leave the creator's original decisions intact. A standing preference requires its own explicit instruction through `feedback`.

## Check the next board

Compare `_trace.without_rules`, `_trace.with_rules`, `_trace.trial.order` when present, then check the creator's final choice. A trial can reorder available directions tied on story, visual quality, feasibility, rank and explicit preference adjustment. A specific selection, override or rule for that trait takes priority. When several permissions apply, the most recent eligible one takes precedence.

The trial trace identifies the inference in `used` and cites the supporting decisions in `evidence_ids`. A matching tie counts even when the preferred direction already leads. Repeated drafts of one brief count once. Unrelated contexts and unequal scores consume no slots. The third distinct eligible brief ends the trial. A contradiction stops it early. Forgetting a contradiction does not reopen permission. Removing supporting evidence also stops the old grant.

Report the trial's `state`, eligible `briefs`, how many orders `changed` and how many briefs have comparable `responses`. The `outcomes` counts use the latest comparable response per brief. `support` means an independent choice, `exposure` means accepting a displayed recommendation and `conflict` means a contrary choice or explicit rejection. A change in order says nothing on its own about influence. Review the actual decisions and missing responses before proposing another trial.

## Test a production technique

Save a `candidate` with `studio reference` as described in [the reference collection](studio.md#grow-the-reference-collection). Treat links as research leads. Check the source and record the move, where it helps and a known limitation. Compare two edits of the same beat using available material. Preserve the evidence even when the comparison fails.

Use the candidate event number returned by the studio. For example, save this review as `comparison.json` after inspecting both versions.

```json
{
  "candidate_id": 17,
  "beat": "The last customer passes a parcel through the shutter.",
  "without": "Hold on the wide shot until the parcel lands.",
  "with_technique": "Match the parcel position across a cut to the counter.",
  "passed": false,
  "reason": "The parcel jumps left and the handoff becomes hard to follow."
}
```

```sh
python3 "$D" --version "$VERSION" closing-time compare comparison.json
```

A failed test retires the candidate. A successful test keeps its tags, conditions and limitations. Check those limits against the next story before reuse. To withdraw a tested technique, submit its reference with status `retired`. Start a new candidate to retest a revised move. None of these records changes the creator's taste profile.
