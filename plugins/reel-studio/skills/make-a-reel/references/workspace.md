# Review a reel in the local workspace

From the project directory set D to the installed scripts directory. Use the same root, creator and series in chat and in the browser. The server starts on a random local port.

```sh
D=.agents/skills/make-a-reel/scripts
python3 "$D/workspace.py" --creator owner --series sketchbook
```

Open the printed link on the same machine. Treat the entire link as private. The browser keeps the session key in this tab and removes it from the address. The session expires after eight hours. Stop it with Control-C. To reopen a saved reel put its ID after the options. For a temporary or rehearsal reel also supply its mode and branch from the host handoff. A fresh server issues a fresh link.

## Work across chat and browser

- Enter an idea and choose the scope. Turn memory off before starting when requested. Add relevant asset notes without uploading files. The host uses [the shared director](reel-loop.md) to select permitted sources, draft the first interpretation and prepare alternatives.
- Give the host the resume command, then use Refresh after a handoff. The page waits for a host. It does not run a background model or spend narration credits. Refresh after a conflict to see the current version.
- Compare directions and open the reasons. Choose, pass, reject all or write your own. The displayed order and recommendation are recorded separately from your response. Use the script and beat fields to revise the selected draft. Save edits before approving. A changed direction needs its own draft from the host.
- Tab moves between controls. Use Enter or Space on a button. In a form, Control or Command plus Enter or S submits that form. Approval requires its own button.
- Use **Compare production tools** after approval to inspect and save [per-shot model instructions](portable-production.md). In the screening room you can rate a portable cut against its story, appearance and pacing. Compare finished versions in Research.
- Review the exact version and any voice or recording settings. A narrated approval can authorise paid production by the host. The host performs production separately. Check each cut in the player. Record the muted review, an audio review for sound modes, and a lesson against the specific movie. Use the cut selector for an earlier version.
- After the first reading, [Research](creative-research.md) compares story proposals, visual characteristics and the range of offers and choices over time. Optional reflections on the reel ask about recognition, surprise and freedom to choose. Save or skip any question.
- Memory shows the ranking with and without explicit preferences. Inspect evidence before a short trial. Retire a trial or remove a saved response when appropriate. Switching off starts a separate project and invalidates earlier sessions. Existing production records remain in their original project.
- Save desired files outside a temporary branch before cancelling it. Cancellation removes that temporary branch. A pending voice reservation can survive cancellation and must be [reconciled](takes.md) before a retry. Closing the tab alone leaves saved work on disk. Keep private roots outside shared folders.

## Keep research separate

The Studies tab explains the separate invitation. Never share a creator session with a participant. Run the [study server](study-session.md) under its own private root. The [longitudinal protocol](research-protocol.md) requires consent and host-managed assignments.
