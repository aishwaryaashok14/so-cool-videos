# Check what this installation can produce

From the project directory, run the report for all treatments or use a guide name without its `.md` extension.

```sh
scripts=.agents/skills/make-a-reel/scripts
python3 "$scripts/doctor.py"
python3 "$scripts/doctor.py" --treatment 3d-cutaway
```

For a user installation, set `scripts="$HOME/.agents/skills/make-a-reel/scripts"`. A successful command prints JSON even when some operations are unavailable. It runs local tool queries only. It opens no project, sends no text, prints no credential values and makes no purchase.

- **Drafts** need a host agent for creative decisions. Python 3.10+ runs the local board and history tools. Without them, keep the draft in chat. Mark unfilmed shots as planned.
- **Production** needs POSIX file locking for jobs, FFmpeg with the `libx264` encoder and ffprobe for verification. Use a current FFmpeg build with `aac` for any sound track. If a tool is missing or limited, put the complete build on `PATH` and recheck. Keep the approved sound mode while resolving the issue.
- **New narration** depends on a permitted voice and provider access. The status `configured_unverified` means the environment contains a nonblank `ELEVENLABS_API_KEY`. Jobs use the approved `locks.voice_id` and `locks.model`. The optional `ELEVENLABS_VOICE_ID` default belongs to the standalone helper. The report checks its presence separately. Access, quota, voice identity and live synthesis remain untested. Keep approved copy ready if the connection is missing. Reconcile an uncertain request before retrying. Silent, voice-free and supplied edits need no synthesis account.

## Video model handoffs

[Portable production](portable-production.md) prepares offline instructions for Runway Gen-4.5, Veo 3.1, a manual tool and the two local production paths. External access and generation are separate.

## Choose a feasible treatment

The host writes the direction and shot plan. A board shows planned actions or stills extracted from permitted clips. The render column describes what the installed code can do **after approval**, once the host supplies a scene. A successful prerequisite check covers basic local tools for a silent export. Check AAC separately for sound. It cannot verify source permissions, timing, a finished movie or playback.

| Treatment | Direction | Preview | Installed render | Required assets | Last verified example |
| --- | --- | --- | --- | --- | --- |
| [Footage-led documentary](footage-led.md) | Follow an observed change | Board and source frames | Footage edit | Permitted clips and selected intervals | Two-colour cut with crop, fade and sound checks, 2026-12-05 |
| [Paper Desk](paper-desk.md) | Stage a hand moving a prop | Board or existing frames | Bespoke tabletop animation | Mat, props and connected hand poses | Why Bread Rises, bespoke MP4 streams checked 2026-12-05 |
| [Plot Twist](plot-twist.md) | Set up an expectation and cut to the reveal | Board or existing frames | Bespoke 3D setup | Models, camera move and payoff shot | No verified render |
| [Vox Paper Collage](vox-paper-collage.md) | Reveal evidence through a crop | Board or existing frames | Bespoke collage | Cleared sources, cutouts and annotations | No verified render |
| [Hand-drawn explainer](hand-drawn-explainer.md) | Reveal the next mark | Board or existing frames | Wordless shapes, no live pen simulation | Timed paths, shapes and poses | A little rain, two endings checked 2026-12-05 |
| [Object demonstration](object-demonstration.md) | Compare before and after | Board and source frames | Footage edit | Filmed action and result | No verified treatment example |
| [Green-screen commentary](green-screen-commentary.md) | Point to a source detail | Board or existing frames | Bespoke keying and compositing | Presenter plate and cleared backdrop | No verified render |
| [Map explainer](map-explainer.md) | Trace a route or boundary | Board or existing frames | Bespoke cartography | Verified geography, scale and labels | No verified render |
| [Two-character skit](two-character-skit.md) | Cut between opposing goals | Board and source frames | Footage edit, no split screen | Role coverage and a timed dialogue mix for speech | No verified treatment example |
| [Screen-recorded walkthrough](screen-recorded-walkthrough.md) | Show an action and its result | Board and source frames | Footage edit | Redacted screen capture with readable UI | No verified treatment example |
| [Animated diagram](animated-diagram.md) | Show a change of state | Board or existing frames | Wordless shapes | Timed layers, paths and keyframes | Eclipse, motion and hold checked 2026-12-05 |
| [3D cutaway](3d-cutaway.md) | Expose internal contact or clearance | Board or existing frames | Bespoke modelling and rendering | Verified model and section view | No verified render |

**Footage edit** uses the [footage compositor](production.md) at 540 × 960 and 24 fps. It drops camera audio. Supply approved audio separately, with word times for speech. **Wordless shapes** animate a silent 720 × 1280 scene at 24 fps with polygons, ovals and strokes. There is no text, sound or imported artwork in this scene format.

**Bespoke** means the specialty render is unsupported here. Keep the requested treatment in the board, identify the missing shot and arrange separate production. Permitted finished clips can then enter the footage edit. Offer an adaptation if the shot is unavailable.

The dated checks cover automated media tests for synthetic footage, the two flower endings and the eclipse. The narration fixture uses recorded-format timing data and a synthetic tone. The bread film is a separate repository production with H.264 video and AAC audio. These checks establish neither live voice access nor a completed human review. The report runs without any of those example files.
