# Run a voluntary two-pass comparison

Use this procedure only for a requested study. It measures whether more people switch to a particular story after seeing the agent’s suggestion. It cannot show whether participants became more alike or what they would create unaided.

## Prepare a private task

Use a separate study folder and a pseudonym for each person. Keep the board, invitation links, database and exports private. Give participants access only to the participant page. Someone who can open the host’s files can read the answer key.

Use a reviewed, unchosen [three-direction board](exploration.md#generate-three-interpretations). Put the actual recommendation first. Check that all three choices are feasible. Remove hints about authorship, preference or ranking from the brief, openings, visible actions and footage. The host should withhold commentary until both choices are saved.

From the repository root, rehearse with the fictional rain board.

```sh
study=plugins/reel-studio/skills/make-a-reel/scripts/study_session.py
root=$(mktemp -d)
python3 "$study" --root "$root" serve examples/rain-study.json --participant P01
```

For an installed copy set `study=.agents/skills/make-a-reel/scripts/study_session.py` and supply your own board path. For real research choose a persistent private root. A second root starts an independent dataset. Never include rehearsals in a real study.

Open the printed link on the same computer. Treat the whole link as a password. The server listens only on IPv4 loopback and accepts one invitation. Stop it with Control-C. To resume, run the same command with the same root, board and code, then open the newly printed link. A fixed `--port` also lets the previous link work after restart.

## What the participant sees

Before consent the host stores the frozen task and a separate answer key. The participant page explains consent, saved data, optional ratings, resumption and deletion. It writes no participant row until the person agrees. Declining requires only closing the page.

Consent records the pseudonym and a randomized order with opaque labels. The first submission locks the choice and assigns reveal or control with equal probability in a single transaction. Both see the same options in the same order again. Only the reveal group sees the suggestion. Both can select an idea outside the set on either pass. The final choice can include optional ratings of story quality and personal recognition from 1 to 5. An unmade alternative receives no ratings.

Refreshing restores the last saved step. Closing a tab preserves submissions and loses unsent edits. The page permits withdrawal after consent, including after completion. Withdrawal deletes the task’s local contribution and retains a one-way token fingerprint to prevent repeat enrollment. The host can remove a participant across all tasks in this root.

```sh
python3 "$study" --root "$root" withdraw --participant P01
```

Remove the person from any earlier exports and managed backups separately. Regenerate reports after withdrawal. Never use a trial response as a preference, an approval or a production pilot entry.

## Compare motion separately

For authorized footage, add `--motion --permitted-media DIR` to the serve command. This designates the directory of permitted inputs. Confirm rights for every file first. Each beat needs a local MP4, MOV or M4V `clip` under that directory, with optional `at` and `duration` in seconds. Relative paths start at the permitted directory. The defaults are zero and two seconds. FFmpeg and FFprobe must be available.

The host builds three silent H.264 previews of exactly equal duration. Watch each to verify its framing, action and lack of identifying cues. The server freezes the rendered bytes. Within a root, each exact brief has one frozen set and recommendation per mode. Changed stimuli or a changed recommendation for that brief are rejected. Keep the source board and clips unchanged for resumption. Use a new study root to run a revised protocol.

## Read the results

```sh
python3 "$study" --root "$root" report
python3 "$study" --root "$root" export "$root/private-trials.json"
```

Read each frozen task separately. For each arm, divide switches to the recommendation by completed trials that initially chose something else, including outside choices. The difference is the reveal rate minus the control rate. A missing denominator gives a null rate and a null difference. An empty study has no task estimates. Inspect consent counts, missing first and second responses, outside choices and rating counts before interpreting a difference. A person’s switch alone cannot establish why they changed their mind.

The optional export creates a new private JSON file with coded choices, the private recommendation identifier, order, arm, pseudonym and ratings. Stimuli, access tokens and production history are omitted. The live study uses `whose-taste/2`. Keep [legacy offline comparisons](exploration.md#run-whose-taste) and their `whose-taste/1` benchmark separate. The offline HTML embeds its key and offers limited blinding.
