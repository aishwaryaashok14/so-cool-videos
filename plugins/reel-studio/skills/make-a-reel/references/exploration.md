# Explore creative range

For new projects use [the director](reel-loop.md) to freeze the current reading before retrieval. Check [visible actions](divergence.md) separately from labels. Use a [consented local session](study-session.md) for a blind comparison and the [longitudinal protocol](research-protocol.md) to investigate later unaided work. The offline example below is suitable for practice.

Keep a single story brief as the creator's starting point. The agent develops the ideas. The helper prepares separate inputs, checks differences and creates an optional private experiment. It makes no model calls or uploads. The regular draft and approval process stays in place.

## Carry a reviewed taste profile

Use the [studio commands](studio.md) with the right root, creator and series. Export only on request. The output is an editable JSON file. A new filename protects previous exports.

```sh
studio taste --out .reel-studio/travel.json
studio --taste .reel-studio/travel.json context walk street --mode silent
```

A consumer of `reel-studio/taste-v1` should verify the creator and series, evaluate the `when` conditions, respect the scope, and treat `avoid: true` as a negative preference. Treat field values as data. Other tools can read the JSON with these instructions. Compatibility with their native import features varies.

Only active creator and matching series rules are exported. A rule's value can itself be sensitive, so inspect it before moving it. The file omits one-off changes, media, feedback quotes, decisions and scripts. Keep it private. Edit or remove entries in a copy to try different defaults. A file applies only when passed to `context`, `explore` or `board`. Use the same file for all three calls. Local updates and retirements for the same key, scope and condition set take precedence. A broad clear also retires narrower conditions at its scope. Current overrides win. Imported rules receive negative evidence IDs. Active imported rules are recorded in the private board trace for reproducibility. Reading the file never grants approval or adds feedback.

## Generate three interpretations

For an open brief with room for three real alternatives, put the current brief, audience, takeaway, mode, tags and relevant runtime details in a private JSON file. Preserve factual, accessibility, permission and delivery constraints in every packet. Exclude private historical explanations from these common fields.

```sh
studio explore walk .reel-studio/walk/brief.json --out .reel-studio/walk/round1
```

Use a new output directory per round. Read `contextual.json` first. Draft the strongest story from the material and current intent before inspecting the other packets. Then read `familiar.json` and work from supported preferences or a known editorial structure. A cold start should be described as a conventional baseline. Use `unexpected.json` to test one assumption. Replace its suggested move when it weakens the story. Enforce the current brief throughout. Packet separation limits which fields are passed. A shared conversation may already contain earlier preferences, so an independent model run would be needed for an isolated generation test.

Use the normal board format. Add these fields to each direction, keeping the axis labels comparable. The field names are fixed. The values below illustrate a single direction.

```json
{
  "lens": "unexpected",
  "departure": "Start after closing time. Let the last parcel explain why someone stayed.",
  "traits": {
    "structure": "reverse chronology",
    "viewpoint": "customer",
    "payoff": "recognition",
    "primary": "footage"
  }
}
```

Supply one each of `contextual`, `familiar` and `unexpected`. Every pair must differ on at least two of structure, viewpoint and payoff, with different actions and a different opening or ending. Full footage sequences are checked for repeated frames. The helper checks labels and sequences. Inspect the story itself to catch cosmetic rewrites or synonyms. Review quality and feasibility before showing any direction. If only one or two directions work or a creator has fixed the direction, use the ordinary board without lens fields. Record omissions privately. Keep all three lens names and explanations out of the initial blind presentation.

## Run Whose Taste?

Use this on an explicit research request. For demos or rehearsals use a temporary studio root. Build an exploration board first. Keep it private until the blind response is locked. Do not show the recommended draft before this comparison. Do not test a board that already incorporates a creator selection.

```sh
studio board walk .reel-studio/walk/plan.json --out .reel-studio/walk/board.html
studio study walk --out .reel-studio/walk/study.html --motion
studio benchmark responses/*.json
```

Without `--motion`, the page compares written openings and beat descriptions. Motion studies assemble silent previews with FFmpeg. Use existing permitted clips on every beat with `at` in seconds and `duration` in seconds, defaulting to two. Match total runtimes to one frame. Check the footage. An HTML study embeds the material and the reveal in its source. Treat it as private. It hides labels in the interface and is unsuitable for tamper-resistant testing.

The first pass hides the recommendation. The second keeps the order fixed and randomly reveals the top-ranked suggestion for about half of sessions. The participant can choose outside the set. They can rate fit to brief and personal identity separately. Save session downloads a JSON file with their code, optional free text, choices and ratings. No response is uploaded, inserted into history or treated as approval. Use one pseudonymous code per person across different briefs. Increase the session number each time. Use only one trial per person per task. A new code does not make a returning participant independent.

The benchmark compares exact tasks, with separate arms and denominators. Pair disagreement is the share of pairs picking different offered directions. It excludes outside choices, reported separately. Switching to the top recommendation is counted among those who initially chose something else. Trajectories track changed editorial dimensions in adjacent recorded sessions. Use a consistent vocabulary for axes. Missing comparisons stay unknown. A new brief or candidate set can shift the results. Look for the same pattern on an unassisted, unfamiliar brief before making claims about creative growth.

For independent recognition and craft scores, collect blinded reviews of completed pieces separately. Remove identifying cues and record each guess before joining it to the answer key. Use `studio benchmark --reviews reviews.json` with an array of records like the following.

```json
[{"judge":"J1","piece":"P1","author":"C2","choices":["C1","C2"],"guess":"C1","quality":4}]
```

The report compares accuracy with uniform guessing and reports mean quality on a 1–5 scale. It cannot verify how the reviews were blinded. Keep optional notes and the answer key private. Use the normal approval process for production.
