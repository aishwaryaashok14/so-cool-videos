# Make a reel from any topic

Use a topic as the brief. Carry forward the user's audience, language, runtime, references, footage and delivery format. This workflow has one script approval before production. It also supports requests limited to a script, storyboard or shot prompts.

## Choose one style

| Style | Choose it when | Production notes |
| --- | --- | --- |
| Paper Desk · tabletop paper collage | An arrangement of physical pieces can make one idea understandable. Use it for a preference moving between chats, a sequence or a comparison. | [Paper Desk](#paper-desk) |
| Plot Twist · 3D demo with a surprise reveal | An honest, interesting setup creates an expectation and one hard cut can overturn it. Use it for a product, event or everyday consequence. | [Plot Twist](#plot-twist) |
| Vox Paper Collage · editorial documentary collage | A visual clue, source, contrast or dataset can carry a short investigation. Use it when the viewer should see how we know something. | [Vox Paper Collage](#vox-paper-collage) |

Honor the named style. When the user gives only a topic, choose the strongest fit and give a one-line reason alongside the draft. If more than one fits equally and there is no stated preference, use Paper Desk. Read the selected style's production notes before writing. They cover writing, narration, materials, camera, motion, edit rhythm, typography, sound and the final check. For revisions, carry forward the selected style unless asked to switch.

## Write for the ear and the picture

Write the one thought the viewer should leave with. Choose a concrete opening that can be seen and spoken in the first second. Use a real detail from the brief, or make a hypothetical example clear. For factual topics, verify the central claim and any names, numbers or cause-and-effect statement that drives the story. Where a claim depends on visible evidence, identify that evidence during the draft.

Write in the user's voice when a sample is supplied. Prefer spoken, specific language and one new thought per beat. Give the narration and the picture different jobs: the picture can show where the slip goes, while the voice explains why it will matter next Friday. Cut a line if the story reads just as well without it. Finish by answering the opening question or resolving the visual setup. Add a call to action when the brief calls for one.

Read the draft through at the intended pace. Listen for a mouthful, an unexplained term, a repeated point or a generic hook that could introduce any topic. Budget time for actions, comprehension and silence. Estimate the runtime using the actual word count and the style's read pace; a visual reveal or document can take longer than its spoken line. Shorten an overfull draft before approval.

### Edit every script with Clear Professional Writing

Apply the [Clear Professional Writing standard](#clear-professional-writing) while drafting and again after revisions, before asking for approval. Use the installed `clear-professional-writing` skill when available. The included reference carries the same standard for use in other environments.

Read each spoken line in context. If it sounds polished but says little, identify who does what, what changes, and what supports the claim. Rewrite the line around that change. Cut repeated explanations, stock openings and staged lists. Keep terms the audience needs, the user's phrasing, and details that earn their place in the story. Apply the same judgment to original on-screen copy. Preserve source quotations and the wording used in approved captions.

Read the revision aloud in the selected style. In Paper Desk, give the listener one concrete change to follow as the hands work. In Plot Twist, keep a purposeful pause or double meaning that earns the reveal. In Vox Paper Collage, keep the qualifiers the evidence requires. Preserve intentional warmth, humor and rhythm. Present the polished script directly. For a requested writing audit, show only the passages worth changing, why, and a concrete rewrite. Bring proposed edits to previously approved narration back through the existing approval step.

## Get the script approved

Present one recommended draft for a new reel. Include the selected style, estimated runtime, exact voiceover as clean readable paragraphs, and a compact beat list with the key visual actions and necessary on-screen words. Keep pronunciation notes, performance directions and source links outside spoken copy. For a silent reel, present the exact on-screen copy and visual beats as the script. For a script-only or storyboard-only request, deliver the requested material.

For a finished reel, ask once whether to produce this version and wait for the user's approval before generating narration, visual assets or the video. Research and written shot planning belong in the draft. A request for edits means revise and return the updated wording. Approval of a named style alone leaves the script pending. “Yes,” “approved,” or “make it” in response to an identified draft is sufficient. If the user supplies an already-approved script and asks for production, proceed with that exact version. Carry approval forward across the voiceover, captions and export. Bring a proposed change to spoken wording back for approval; ordinary timing, framing and audio adjustments can proceed.

## Produce the approved reel

1. **Record the approved words with ElevenLabs.** Use the user's chosen voice when specified, else select an available voice suited to the language and the selected style's performance direction. Keep the same narrator throughout unless different speakers are part of the brief. Use an authenticated ElevenLabs connection or its speech-with-timing API. Keep directions outside the text sent for speech. Listen for names, acronyms, emphasis, pauses and clipped starts or ends. Correct pronunciation using supported controls. Honor requests for silence or supplied recorded narration. If ElevenLabs access is unavailable, retain the approved copy and identify the connection needed. Use another voice provider only if the user explicitly chooses one. [ElevenLabs speech with timing](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps)
   With a configured API key, the packaged helper accepts the approved spoken text as a UTF-8 file. Run `python3 scripts/narrate.py --script approved.txt --voice-id VOICE_ID --out take-01` from the skill directory. It saves the recording, exact text and both alignment variants together. The direct API or an authenticated ElevenLabs app is also suitable when using this guide in another environment.

2. **Time the edit to the recorded performance.** Use returned character timings to form words or phrases using the conventions of the language. Where timings are unavailable, align the final recording to the approved text. Use the approved spelling in captions and check spoken expansions of numbers and abbreviations. Apply the selected style's caption rhythm. Keep everything legible in the vertical safe area.
3. **Build each shot.** Specify its exact cue, start frame, one meaningful action, camera behavior and readable end frame. Generate or film original material and preserve supplied footage, products and artwork. Carry objects, screen direction and lighting across related beats. When a live-action or cutout hand enters the frame, keep the wrist, cuff and sleeve connected to the entry edge through the entire reach and withdrawal. Check the deepest reach on the exported crop. For a request limited to shot prompts, supply these instructions in the selected style.
4. **Review and deliver.** Watch the actual 9:16 export at phone size with sound for script fidelity, intelligibility and timing, then mute it to check the visual argument. Check the opening second, decisive beat, final reading hold, overlays and audio/video duration. Follow the selected style's own final check. Deliver the playable video for a production request. If a required capability is missing, deliver usable work and label its status accurately.

## Paper Desk


**Default length and rhythm.** Aim for 50–65 seconds with calm, conversational narration. Hold the overhead camera steady above a blue cutting mat. Leave a narrow strip of colorful desk objects at the top, with the center and lower edge available for the explanation and captions.

1. **Open on the subject.** A hand opens a book or places a paper title card. Put the topic's hook on the page. Use a numbered title when the topic belongs to a series.
2. **Lay out the explanation.** Give each subject a fixed column. A cut-out portrait suits a person, a photo or silhouette suits an object, and a hand-drawn symbol suits a concept. For a process, arrange its stages in a row. A single entity can move through successive positions.
3. **Make each placement mean something.** Bring in one hand-lettered strip as the narrator says the corresponding idea. Show fingers enter, place, and release it. Keep earlier pieces in place. A single overhead composition should let viewers compare examples or follow the process. Preserve paper edges, contact shadows and the slight irregularity of the handwriting.
4. **Close the thought.** Add one final handwritten note that says what the arrangement shows. Hold the complete desk for a readable beat. Use bold white sans-serif for the changing spoken captions. The paper labels remain in view.

### Direct the hand for the meaning of the beat

Start with what the viewer needs to understand. Choose a gesture that makes that change visible with the actual prop on the desk. Leave the hand out when the viewer needs a moment to read. Use these as options.

| Story beat | Physical direction |
| --- | --- |
| Select one item from several | Approach the chosen slip with thumb and forefinger open. Pinch an exposed corner, lift it clear of the other slips, and leave the rest in place. |
| Move something into a group or change its priority | Keep a fingertip on the paper and slide it across the mat. For “blockers first,” nudge the blocker strip to the top of the stack so its new position explains the phrase. |
| Save something for later | Steady the pocket if it shifts. Guide the slip under its lip until only its labeled tab shows, then release it. |
| Retrieve or reuse something | Pinch the exposed tab and pull until the writing is revealed. If the original remains saved, leave it in the pocket and carry a matching copy into the new layout. |
| Compare, connect or reveal | Point beside each item in turn for a comparison. Trace the path between items for a connection. For a reveal, catch the edge of the covering flap and turn it back. |

In the shot direction, name the prop, where the fingers make contact, the path it takes, the word the action lands on, and what the viewer sees after release. Start the reach just before the cue. Land the meaningful moment on the word: the slip disappears into the pocket on “save,” or the writing clears the lip on “retrieve.” Let the hand withdraw before the viewer needs to read.

For animation, show distinct approach, grip and release poses. A pinched corner flexes as the paper lifts and its shadow separates from the mat. A sliding strip stays flat with a tight contact shadow. Keep the fingers attached to the same point during transport, open them when the paper settles, and carry the paper's final position into the next shot.

Keep a continuous arm from fingertip to frame edge throughout each reach. Dress the hand model in a long sleeve with a visible cuff. As the fingers travel farther across the desk, more of the same sleeve enters from that side. Keep the cuff at the wrist and let the fabric follow the forearm angle and cast a contact shadow. For cutout animation, build enough sleeve beyond the crop for the deepest reach, mirror the whole arm for the other entry side, and anchor the fingertips to the prop. Scrub entry, maximum reach, release and withdrawal. At each frame with a hand over the desk, trace the unbroken silhouette back out of the picture.

**Edit check.** Mute a middle beat. Can a viewer see where the new piece belongs and what it adds? Check the final note against what the layout actually demonstrates. Watch the pickup and release at normal speed. Can you tell whether the hand lifted, slid or merely indicated the piece?

### Write and voice for the desk

Write the explanation in the order that someone can assemble it. Introduce one concrete example early. Give each new piece a job in the sentence. If the label already says “three bullets,” the narrator can explain why that preference is worth saving. Let the last line name what the assembled desk lets the viewer see.

Direct ElevenLabs as a thoughtful person explaining something across a worktable. Use a warm conversational read, a small breath between placements and a little emphasis on the handling verb. Let a complicated placement finish before starting the next thought. For the memory example, place the slip on “save,” leave a breath to read its tab, then begin Friday's question.

### Shoot, animate and mix

Keep the board registered across shots with the same grid intersection, hand scale, dominant light direction, sleeve and contact shadow. Frame from directly overhead. Once a column has meaning, keep it in place. A tighter insert can reveal a small label if the return shot preserves orientation. Use a paper edge or a hand covering the frame for a cut when useful.

Choose the material for the thought. A stiff index card lifts as a unit, a thin slip flexes at the pinched corner, and a sticky note peels away from its adhesive edge. Animate those differences. For a hand assembled from images, use separate open, contact and release poses with a consistent finger count and grip point. Let the hand leave the text clear. Use quiet, close paper sounds only when something touches, slides or settles.

Keep bold white, word-by-word captions low, with a clear lane between captions and paper. Place permanent handwritten labels beside their pieces. At phone size the final note and its key evidence should be readable during the last hold. Review one pickup, one transfer and the ending with the sound muted.

**Reference.** [Hunter Has Ideas tabletop reel](https://www.instagram.com/reel/Dfm8v3rMFd3/)

## Plot Twist


**Default length and rhythm.** Aim for 28–35 seconds with roughly eight cuts across the reel. Let a macro shot linger while the narration stays punchy. For a 30-second cut, aim the reveal near 20 seconds. Treat these numbers as editing targets and scale them to the requested runtime.

1. **Design the cut first.** Write down the frame the viewer expects next and the first frame they actually get. Give them one visual or verbal connection, such as a shared movement, silhouette or double meaning. Keep the destination a surprise.
2. **Earn the viewer's curiosity.** Open with a spoken “what happens if” question and an original, simple 3D demonstration. Set glossy objects on a saturated blue grid floor. Show the setup wide. Move close to one moving detail. Let the action develop far enough for the viewer to predict the outcome. Use props and movement that fit this topic.
3. **Change worlds in one frame.** Around two thirds in, hard-cut from the rendered demonstration to a real-world close-up or a clearly differentiated photographic treatment. Make the first payoff frame legible without explanation. Follow with two or three tight shots that demonstrate the payoff. For an ad, introduce the product name after viewers see what it does. For an educational reel, land the insight and finish there.
4. **Use voice and type for pace.** Read the setup straight. Use heavy white word-by-word captions with a dark outline in the lower third. Carry one sound or motion across the cut where it strengthens the joke or discovery.

**Edit check.** Pause immediately before and after the cut. Can you name the expected outcome and identify the surprise from those two frames? If the opening gives away the destination, rewrite the hook.

### Write and voice for the surprise

Script the expected outcome and the payoff first. Find a word, shape, cause or movement that can belong to both worlds. Then work backward to a question worth hearing even before the reveal. For a product, let its use supply the punchline. For an educational topic, land on an everyday consequence. A premise that needs a long explanation after the cut needs a clearer visual bridge.

Direct ElevenLabs with straight-faced curiosity. Keep the setup brisk, leave a small breath for the viewer's prediction, and deliver the bridge without a wink in the voice. Let the first real-world image do its work before naming the reveal. Time the hard cut to a specific syllable, sound or motion. The narrator can finish the same sentence across the cut.

### Stage the demonstration and its payoff

Start wide enough to establish where each object sits. In the macro, show one physical change at a time. Carry the object's travel direction, the camera axis, reflections and scale through the setup. A pulse of light, a rotating dial or a settling needle can show the mechanism. Give each cut a reason such as a change in scale, a prediction, or new information.

Specify the outgoing and incoming frames side by side in the edit plan. For example, a round animated gauge fills the frame, one tick from zero. Hard-cut to a real headphone earcup of the same size and position as a commuter presses its button. Let the bus rumble drop with the press. This is an original illustrative treatment for noise cancellation.

Shoot or generate each medium separately, then make the switch on a single frame. In live action, direct the relevant human action: a thumb presses and releases, two hands pull the product apart, or a wrist turns it into the light. Show the result in the next shot. Switch from the clean demonstration sound to specific location or product sound, keeping the VO intelligible. Keep setup captions compact and outlined. A brief spoken phrase may share a caption after the reveal when that keeps the product action clear.

**Reference.** [TOASTED surprise-ad reel](https://www.instagram.com/reel/DgNlXemt9-k/)

## Vox Paper Collage

Use an editorial paper collage to answer a question the viewer can investigate on screen. Good starting material includes a dated photograph, an original diagram, a map, a recorded observation or two comparable documents. Pick one visual detail that changes what the viewer understands. For a short reel, start around 45–65 seconds and adjust to the evidence and brief.

### Write the investigation

1. **Find the opening clue.** Start on something the viewer can inspect immediately. “Follow this bend in the river” gives the eye a job when that bend actually matters. Name the question the clue raises.
2. **Resolve it through evidence.** For each factual beat, record the spoken claim, the source and date where relevant, and exactly what the frame can establish. Distinguish what the source shows from what the narration infers. Narrow any claim that the material cannot support.
3. **Build one recurring visual idea.** Choose a material or motif that belongs to this subject. A timetable can turn into a time comparison. A photograph can supply the silhouette used in the next diagram. Use a stable shape, position or scale so the viewer understands the transformation.
4. **Return to the opening detail.** Show it again after the explanation. The last line should let the viewer interpret something in the image that was puzzling at first.

### Build and move the collage

Use a paper field with a restrained palette drawn from the source or its setting. Combine one dominant artifact, a context layer and a single annotation when needed. Paper grain, cutout edges, shallow shadows and subtle registration differences can establish depth. Choose headline typography that suits the story, a legible label face and one accent color that consistently marks the important detail. Keep the maker's own identity on the reel.

| What the viewer needs | How to direct the frame |
| --- | --- |
| Locate a detail | Show the whole source with its identity, then push into the precise line, landmark or object named. Stop moving and hold while it is read. |
| Compare two things | Align the same landmark, baseline or scale. Reveal the second layer by lifting a mask or sliding a paper edge. Leave both dates, units or categories legible. |
| Follow a relationship | Trace one route or draw one connector from origin to destination. Let the line reach its target on the spoken cue, then settle on the result. |
| Understand a quantity | Build a chart from checked values. Introduce the unit and comparison, then animate the relevant difference. Preserve proportions and baselines. |
| Inspect an excerpt | Highlight the exact words while leaving enough surrounding text to orient the viewer. Put the source and date close to the excerpt. |
| Reinterpret the opening | Pull back to the original composition and retain the annotation that changed its meaning. |

The viewer's eye follows a crop, underline, cutout or reveal. Introduce a live hand only when handling the actual material adds evidence, such as unfolding a map to expose a route across the crease. Keep the paper, highlights and labels still long enough to read. If a camera move and an annotation compete, finish one before starting the other.

### Voice, captions and sound

Direct ElevenLabs as a curious reporter walking one person through a discovery. Let the voice invite inspection, then state the finding plainly. Give names, dates and numbers room to land. Leave a reading beat after the decisive detail. Favor short phrase captions in a clear lane, reserving single-word highlights for the evidence. Keep original source lettering accurate and use a distinct treatment for quotations, labels and subtitles.

Use restrained sound tied to meaningful changes: a light pencil scratch during a trace, a fold on an actual fold, or a little room tone under an archival passage. Give the most important reading moment room to breathe.

### Editorial check

At phone size, can a viewer identify the source, find the marked detail and understand the conclusion on one watch? Check the final graphic against the actual document or data. Illustrative reconstructions should read as illustrations. Keep generated text, synthetic archive and invented numbers out of evidence panels. Carry the source title, date when known, and link into credits or the accompanying source notes. When decisive evidence is unavailable, adjust the script before approval.

**Reference studies.** In Vox’s teaching explainer, schoolroom construction paper fits the subject, and the paper clock becomes a chart of working time. In *Atlas*, mapped transport data gives a geographical claim something the viewer can follow. The color, rhythm and caption choices above are this project's vertical adaptation. [Teaching in the US vs. the rest of the world](https://www.youtube.com/watch?v=wFqQm1541aA) · [Art director Joey Sendaydiego on the paper treatment](https://www.storybench.org/how-vox-uses-animation-to-make-complicated-topics-digestible-for-everyone/) · [Producer Sam Ellis on making the map-led explainer](https://www.storybench.org/how-vox-explained-chinas-belt-and-road-initiative/)

## Clear Professional Writing

Make the writing sound like a person with a clear point, not a template generating emphasis. Preserve the user's meaning, facts, terminology, and recognizable voice.

### Apply the standard

When drafting, apply these checks silently. When reviewing, identify only passages that materially weaken the writing and provide a concrete rewrite for each.

Flag a passage when its underlying claim is understandable but is packaged as rhetoric instead of analysis, especially:

- inflated contrasts such as "not just X, but Y" or "X is not a detail; it is the heart of Y";
- stock transformation claims such as "not only saves time, but transforms how teams work";
- generic rhetorical triads such as "faster, smarter, more intuitive";
- slogan-like fragments or staged cadence used as transitions;
- repeated negative parallelism such as "not X, not Y, just Z";
- canned emotional language or strained metaphors such as "gateway," "heartbeat," or "game changer" when no literal mechanism is explained;
- repeated colons, semicolons, em dashes, or one-line fragments used to manufacture rhythm rather than clarify syntax.

Treat these as diagnostic patterns, not banned constructions. Keep them when they express a real contrast, fit the chosen genre, or are intentionally part of brand or campaign voice.

### Rewrite for substance

Recover the actual claim, then state it in terms of the subject, action, effect, and relevant condition or evidence. Prefer concrete consequences over vague transformation language.

For example:

> The checklist is not just a tracker - it is the gateway to a more reliable release.

becomes:

> The checklist shows which requirements are complete for reliable release tracking.

Use punctuation to show relationships between ideas, not to simulate drama. Combine fragments when they interrupt comprehension, but retain concise labels and fragments where the format genuinely calls for them, such as slide headings, interface labels, or campaign copy.

Do not invent evidence, causal claims, benefits, or specificity that the source does not support. If a grand claim cannot be made concrete from the available material, narrow it or surface the missing support.

### Preserve fit and voice

Adapt the revision to the artifact. A board memo, slide title, onboarding screen, email, and social post should not all sound the same. Keep useful domain language, intentional warmth, humor, and strong phrasing. The goal is clarity with character, not uniformly flat prose.

If the user requests an audit, return the smallest useful set of findings using this shape:

1. Original passage
2. Why it feels formulaic or unclear
3. A direct rewrite

Do not label the user's writing "AI slop." Describe the specific pattern and its effect.
