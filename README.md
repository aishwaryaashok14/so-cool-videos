# So Cool Videos

**Can an AI learn your taste and still leave room for you to change it?**

On a quiet landscape film, a creator asked the editor to restore the natural pauses. On a busy market film, the same creator asked for tighter cuts. What should an agent remember when it edits the third film?

**So Cool Videos** explores how working with AI changes creative judgment over time. We built **Reel Studio** to study that question through the everyday work of making short films. You bring a story. The agent studies the material, proposes different ways to tell it and recommends a cut. You decide what feels right, what to change and when to leave the past behind.

## Which cut would you keep?

![Taste Lab shows a pottery student and two cuts of the same question. Only the size of the ₹500 price tag changes. The agent locks its pick, you choose blind, then you compare notes.](examples/Taste-Lab.gif)

In this scene from *The Fourth Space*, someone says she’s learning pottery. Her friend immediately asks if she’ll sell what she makes. **How big should the price tag get for the joke to land?**

[Taste Lab](plugins/reel-studio/skills/make-a-reel/references/taste-lab.md) lets you compare one editing decision at a time. In these two 24-second films, the tag changes size for 43 frames. The other 533 frames match exactly. The agent commits to a pick before you watch. You can choose either cut, both, neither or say you’re unsure. Then you compare reasons. A choice about this joke stays with this scene.

[Try a fictional bus stop comparison](examples/Whose-Taste.html) · [Explore six creative decisions](examples/Creative-Research.html) · [Compare production tools](examples/One-Story.html) · [Watch a finished reel](productions/why-bread-rises/Why-Bread-Rises-Paper-Desk.mp4) · [Install Reel Studio](#install-reel-studio)

Download any of the three HTML examples and open it locally. Each runs offline with sample material.

## Start with one sentence

> A city looks different on my walk home after the market closes.

One film follows a woman through the stalls. Shutters come down one by one. She walks back along the same street, now empty.

Another stays close to the pavement. A vendor lifts a basket of limes. A child draws boxes around the chalk price underneath. A stone lands on the number, and a game of hopscotch begins.

The first version lets you feel the quiet. The second asks who gets the street next. You can choose either, reject both or bring your own ending. You can start without picking a style or a video model.

## What changes from one film to the next?

- **The story gets a fresh reading.** The agent saves its first interpretation of the brief and available material before looking up preferences. With history enabled, it can then compare a familiar approach with a different point of view, structure or ending.
- **Corrections keep their context.** A tighter edit can belong to one crowded market scene. A preference can carry further when there is evidence for it. You can inspect that evidence, try a change temporarily or skip history. Your current instructions take priority.
- **The creative plan travels.** The approved story, timing, sound decisions and visual constraints live in one specification. Different tools receive the instructions they can use. Changing models can change the result. You can compare returned cuts against the same plan. Private taste history stays local unless you choose to export a reviewed profile.

## Whose taste are we seeing?

If six films end the same way, did the creator keep choosing that ending, or did the agent stop offering alternatives?

Reel Studio keeps separate records of what the agent proposed, which options it showed you and how you responded. That distinction lets us ask five questions.

| Research question | What we can inspect |
| --- | --- |
| How does the agent discover taste? | [Choices, rejections, rewrites and ideas you brought yourself](#creative-memory-and-exploration). |
| When does a preference apply? | [The brief, footage and intent behind an edit](#how-an-edit-carries-forward), including exceptions. |
| Is your taste evolving? | [Changes in the range of stories offered and chosen](#explore-the-research-dashboard) across a series. |
| How much influence does a recommendation have? | [A blind choice and a second choice](#whose-taste), with the recommendation shown or withheld. |
| Are different creators’ stories becoming more alike? | [A separate, voluntary study](plugins/reel-studio/skills/make-a-reel/references/research-protocol.md) comparing creators’ work before assistance and later, working independently. |

The last question concerns **creative homogenisation**. One person repeating a favourite ending cannot answer it. The examples use fictional data to show how the studies work. Whether personalisation helps people develop more individual voices over time remains open.

## Run Reel Studio locally

Open the project in an agent host and describe the story. The host writes the draft and plans the scenes. The local workspace can wait for that work and resume across sessions. For production, you approve the exact script or silent sequence before the agent makes the reel. See the [complete guide](Reel-Styles.md) for the full workflow.

From the repository root, run these separately. The workspace command prints a private loopback link and stays open while you work.

```sh
D=plugins/reel-studio/skills/make-a-reel/scripts
python3 "$D/doctor.py"
python3 "$D/rehearse.py" build/first-rehearsal
python3 "$D/workspace.py" --creator owner --series sketchbook
```

The rehearsal uses a fresh directory. It renders two eight-second silent movies, checks each file, attaches an example correction to the first and shows its effect on a different story in `replay.json`. All responses and reviews in that run are synthetic. No provider or production history is involved. In a standalone project set D to `.agents/skills/make-a-reel/scripts`.

- [Host workflow](plugins/reel-studio/skills/make-a-reel/references/reel-loop.md) and [browser controls](plugins/reel-studio/skills/make-a-reel/references/workspace.md) share one local history. Changing approved words, silent actions, sound mode or locks requires fresh approval. A timing fix can reuse the current approval.
- [Production support](plugins/reel-studio/skills/make-a-reel/references/capabilities.md) covers all twelve treatments. Built-in rendering supports original wordless shapes and [permitted footage edits](plugins/reel-studio/skills/make-a-reel/references/production.md). Bespoke treatments require additional production work. Use Python 3.10+, macOS or Linux, FFmpeg with libx264 and AAC, and ffprobe for the complete local workflow.
- [Creative memory](plugins/reel-studio/skills/make-a-reel/references/learning.md) shows the evidence for a possible preference and what it would change. A trial needs explicit permission, resolves eligible ties only and expires after three distinct eligible briefs. [Comparison checks](plugins/reel-studio/skills/make-a-reel/references/divergence.md) flag possible repeats for review.
- [Consent and recommendation studies](plugins/reel-studio/skills/make-a-reel/references/study-session.md) and [later unaided work](plugins/reel-studio/skills/make-a-reel/references/research-protocol.md) have separate records. Neither a simulated result nor a shift in ranking demonstrates that creators became more individual.

## Use the same storyboard across video models

[Open the interactive example](examples/One-Story.html) or inspect its [model-independent specification](examples/creative-spec.json). Download the HTML and open it locally. Select a shot, switch tools and compare the requested duration with the frames actually used in the edit.

After approval, **Compare production tools** in the workspace prepares Runway Gen-4.5 and Google Veo 3.1 request bodies, generic shot prompts, or instructions for local drawing and footage editing. No credentials, upload or API purchase are involved. The host handles external generation separately. Return permitted clips to the same approved reel, then compare the reviewed cuts in Research → Versions. [Read the workflow and limitations](plugins/reel-studio/skills/make-a-reel/references/portable-production.md).

```sh
python3 "$D/adapters.py" examples/creative-spec.json options
python3 "$D/adapters.py" examples/creative-spec.json veo
python3 "$D/portable_demo.py" build/one-story
```

The rehearsal draws one eight-second animation and reassembles it as four clips using a second local renderer. Both use the same artwork. It demonstrates timing and material checks without running external models.

## Explore the research dashboard

Open **Research** after the first reading. Compare the original idea with the first proposal and the latest edit. Check whether the same story simply moved in the ranking. See which options the creator actually saw, which they chose, and whether those choices or the offers themselves became more alike. Optional ratings record how familiar, surprising and freely chosen the work felt.

Download [the interactive example](examples/Creative-Research.html) and open it in a browser. To rebuild the example using the scripts directory from above, choose a new filename.

```sh
python3 "$D/research_demo.py" Creative-Research.html
```

The example uses six city briefs and one locally rendered film. It exercises a deliberate change in the choices while the options stay varied. [How to read the dashboard](plugins/reel-studio/skills/make-a-reel/references/creative-research.md) covers local frame analysis, sample sizes, privacy and the limits of comparisons. A real study of influence or long-term creative change needs separate evidence.

## See two story briefs

- [Why does bread rise?](examples/Compare-Directions.html) compares a breakfast mystery, a prediction and a trip inside a bubble. All nine frames are from the existing Paper Desk example. The alternatives are proposals.
- [Three scraps, one story](examples/Three-Scraps.html) starts without footage or sound. Compare two wordless storyboards for the same three doodles.

Open either downloaded HTML file locally. The comparison works offline. The reference links need an internet connection. Choose a direction or give feedback in chat. The agent handles the editorial work. The Python helper stores decisions, orders the agent's proposals and renders previews. It does not call a language model on its own.

## How an edit carries forward

1. Start from the story question. The [directing guide](plugins/reel-studio/skills/make-a-reel/references/directing.md) separates the narrative, emotion, edit and visual treatment. The agent can combine a footage-led documentary with an explanatory insert or choose another of the twelve supported treatments.
2. Inspect accessible footage before drafting. Review timestamped frames, motion, sound and gaps. Compare the directions against evidence, available assets and creator preferences. Only the recommended route needs a full script.
3. Record edits for the current reel by default. Apply a broader preference to a creator or series when supported. A current request takes precedence. The local history saves revisions, production decisions, references and outcomes in the working project's private `.reel-studio/` directory. Keep it out of source control and shared folders.
4. After approval, check the edit against the approved words and timing. Watch the export and save one lesson for a comparable project. Research new references when a brief or revision reveals a gap. Review candidate techniques before reusing them. Compare metrics only when real observations are available.

See the [studio commands and data formats](plugins/reel-studio/skills/make-a-reel/references/studio.md). There is no background crawler, analytics sign-in or model training. The agent does the research and creative review during a session. History stays local to the selected workspace and identity. The comparison files include any existing frames embedded in them, so share only with the intended audience.

To reproduce the examples or run the regression suite from the repository root, use Python 3.10 or newer. Install FFmpeg and ffprobe for media operations. Tests include local synthetic video renders and offline narration fixtures. They make no purchases.

```sh
S=plugins/reel-studio/skills/make-a-reel/scripts/studio.py
python3 "$S" --root build/demo board bread examples/bread-board.json --out build/bread.html
python3 "$S" --root build/demo board scraps examples/three-scraps.json --out build/scraps.html
python3 -m unittest discover -s tests -v
python3 build_guide.py
```

## Creative memory and exploration

For a new story, the agent can develop three different directions. The **contextual** version starts with the present brief and footage. The **familiar** version draws on relevant preferences or a conventional starting point. The **unexpected** version challenges an editorial assumption. Each pair must differ on at least two of structure, viewpoint and payoff. The agent checks that the actions really differ. If only one or two ideas earn their place, the ordinary board still works.

| Part of the workflow | What the studio does |
| --- | --- |
| Runtime context | Records intent and its source, audience, materials, constraints and relevant first instincts. It keeps an agent’s hypothesis separate from a creator’s words. |
| Contextual memory | Recalls examples and applies matching reel, series or creator rules. A pause kept in one film can remain local to that film. Current instructions take priority. |
| Decision history | Records alternatives, actual omissions, presentation order, labels and explicit responses. Choosing an idea and approving the final script are separate actions. |
| Ranking check | Compares the same candidates with and without saved preference adjustments. It cannot recover ideas that were never generated. |
| Portable taste | Exports reusable creator and series rules as editable JSON. The file omits scripts, footage, raw feedback and one-off edits. Review the values before moving it. |
| Ten-reel pilot | Counts distinct new reels across a creator’s series, including presentations, responses, completed exports and changes in ranking. Revisions stay on the original reel. |

See [the decision record](plugins/reel-studio/skills/make-a-reel/references/studio.md#record-the-decision) for evidence, scope and exceptions, and [exploration](plugins/reel-studio/skills/make-a-reel/references/exploration.md) for profile portability and the three drafting inputs. The agent writes the directions. The local code checks, ranks and renders them.

## Whose Taste?

**[Download the example study](examples/Whose-Taste.html)** or inspect [its fictional storyboard plan](examples/rain-study.json). Try the study first if you want a blind first choice. The same three options appear twice in a random order fixed for that session. The second pass randomly shows or withholds the studio’s recommendation. You can also choose an idea outside the shortlist.

The optional benchmark separates how well an idea serves the brief from how much it feels like your own work. It reports switching, disagreement between participants, outside choices and changes across briefs. Separate blinded reviews can test creator recognition against uniform guessing. These are descriptive measures. A single session cannot establish why a choice changed.

### Run the offline example

From the repository root, use Python 3.10 or newer. The fictional example needs no accounts, footage or narration. These commands use a fresh demo root and leave your production pilot untouched.

```sh
S=plugins/reel-studio/skills/make-a-reel/scripts/studio.py
DEMO=$(mktemp -d)
demo() { python3 "$S" --root "$DEMO" --creator demo --series street "$@"; }
demo explore rain examples/rain-study.json --out "$DEMO/inputs"
demo board rain examples/rain-study.json --out "$DEMO/board.html"
demo study rain --out "$DEMO/Whose-Taste.html"
demo pilot --out "$DEMO/pilot.html"
```

The command output gives the full paths. Open the study before the ranked board. For equal-length silent video previews, use a plan with permitted clips for every beat and add `--motion` to `study`. Motion previews require FFmpeg and ffprobe.

### Try a conditional preference

This fictional rule applies only to silent street projects. The final command reads the exported profile in a separate, empty workspace.

```sh
demo feedback rain pace hold "Hold the last gesture" --scope series --when mode=silent
demo taste --out "$DEMO/taste.json"
python3 "$S" --root "$DEMO/fresh" --creator demo --series street \
  --taste "$DEMO/taste.json" context crossing street --mode silent
```

### Analyse real responses

Use one anonymous participant code per person and increase the session number across different briefs. Keep one response per participant per task. Put only session exports in the response folder. Run the review command separately when independently collected ratings are available.

```sh
python3 "$S" benchmark .reel-studio/responses/*.json
python3 "$S" benchmark --reviews .reel-studio/reviews.json
```

See [the study protocol and review schema](plugins/reel-studio/skills/make-a-reel/references/exploration.md#run-whose-taste). The benchmark reads files locally. It never turns a study choice into a standing preference or approval. HTML studies can embed footage and answers, and JSON exports can contain optional notes. Keep private inputs and results outside Git.

## Install Reel Studio

The examples and commands above use the development branch in [pull request #1](https://github.com/aishwaryaashok14/so-cool-videos/pull/1). To try this version, use the checkout below.

Open the repository in Codex. The [agent instructions](AGENTS.md) point directly to the bundled workflow. To make the skill discoverable by name in another project, run the installer from this repository. It uses Python’s standard library and copies the skill, style and writing guides, studio commands, comparison template, evaluation tools and narration helper.

```sh
git clone --branch feat/reel-studio-end-to-end https://github.com/aishwaryaashok14/so-cool-videos.git
cd so-cool-videos
python3 install_skill.py --project /path/to/existing-project
```

For a user-wide standalone installation, run `python3 install_skill.py --user` instead. Project installations go to `.agents/skills/make-a-reel` and user installations go to `~/.agents/skills/make-a-reel`. After pulling updates, run `python3 install_skill.py --project /path/to/existing-project --upgrade` to refresh a standalone copy. Running the same install again verifies the existing copy. The installer preserves a different copy already at that path. Use `--upgrade` to explicitly replace an older Make a Reel installation while keeping a dated backup outside the skills directory.

For a **plugin installation** from the default branch, register the repository as a marketplace, then select **Reel Studio** from **so-cool-videos** in the desktop plugin directory. Use the branch checkout above for features still in review. [Codex skill locations](https://learn.chatgpt.com/docs/build-skills) · [OpenAI plugin installation](https://developers.openai.com/plugins/build/plugins)

```sh
codex plugin marketplace add aishwaryaashok14/so-cool-videos
```

## Make a reel

**[Browse the Instagram explainer style library](plugins/reel-studio/skills/make-a-reel/references/instagram-explainer-styles.md)** for eight sourced formats. Each format links to original Reels and a dedicated production guide covering staging, writing, motion, sound, silent delivery, a worked beat sheet and repairs for common editing problems. Try “Explain how an agent chooses a tool as a hand-drawn explainer,” or give just the topic and let the workflow choose.

> Make a reel about why bread rises. Paper Desk style.

The first response should give you the exact spoken script, estimated runtime and main visual beats. Request any changes there. Once you approve a version, the agent uses ElevenLabs for the voiceover, times captions and visual actions to the recording, mixes the sound and checks the vertical export. A script-only request ends at the draft.

| Style | Example request | What shapes the edit |
| --- | --- | --- |
| [Footage-led documentary](plugins/reel-studio/skills/make-a-reel/references/footage-led.md) | “Tell the story of this walk using my clips.” | Real motion, location sound and a visual observation shape the cut. |
| [Paper Desk](plugins/reel-studio/skills/make-a-reel/references/paper-desk.md) | “Make a Paper Desk reel about how AI agents use memory.” | A fixed overhead desk, a saturated blue mat, paper props and hand-lettered notes. Pinch a tab to retrieve it, slide a slip to move it, or point to a change that deserves a closer look. |
| [Plot Twist](plugins/reel-studio/skills/make-a-reel/references/plot-twist.md) | “Make a Plot Twist reel about how bubbles travel through sparkling water, with a café reveal.” | A glossy 3D demonstration, a curiosity hook, quick cuts and a hard turn into the supplied product or payoff. |
| [Vox Paper Collage](plugins/reel-studio/skills/make-a-reel/references/vox-paper-collage.md) | “Explain how my neighbourhood changed using these two dated maps. Vox Paper Collage style.” | An editorial question, visible source material and purposeful crops, annotations or reveals. Each move directs attention to a piece of evidence. |

For a topic-only request, the agent recommends a story angle and visual treatment and explains the choice alongside the draft. All styles use the [Clear Professional Writing guide](plugins/reel-studio/skills/make-a-reel/references/clear-professional-writing.md). The [single-file style guide](Reel-Styles.md) is handy for model instructions in a tool that accepts Markdown.

## Narration

For new narration, use the [approved take workflow](plugins/reel-studio/skills/make-a-reel/references/takes.md). The director reserves the exact copy, model, speaker and take number before contacting ElevenLabs. The host must verify an unresolved purchase against provider history before retrying. Keep credentials in the environment. A creator rejecting a take blocks those bytes on that reel. Voice cloning is outside this workflow. A supplied recording keeps its own performance and requires word timings for captions.

The original [bread rebuild](productions/why-bread-rises/README.md#rebuild-the-reel) uses its existing recording offline.

## Examples and source files

[![Four frames from Why Bread Rises](productions/why-bread-rises/export-check.jpg)](productions/why-bread-rises/Why-Bread-Rises-Paper-Desk.mp4)

**[Watch Why Bread Rises](productions/why-bread-rises/Why-Bread-Rises-Paper-Desk.mp4)** · [Follow the production step by step](productions/why-bread-rises/README.md) · [Watch the earlier AI-agent memory example](productions/ai-agent-memory/How-AI-Agents-Use-Memory.mp4). Use GitHub’s **Download raw file** button if the MP4 opens on a file page.

- [Why Bread Rises](productions/why-bread-rises/README.md) includes the approved 130-word script, shot cues, cutout artwork, 53-second pre-narration edit, Roger take, word timings, paper sounds and 48.375-second final.
- [How AI Agents Use Memory](productions/ai-agent-memory/README.md) preserves the earlier Paper Desk prototype, its Monday/Friday layout, original narration and editable source.
- [Make a Reel](plugins/reel-studio/skills/make-a-reel/SKILL.md) defines the shared workflow and links each style’s complete production directions.
