# Take one story across production tools

Preserve the creative decisions before choosing a renderer. The creator can start with a sentence and leave this work to the host. After approval, open **Compare production tools** in the [workspace](workspace.md). Select a shot and switch between adapters. The specification and each set of instructions can be saved separately. No provider is contacted. Keep the complete files private.

## Prepare the plan

Use the [director](reel-loop.md) for the brief, first reading, alternatives and approval. Preserve the approved words and identified recording. The specification covers the selected route, audience, intention and its source, takeaway, opening, arc, ending, emotion, treatment, editing direction, traits, sound, screen copy and constraints. The model receives only a visual prompt if the host later sends one. Personal learning stays in the creator's original series. [Portable preferences](exploration.md) have a separate, reviewed export.

- Give each beat one action. Optional text fields include camera, composition, movement, lighting, continuity, end_frame and text. Repeat character and location details where needed. Use numeric start and end seconds for every beat when pacing matters. Otherwise the compiler divides 24 fps frames evenly and labels timing as an estimate. Review the estimate before using it. Include 1–100 shots of at least three frames, covering at most five minutes in 9:16.
- Use the plan's optional `visual_policy` object for model-facing rules. For example, `{"generation":"allowed","must":["Keep the blue door in view"],"avoid":["lettering"]}`. Set generation to `forbidden` for an existing-material-only request. Changing this policy changes approval. Translate relevant free-text restrictions into these fields before approval. General constraints stay in the local editing instructions. The software cannot interpret every restriction in prose.
- A beat with a material ID pins an existing shot. Keep its selected frame, identity and permissions. The local studio validates it again on return. A reference-only image cannot serve as production footage. A change to a selection can require a fresh board.
- Keep narration, typography and sound in the local edit. Any supplied take and timing data remain subject to the original locks. A digest identifies the locks without disclosing voice IDs or credentials. Review the visual wording for private details. Do not submit the full document or an unreviewed prompt to a provider.

## Compile without spending credits

The following commands use the director helper from the [shared workflow](reel-loop.md) and an already approved reel. Use a new destination for each saved file. The two standalone Python modules creative_spec.py and adapters.py can recompile a saved specification without access to the studio, network or personal history.

```sh
direct after-hours options
direct --out .reel-studio/story.json after-hours spec
direct --out .reel-studio/runway.json after-hours adapt runway
python3 "$D/adapters.py" .reel-studio/story.json veo --out .reel-studio/veo.json
python3 "$D/adapters.py" .reel-studio/story.json generic
```

The versioned creative-spec/1 document has a SHA-256 ID over its canonical JSON content excluding id. A shot-requests/1 packet covers the spec ID, target, model, ordered shots, edit instructions and trimming. Both IDs detect stale work. Neither proves origin or grants production rights. Never accept an imported JSON file as approval. The director recompiles the packet from the live project before using returned media.

| Target | What is prepared | Limits |
| --- | --- | --- |
| runway | [Gen-4.5 text to video](https://docs.dev.runwayml.com/api/) request body, endpoint and version header | [Portrait 720:1280](https://docs.dev.runwayml.com/assets/inputs/), 2–10 integer seconds, conservative 1,000 character limit |
| veo | [Veo 3.1](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/veo/3-1-generate) model ID, operation and [parameters](https://docs.cloud.google.com/gemini-enterprise-agent-platform/reference/rest/Shared.Types/VideoGenerationModelParams) | Portrait, 4, 6 or 8 seconds, audio generation off. Supply your own project and location when using a provider client. |
| generic | One plain-language prompt and target duration per generated shot | Host must check the chosen tool's capabilities and record its model name and version on return |
| vector | Timed action list for the local drawing renderer | Host supplies original shapes and animation. Wordless, silent, up to 90 seconds and 64 beats. |
| footage | Local shot list | Use registered production clips and permitted ranges. No generation. |

Auto suggests the compatible named model with the fewest unused frames, breaking ties alphabetically. Generic instructions are the fallback for unsupported lengths or prompt limits. Footage is suggested when generation is forbidden or all shots are pinned. No tool is chosen for its assumed aesthetics, price or availability. A longer generated shot is trimmed from the end. When the action would be lost, revise its timing before using that shot. No adapter truncates a long prompt or splits an action automatically.

## Bring the result back

1. Review the proposed requests, checking for sensitive details and source rights. External generation requires separately authorised provider access. Only the model-facing request body belongs in that call. The studio sends nothing and cannot verify which external model made a file.
2. Register each returned clip on this reel through material with produce permission. Bind the returned digest and shot ID in order. Pass a render payload of the following form with one entry per shot. Use the actual packet hash. Add model inside execution only for generic returns. Use the model name and version, with no credentials or file paths.

```json
{
  "scene": {
    "execution": {"target":"runway","packet":"<packet hash>"},
    "clips": [
      {"shot":"s001","material":"first","digest":"<selected file hash>","in":0},
      {"shot":"s002","material":"second","digest":"<selected file hash>","in":0},
      {"shot":"s003","material":"last","digest":"<selected file hash>","in":0}
    ]
  }
}
```

3. The compositor takes the specified frame count from each clip starting at in seconds, defaulting to zero. It drops incoming sound. Preserve any caption, take, bed or removal settings through the [compositor](production.md). Separate overlays on top of spoken captions require a dedicated finishing pass. For vector, add the execution object to an authored drawing scene. Match the storyboard actions and shot boundaries. Existing standard render calls without execution remain available and do not enter model comparisons.
4. Check the file in the screening room and finish with the exact digest, review and lesson. Optionally enter story, look and pacing fidelity scores from 1 to 5 in the screening room or a top-level fidelity object. Review the intended emotion, continuity and timing yourself. An output duration check cannot assess meaning.
5. Use `direct after-hours variations` or Research → Versions. Compare reviewed cuts only within the same specification ID. Identical file digests count once. Imported model labels are declared by the editor. Missing scores stay missing. These comparisons are descriptive. They cannot separate model influence from prompt wording, sampling and editing. Use separate consented studies to investigate influence.

## Rehearse the handoff

Run `python3 "$D/portable_demo.py" build/one-story` with a new directory. The synthetic example draws one eight-second animation, reassembles it as four clips, prepares the two provider packets and a manual packet, and saves an offline viewer. The two local cuts share the same source artwork. No external model output or real creator judgment is included.
