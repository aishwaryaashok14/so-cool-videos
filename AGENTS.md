# Working on So Cool Videos

Reel Studio helps creators make short films and investigate how working with an agent changes their taste over time. Use [Make a Reel](plugins/reel-studio/skills/make-a-reel/SKILL.md) for story briefs, editing, production, creative memory and research. A sentence is enough to start. The agent does the editorial work and explains its recommendation. The creator can reject every option, supply a new idea or change direction.

Protect that freedom throughout the edit. Give the current brief a first reading before recall. Treat a correction as evidence about its context. A familiar choice can be deliberate, and a surprising option still has to serve the story. Keep the approved creative decisions independent of the production tool. Follow the creator’s current instructions, including any limits on history, voice, sound or production.

## Use the shared project

Start each project with the [director](plugins/reel-studio/skills/make-a-reel/references/reel-loop.md). Choose the creator, series, reel and storage mode before reading memory. Reuse the version and branch from the latest response. Freeze a current reading first. The [browser](plugins/reel-studio/skills/make-a-reel/references/workspace.md) and chat share these actions. Record only what the creator actually saw and the label they saw. A draft waiting for a host is still pending.

Use [material selections](plugins/reel-studio/skills/make-a-reel/references/footage-led.md), [supported production paths](plugins/reel-studio/skills/make-a-reel/references/capabilities.md) and [narration reservations](plugins/reel-studio/skills/make-a-reel/references/takes.md). Never authorize a purchase from a route selection. Preserve an explicit voice rejection. Reconcile unresolved requests before another purchase. Bind reviews and later corrections to the specific movie digest and cut.

Keep [hypotheses and opt-in trials](plugins/reel-studio/skills/make-a-reel/references/learning.md) reversible. Inspect [visible differences](plugins/reel-studio/skills/make-a-reel/references/divergence.md). Separate [label influence](plugins/reel-studio/skills/make-a-reel/references/study-session.md) from [later unaided work](plugins/reel-studio/skills/make-a-reel/references/research-protocol.md). Use synthetic records only for testing and preserve unknowns.

Use [creative research](plugins/reel-studio/skills/make-a-reel/references/creative-research.md) to prepare the current reading packet before recall. Save exact first copy when in scope. Distinguish a changed proposal from the original moving in the order. Compare offers and choices separately. Treat optional ratings and visual measurements as observations. Never infer causal influence from a dashboard or mix synthetic records with the pilot.

## Direct the story

1. Use [directing](plugins/reel-studio/skills/make-a-reel/references/directing.md) to establish audience, intent, constraints and a concrete change the viewer can see. Inspect available material, check factual claims and label planned shots. Honor a named treatment.
2. For an open brief with three viable directions, use [creative exploration](plugins/reel-studio/skills/make-a-reel/references/exploration.md). Draft the contextual route from the current brief before inspecting preference history. Then develop a familiar direction and one that challenges an assumption. Compare structure, viewpoint, payoff and actual actions. Fall back to an ordinary board when fewer directions work.
3. Follow [the studio workflow](plugins/reel-studio/skills/make-a-reel/references/studio.md) before ranking. Check preferences, their evidence and exceptions, including how the order changes without preference adjustments. An explicit choice wins. For a regular draft, show a recommendation, why it fits, a visual comparison when useful, exact copy, runtime and beats. A requested blind study follows the separate procedure below.
4. Read the reference for each selected treatment and the [writing standard](plugins/reel-studio/skills/make-a-reel/references/clear-professional-writing.md). The [Instagram library](plugins/reel-studio/skills/make-a-reel/references/instagram-explainer-styles.md) includes eight sourced formats. The project also supports footage-led documentary, Paper Desk, Plot Twist and Vox Paper Collage.

For a model change, use [portable production](plugins/reel-studio/skills/make-a-reel/references/portable-production.md). Encode hard visual rules before approval. Use the same specification across adapters. Keep the full file private. Never infer upload or spending permission from a handoff. Recheck returned material digests and review model fidelity separately from creative preferences.

## Produce the approved version

Wait for approval of the exact script or silent beat sheet before production. Use already approved material as supplied. Approval covers narration, animation, captions, mixing and export. Return changed spoken wording for approval. Keep performance notes separate from spoken text. Use ElevenLabs for new narration unless the creator specifies another source. Respect supplied audio, silent and voice-free modes.

For Paper Desk, specify the prop, point of contact, action and cue word. Keep the wrist, cuff and sleeve connected to the frame edge through every reach. For Plot Twist, plan the reveal and hard cut. For Vox Paper Collage, show the evidence behind the explanation. Review the recording, pacing, synced captions, source ranges and final vertical export with sound and muted. Record the review and a scoped lesson. The [bread production notes](productions/why-bread-rises/README.md) show the full process. Use a new directory for a different production.

## Protect memory and run studies

- For [Taste Lab](plugins/reel-studio/skills/make-a-reel/references/taste-lab.md), compare two silent renders of the same scene. Verify the unchanged frames, keep the answer key private and save the blind choice separately from any response after the reveal.
- Keep one private root per workspace and separate creator and series identities. Record the context, alternatives actually considered, options offered and explicit creator responses separately from production approval. Keep individual edits local unless a broader preference is supported. Preserve the difference between creator instructions and agent inferences.
- Use `taste` only for a requested export. Review rule values before sharing. A supplied `--taste` file applies to the current command. Use `pilot` to review the first ten new reels across the selected creator’s series. Rehearse in an isolated root so tests stay out of that count.
- For [Whose Taste?](plugins/reel-studio/skills/make-a-reel/references/exploration.md#run-whose-taste), withhold the recommendation until the blind choice. Keep responses separate from ordinary approval and preference records. Benchmark exact tasks, show denominators and keep independent reviewer guesses separate from self-ratings. A ranking change alone cannot establish influence or creative growth.
- Keep private footage, credentials, profiles, generated studies with private material, participant exports and answer keys out of Git. Use `.reel-studio/` for private records and `build/` for disposable examples.

## Maintain the project

Edit the canonical source in `plugins/reel-studio/skills/make-a-reel/`. After guide changes run `python3 build_guide.py`. Run `python3 -m unittest discover -s tests -v` and check the [forward briefs](tests/briefs.md) when changing editorial behavior. Verify standalone installation in a temporary project. Refresh a local installation with `python3 install_skill.py --project . --upgrade` when needed. The [README](README.md) covers installation, examples, study commands and finished reels.
