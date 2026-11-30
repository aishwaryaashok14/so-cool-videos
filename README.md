# So Cool Videos

Turn a topic into a short vertical explainer. Pick a style, review the exact script, then approve it for narration and production. The finished Paper Desk example follows a hole in a slice of toast back to an air pocket in the dough.

[![Four frames from Why Bread Rises](productions/why-bread-rises/export-check.jpg)](productions/why-bread-rises/Why-Bread-Rises-Paper-Desk.mp4)

**[Watch Why Bread Rises](productions/why-bread-rises/Why-Bread-Rises-Paper-Desk.mp4)** · [Follow the production step by step](productions/why-bread-rises/README.md) · [Watch the earlier AI-agent memory example](productions/ai-agent-memory/How-AI-Agents-Use-Memory.mp4). Use GitHub’s **Download raw file** button if the MP4 opens on a file page.

## Install Reel Studio

For this checkout, open the repository in Codex. The [agent instructions](AGENTS.md) point directly to the bundled workflow. To make the skill discoverable by name in another project, run the installer from this repository. It uses Python’s standard library and copies the skill together with its style references, writing guide and narration helper.

```sh
git clone https://github.com/aishwaryaashok14/so-cool-videos.git
cd so-cool-videos
python3 install_skill.py --project /path/to/existing-project
```

For a user-wide standalone installation, run `python3 install_skill.py --user` instead. The project destination is `.agents/skills/make-a-reel`; the user destination is `~/.agents/skills/make-a-reel`. Running the same install again verifies the existing copy. The installer preserves a different copy already at that path.

For a **plugin installation**, register the repository as a marketplace, then select **Reel Studio** from **so-cool-videos** in the desktop plugin directory. The plugin and standalone installation expose the same workflow. [Codex skill locations](https://learn.chatgpt.com/docs/build-skills) · [OpenAI plugin installation](https://developers.openai.com/plugins/build/plugins)

```sh
codex plugin marketplace add aishwaryaashok14/so-cool-videos
```

## Make a reel

**[Browse the Instagram explainer style library](plugins/reel-studio/skills/make-a-reel/references/instagram-explainer-styles.md)** for eight sourced formats. Each format links to original Reels and a dedicated production guide covering staging, writing, motion, sound, silent delivery, a worked beat sheet and repairs for common editing problems. Try “Explain how an agent chooses a tool as a hand-drawn explainer,” or give just the topic and let the workflow choose.

> Make a reel about why bread rises. Paper Desk style.

The first response should give you the exact spoken script, estimated runtime and main visual beats. Request any changes there. Once you approve a version, the agent uses ElevenLabs for the voiceover, times captions and visual actions to the recording, mixes the sound and checks the vertical export. A script-only request ends at the draft.

| Style | Example request | What shapes the edit |
| --- | --- | --- |
| [Paper Desk](plugins/reel-studio/skills/make-a-reel/references/paper-desk.md) | “Make a Paper Desk reel about how AI agents use memory.” | A fixed overhead desk, a saturated blue mat, paper props and hand-lettered notes. Pinch a tab to retrieve it, slide a slip to move it, or point to a change that deserves a closer look. |
| [Plot Twist](plugins/reel-studio/skills/make-a-reel/references/plot-twist.md) | “Make a Plot Twist reel about how bubbles travel through sparkling water, with a café reveal.” | A glossy 3D demonstration, a curiosity hook, quick cuts and a hard turn into the supplied product or payoff. |
| [Vox Paper Collage](plugins/reel-studio/skills/make-a-reel/references/vox-paper-collage.md) | “Explain how my neighbourhood changed using these two dated maps. Vox Paper Collage style.” | An editorial question, visible source material and purposeful crops, annotations or reveals. Each move directs attention to a piece of evidence. |

For a topic-only request, the agent chooses a style and gives its reason alongside the draft. All styles use the [Clear Professional Writing guide](plugins/reel-studio/skills/make-a-reel/references/clear-professional-writing.md). The [single-file style guide](Reel-Styles.md) is handy for model instructions in a tool that accepts Markdown.

## Narration

Use a signed-in ElevenLabs Text to Speech workspace or the bundled [speech-with-timestamps helper](plugins/reel-studio/skills/make-a-reel/scripts/narrate.py). The helper reads `ELEVENLABS_API_KEY` and either `ELEVENLABS_VOICE_ID` or a supplied `--voice-id`. Keep credentials in the environment. Pass the approved script as a UTF-8 file and choose a new output directory for the take.

```sh
python3 plugins/reel-studio/skills/make-a-reel/scripts/narrate.py \
  --script productions/why-bread-rises/approved.txt --out take-01
```

That command requests a new recording using your ElevenLabs account. To reproduce the bread example with its original voice and timing, use the [offline rebuild](productions/why-bread-rises/README.md#rebuild-the-reel).

## Examples and source files

- [Why Bread Rises](productions/why-bread-rises/README.md) includes the approved 130-word script, shot cues, cutout artwork, 53-second pre-narration edit, Roger take, word timings, paper sounds and 48.375-second final.
- [How AI Agents Use Memory](productions/ai-agent-memory/README.md) preserves the earlier Paper Desk prototype, its Monday/Friday layout, original narration and editable source.
- [Make a Reel](plugins/reel-studio/skills/make-a-reel/SKILL.md) defines the shared workflow and links each style’s complete production directions.
