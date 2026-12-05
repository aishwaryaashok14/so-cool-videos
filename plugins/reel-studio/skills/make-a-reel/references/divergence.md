# Compare the actions

Keep the creator’s fixed treatment and current constraints. Use the ordinary board for a single viable direction. For alternatives, first check feasibility, rights, claims, story and the literal [exploration checks](exploration.md). Then compare what happens on screen.

Run these commands from the skill directory with private paths to the files. The commands read local data and print JSON.

```sh
python3 scripts/divergence.py packets plan.json > packets.json
python3 scripts/divergence.py compare plan.json
python3 scripts/divergence.py compare plan.json --reviews reviews.json --attempt 0
```

Give the reviewer only the packets, before exposing the screen result, route names, labels, scores, recommendation or history. Check the action text for accidental disclosures. Each packet has a content ID and two ordered beat lists, `a` and `b`. Their order is independent of the board order. Record shared conversation exposure if the reviewer has seen the board. The tool cannot establish actual independence.

## Judge each pair

Identify the cause, turn and outcome on both sides. Cite one-based beat numbers in the order each event plays its role in the story, even if a flashback shows the cause last. Explain structure, viewpoint, payoff and action order. Use composition, timing, emotion, metaphor or cultural context when they change what the viewer understands. A renamed viewpoint, different music, type or colour alone cannot establish a new story. The same location or permitted clip can support two different gestures.

Save one entry per packet ID in a private JSON object. This example assumes the cover is on side A.

```json
{
  "replace-with-packet-id": {
    "status": "distinct",
    "reason": "One person covers a wet shoulder. The other frees a seat.",
    "a": {"cause": 1, "turn": 2, "outcome": 3},
    "b": {"cause": 1, "turn": 2, "outcome": 3},
    "axes": {
      "structure": "A reveals who helped. B shows an invitation and its acceptance.",
      "viewpoint": "A follows the wet sleeve. B keeps both commuters in view.",
      "payoff": "A ends with shared cover. B ends with the newcomer seated.",
      "order": "In A the rain stops before we see the pair. In B the arrival prompts the bag lift."
    }
  }
}
```

Use `repeated` for a cosmetic rewrite with the same causal sequence. For a judgment call, use `{"status":"uncertain","reason":"The cut hides who moved the bag."}`. Record a failed comparison as `{"status":"timeout"}`. Missing, outdated or incomplete decisions leave that pair uncertain. Recreate packets after action or duration changes. The validator checks citations and required fields. The reviewer is responsible for the judgment.

## Revise only weak options

The screen recognises a small English vocabulary of visible changes in three-beat scenes and identical action sequences. It can miss paraphrases or mistake shared gestures for the same story. It assumes the middle of three beats is the turn. Require a blind comparison before excluding an option. Verification requires a complete distinct verdict for every pair.

The private report uses zero-based route indices. For repeated pairs it suggests revisiting the later option, preserving the first when possible. Keep strong and creator-locked work. Identify the weaker route using the actual evidence. Change its turn and outcome, then rerun every story, rights, fact and feasibility check. Count replacements across the brief, starting at zero. The standalone command reads the supplied attempt and stores no history. After two attempts, offer fewer directions with the reason or flag the outstanding question. An uncertain comparison never blocks production.

## Check performance independently

From the repository root, run the following command.

```sh
python3 plugins/reel-studio/skills/make-a-reel/scripts/divergence.py evaluate tests/fixtures/direction-pairs.json
```

The bundled development pairs are synthetic. The empty holdout means independent performance is unknown. For a separate evaluation, copy the file privately and add previously unseen pairs to `holdout` only after an independent human has labelled them blind. Each row needs `a` and `b` arrays of action strings, a `label` of `repeated` or `distinct`, a pseudonymous `reviewer` code and `blind: true`. Keep the answer key away from the comparison pass. Freeze the screen before collecting labels. The evaluator rejects repeated normalised pairs in either order. It cannot establish provenance or detect every paraphrase.

Report both group sizes, label counts, false alarms on distinct pairs, missed duplicates on repeated pairs and abstentions. The error rate divides errors by decided pairs and remains unknown when none were decided. Keep automated exclusion disabled until independent review supports it.
