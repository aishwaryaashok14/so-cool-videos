# Make a reel from any topic

Use a topic as the brief. Carry forward the user's audience, language, runtime, references, footage and delivery format. This workflow has one script approval before production. It also supports requests limited to a script, storyboard or shot prompts.

## Choose one style

| Style | Choose it when | Production notes |
| --- | --- | --- |
| Paper Desk · tabletop paper collage | An arrangement of physical pieces can make one idea understandable. Use it for a preference moving between chats, a sequence or a comparison. | [Paper Desk](#paper-desk) |
| Plot Twist · 3D demo with a surprise reveal | An honest, interesting setup creates an expectation and one hard cut can overturn it. Use it for a product, event or everyday consequence. | [Plot Twist](#plot-twist) |
| Vox Paper Collage · editorial documentary collage | A visual clue, source, contrast or dataset can carry a short investigation. Use it when the viewer should see how we know something. | [Vox Paper Collage](#vox-paper-collage) |
| Instagram explainer formats | Choose a hand-drawn explainer, object demonstration, green-screen commentary, map explainer, two-character skit, screen-recorded walkthrough, animated diagram or 3D cutaway. | [Style selector, original Reels and production cards](#instagram-explainer-style-library) |

Honor a named format or a recognizable reference. Hunter Has Ideas selects Paper Desk, TOASTED selects Plot Twist, and a Vox-style paper investigation selects Vox Paper Collage. Resolve other creator references through the linked examples. If the creator uses several formats, match the referenced post or describe the treatment you inferred. Carry the choice forward through revisions.

For a topic alone, use the [Instagram style selector](#instagram-explainer-style-library) alongside the three project treatments. Pick the format whose visible action best answers the question using the materials available. Drawing a relationship, moving paper pieces and demonstrating the actual object are different choices. Give one sentence explaining the choice. If equally suitable, prefer Paper Desk. For a named format with a missing asset, draft the requested treatment, identify the asset and offer a feasible adaptation. Use original graphics, scripts and performances.

Read the selected production card before writing. If the user asks to browse styles, show relevant original Reels, what to look for and what footage each needs. Use the dated research notes for performance claims. A request to browse or draft does not start production.

## Write for the ear and the picture

Write the one thought the viewer should leave with. Choose a concrete opening that can be seen and spoken in the first second. Use a real detail from the brief, or make a hypothetical example clear. For factual topics, verify the central claim and any names, numbers or cause-and-effect statement that drives the story. Where a claim depends on visible evidence, identify that evidence during the draft.

Write in the user's voice when a sample is supplied. Prefer spoken, specific language and one new thought per beat. Give the narration and the picture different jobs: the picture can show where the slip goes, while the voice explains why it will matter next Friday. Cut a line if the story reads just as well without it. Finish by answering the opening question or resolving the visual setup. Add a call to action when the brief calls for one.

Read the draft through at the intended pace. Listen for a mouthful, an unexplained term, a repeated point or a generic hook that could introduce any topic. Budget time for actions, comprehension and silence. Estimate the runtime from an aloud read of the actual word count at the intended pace; a visual reveal or document can take longer than its spoken line. Shorten an overfull draft before approval.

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

## Instagram explainer style library

Choose a format by what the viewer needs to see. Each card pairs published Instagram examples with directions for making an original reel on another subject. Watch links open the creator’s post. The production directions and sample briefs are editorial adaptations.

| If the viewer needs to… | Choose | What you need |
| --- | --- | --- |
| Follow a relationship as somebody draws it | [Hand-drawn explainer](#hand-drawn-explainer) | A drawable relationship and a sheet or canvas |
| Notice a detail in an object they already know | [Object demonstration](#object-demonstration) | The object and a visible test or comparison |
| Read a revealing detail in a source with a host | [Green-screen commentary](#green-screen-commentary) | A legible source and a presenter layer |
| See how two places, boundaries or routes relate | [Map explainer](#map-explainer) | A sourced base map and a spatial question |
| Understand a rule by seeing two people act on it | [Two-character skit](#two-character-skit) | Two roles with different information or incentives |
| Repeat a task in an app | [Screen-recorded walkthrough](#screen-recorded-walkthrough) | Access to the actual interface or supplied capture |
| Trace a process that happens out of sight | [Animated diagram](#animated-diagram) | A verified sequence and a visual key |
| See which part moves inside a physical object | [3D cutaway](#3d-cutaway) | A reliable reference for geometry and motion |

### What the research supports

Reviewed 30 November 2026. In Aubrium’s sample of 51,000+ viral Reels from accounts with 1,000–100,000 followers, skits rose from 7.3% in the preceding 180 days to 10.7% during 12 September–10 November. Tutorials were the largest format at 19.9%, down from 23%. Those figures cover viral Reels across subjects. They establish a direction for skits as a family and prevalence for tutorials as a family. The individual cards document repeated use and reception among explainer creators. A platform-wide ranking of explainer styles remains unverified. [November sample and method](https://aubrium.com/blog/instagram-trends)

The counts below belong to the named posts or series. Read them as snapshots from creators and public trackers. Views can include replays, and sources that pick breakout posts favor successes. Instagram restricted direct playback during this review. The examples were identified through creator accounts of their work, published post descriptions, frame studies and linked originals. Where a source supplies frames or excerpts, its link is included. No engagement figure is assumed for a post without a count.

### Hand-drawn explainer

**Watch.** Natalie Fratto starts her Crusoe case study on camera, then draws the energy problem and the company’s response. Viral Hooks lists 981.7K views for the 25 August Reel. Marcelina uses hand-drawn charts in a news roundup, which the same tracker lists at 114.4K views. [Crusoe Reel](https://www.instagram.com/p/Dcd0nZkCnAa) · [News roundup Reel](https://www.instagram.com/p/DZBk8FSteZG) · [Crusoe breakdown](https://viralhooks.org/database/42783-hand-drawn-business-case-study/) · [Roundup breakdown](https://viralhooks.org/database/37583-hand-drawn-data-viz-news-roundup/) · [Fratto on how she draws the series](https://www.linkedin.com/posts/nataliefratto_i-gained-155k-instagram-followers-in-the-activity-7477414448287084544-CIhO)

**Build it.** Compose the finished drawing first so the last label fits. Lock the camera above the paper or record pen strokes on a tablet. Start with one entity. Draw the second as it enters the explanation, then add the arrow, crossing or missing link that changes the meaning. Speed up repetitive lettering and play the decisive stroke at reading speed. Return to the whole drawing.

**Check the cut.** Keep the pen tip in view at contact, place captions off the working area and hold the finished diagram. With sound off, a viewer should be able to point to the relationship that changed. A digital stroke reveal works for a faceless version.

**Try it.** “Draw how an agent retrieves one saved preference when a new conversation starts.” The hand can trace the path from the new question to the stored note and back.

### Object demonstration

**Watch.** Thoughtfully Designed asks viewers to inspect a gym weight stack. Scrptly recorded 1.9M views and found a similar invitation to look in five of the account’s six selected Reels. Craighill demonstrates how a conventional pen clip bends, then handles a wire-gate alternative. Viral Hooks lists 7.8M views for that Reel. [Weight-stack Reel](https://www.instagram.com/reel/DbxiVAcJWIY/) · [Pen-clip Reel](https://www.instagram.com/p/DU4ELyXkoV5) · [Six-Reel study](https://scrptly.io/learn/thoughtfully-designed-instagram-reels) · [Pen-clip breakdown](https://viralhooks.org/database/19406-explains-engineering-behind-pen-clips/)

**Build it.** Frame enough of the object for recognition. Move close to the one detail the audience should inspect. Ask for a prediction, give the eye a moment to look, then perform the test under the same light and at the same scale. End on the visible consequence. Keep tactile sound if it helps locate the action.

**Check the cut.** The before and after must be comparable. Keep the moment of contact in frame, especially when it confirms the claim. For a silent version, use the object, a brief question and a held reveal. An actual test needs real footage or a verified demonstration supplied by the user.

**Try it.** “Show why lettering on a lino block looks backwards.” Show the block, align the paper and pull one print in an unbroken shot. Hold the block beside its impression.

### Green-screen commentary

**Watch.** Astro Alexandra talks over a James Webb telescope image and points out features against comparison images. Learning Nik uses a tiger photograph and visual comparisons to explain what prey can see. EditorOP’s 25 October snapshot lists 2.7M and 2.1M views respectively. Its selected sample contained 14 Instagram green screens. [Webb image Reel](https://www.instagram.com/reel/Dd4uJwZR28C/) · [Tiger Reel](https://www.instagram.com/reel/DeT1q6goGef/) · [Post-level figures and method](https://editorop.com/blog/green-screen-reels)

**Build it.** Open with the source already readable. Place the presenter on the emptier side and line up their gaze or pointing hand with one feature. Enlarge that feature on the sentence that interprets it. Change the background when the evidence changes. Return to the original image so the viewer can find the feature unaided.

**Check the cut.** Check the placement of the presenter, captions and Instagram controls against the feature. Preserve the source’s date, labels and context. Use supplied host footage or an original presenter treatment that the brief permits. For a faceless brief with a central document, use the source-led collage route.

**Try it.** “Use this old theatre programme to explain how to read the evening’s concert lineup.” Start with the full programme, then point to the specific line that answers the question.

### Map explainer

**Watch.** Matt Forrest layers geography over an ancient US coastline. Psychopoly follows Karl Bushby’s walk with a route map and archive images. EditorOP’s 25 October snapshot lists 3.1M and 5.2M views respectively. Both pair a presenter with the map. [Coastline Reel](https://www.instagram.com/reel/Dd70KOytDrx/) · [Walking-route Reel](https://www.instagram.com/reel/DeKt8F4y_AS/) · [Post breakdowns and counts](https://editorop.com/blog/documentary-style-reels)

**Build it.** Write the geographic question first. Open wide enough to locate a familiar landmark. Keep it visible as a route draws, a boundary appears or two dated layers align. At the decisive point, pause the map and label the relationship. End on a view that lets the viewer recover the route or see both layers together. A narrator or a small presenter panel can guide the eye.

**Check the cut.** Verify place names, dates, route geometry and attribution. Align historical layers to common landmarks and show uncertainty when the evidence calls for it. If a strip diagram compresses distance, label it schematic. Keep map labels legible without audio.

**Try it.** “Turn my George Town walk itinerary into a map Reel. Show where the route doubles back.” Trace the supplied stops and highlight the repeated stretch only if the itinerary contains one.

### Two-character skit

**Watch.** Jack Corbett plays a new CEO and the person explaining his pay in an NPR/Planet Money Reel. Viral Hooks lists 2.5M views. Chris Kohler plays two office workers discussing a business decline, and a character’s own habit makes the point. The skit family also has a measured upward trend in the November sample above. [NPR Reel](https://www.instagram.com/p/DYxXS31gzBB) · [Kohler Reel](https://www.instagram.com/reel/DfGoRHrA0cI/) · [NPR breakdown](https://viralhooks.org/database/30431-skit-explains-ceo-pay-loophole/) · [Kohler scene breakdown](https://shorti.ai/en/v/instagram_DfGoRHrA0cI)

**Build it.** Give each role a reason to speak. Start on a request, refusal or choice. Let one person act on a plausible assumption, let the other introduce the missing rule, and replay the decision with the consequence visible. Film both angles with fixed opposing eyelines. A prop, position or wardrobe cue should identify each speaker before the captions do.

**Check the cut.** Name the speaker on every line of the approval script. Time cuts to a decision or reaction. Use the user’s performers, original characters or two clearly distinct illustrated roles. For a silent version, use short dialogue cards and let the final action answer the question.

**Try it.** “Explain an ambiguous product requirement as a PM and an engineer trying to decide whether a feature is done.” Let the second character try a concrete case that the first forgot to specify.

### Screen-recorded walkthrough

**Watch.** Nolan Perkins builds a supermarket aisle from flat components inside Figma. The detailed post record lists 1.1M views for the 18 November Reel and identifies it as a Figma partnership. Miss Excel demonstrates email colour-coding over a screen recording. EditorOP recorded 941.8K views on 25 October. [Figma Reel](https://www.instagram.com/p/Df4yslKt88d) · [Miss Excel Reel](https://www.instagram.com/reel/DeNdoFsCyl1/) · [Figma breakdown](https://viralhooks.org/database/51471-figma-3d-supermarket-aisle-tutorial/) · [Miss Excel breakdown](https://editorop.com/blog/green-screen-reels)

**Build it.** Show the finished result, reset to the starting state and record the shortest reproducible path. Keep the pointer still while introducing a control. Click once, show the interface response, then move on. Crop into the active area for a small menu and pull back when position matters. Match button labels to the recorded software version.

**Check the cut.** Try reproducing the result from the edit. Keep the input, the control and its resulting state visible. A face overlay is optional. Without voice, caption the action with the actual control name. If the interface is unavailable, draft the capture list and identify the missing footage before production.

**Try it.** “Show how editing one component updates all its instances in my design file.” Show the original instances together, change the component once, then return to those same instances.

### Animated diagram

**Watch.** Hugues at @speedy_devv explains how a touchscreen works in a full-screen animation. He reported 12,265,011 views in his 21 October Instagram API snapshot. A second Reel uses the treatment for a phone keyboard. Gauss.Watt uses animated diagrams for mathematics and reported 290K+ views for its imaginary-number Reel by 23 November. [Touchscreen Reel](https://www.instagram.com/reel/DeW3kuNM2v5/) · [Keyboard Reel](https://www.instagram.com/reel/DeZ-ddqMWFE/) · [Creator’s figures and frames](https://getkeyframes.com/blogs/guides/43-million-views-in-30-days) · [Gauss.Watt’s three playable excerpts](https://claudiasolutions.com/videos)

**Build it.** Assign each entity a stable shape and a short label. Open on the familiar outcome. Rewind to the starting condition, send one input through the system and animate only the element that changes at each beat. Reveal the result in the same visual vocabulary. Record the voice before setting holds, or use a short state label for each silent beat.

**Check the cut.** A viewer should be able to follow one entity across every transition. Label arrows with the action they represent, distinguish a causal step from a comparison, and verify all quantities. Use original graphics and a legend that survives the phone crop.

**Try it.** “Animate what happens when two people try to book the last seat.” Keep the same seat icon on screen and illustrate the verified booking rule in the chosen system.

### 3D cutaway

**Watch.** See Through Works uses a transparent model to explain a tape measure’s loose hook. PostReadyGo shows frames and reports 37.8M views as of 12 November. A related engineering Reel by @desmontandoomundo reveals a wall and the surrounding soil in 3D. Its frame study recorded 16.78M plays on 7 November. [Wall Reel](https://www.instagram.com/reel/DfK3j32JpGS/) · [Tape-measure frames and count](https://www.postreadygo.com/playbooks/claude-everyday-object-3d-explainers) · [Wall frame study](https://aivideoeditingflows.com/faceless-theme-pages/profiles/desmontandoomundo/)

**Build it.** Establish the whole object in its normal orientation. Choose a section plane that exposes the relevant contact point. Make the housing transparent or remove one face, retain a fixed landmark, and run one complete motion cycle. Restore the exterior and show what the viewer would see in daily use. Use lighting, a restrained colour cue and a brief hold to make the moving part easy to follow.

**Check the cut.** Verify the geometry, direction and travel against a diagram or a working example. Never let a part clip through another in the decisive frame. The mechanism itself supplies the payoff. Use the project’s Plot Twist route when the user explicitly wants a separate surprise ending.

**Try it.** “Show what keeps a retractable pen extended after the thumb comes off the button.” Use the reference for that exact pen mechanism and hold the engagement point.

### Trying the same topic in different styles

A request can name a style and a topic in either order. “Why does lettering reverse in a lino print?” can open on a real block and its impression in an **object demonstration**. In a **hand-drawn explainer**, trace an asymmetric letter and mark where its left edge lands after the transfer. In an **animated diagram**, assign a dot to one corner and keep that dot visible as the surfaces meet and separate. Each route answers the same question through a different visible action.

When updating this library, add a format only when there are traceable Instagram examples, evidence of repeated explainer use and a documented reception signal. Record the post, metric, source and observation date when available. Use “rising” only when a source compares periods. Keep the project’s three earlier treatments available by name alongside these researched formats.
