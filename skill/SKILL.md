---
name: camsketch
description: Generate a programmatic camera-motion reference video (mp4) that AI image-to-video models (Seedance / Kling / Runway / Pika) can accept as `video_urls` guidance. Use this skill whenever the user wants precise camera control in an AI-generated video — dolly, orbit, crane, arc, vertigo/dolly-zoom, handheld follow, or any complex compound move — because text prompts alone cannot reliably force the model to execute a specific camera trajectory. Also use this skill for previz, storyboarding a shot's camera path, or when building a brand film / music video / short with multiple designed shots. Trigger even when the user says "make this shot cinematic" or "give it a Sorrentino / Nolan / Kubrick feel" — those all imply precise camera choreography that text can't specify.
---

# camsketch

Programmatic camera reference videos for AI video generation — Blender-free.

## What this skill does

Turn a **camera-move name + duration** into a rendered `.mp4` showing a 3D humanoid mannequin walking or standing while the camera performs a specified trajectory (dolly, orbit, crane, arc, vertigo zoom, handheld follow, etc.).

The output mp4 is meant to be passed as `video_urls` (or the equivalent parameter) alongside a keyframe image to an AI image-to-video model. The model reads the reference video as a **motion trajectory to follow**, giving precise camera control that text prompts cannot reliably produce.

## When to use this skill

Use camsketch **whenever any of these are true**:

1. The user asks for a specific camera move (dolly-in, orbit, crane, tracking shot, "camera pulls back", "camera arcs around", etc.) in a generated video.
2. The user wants a Bulgari / Sorrentino / Nolan / Kubrick / Wong Kar-wai style shot — those directors have signature camera work that requires precise trajectories.
3. The user is building a multi-shot brand film / music video and needs consistent camera language across shots.
4. Previous AI-video attempts have failed to execute the camera move described in the prompt.
5. The user mentions Seedance `video_urls`, Kling `motion reference`, Runway `Motion Brush`, or asks how to control camera in an i2v model.
6. The user wants storyboard / previz output before committing to a full generation.

**Do not** use this skill for:
- Simple static shots or hero-loop ambient clips (no camera motion needed).
- Text-to-video models that don't accept video references (they can't use the output).

## How to invoke camsketch

camsketch is a Python CLI installed at `~/Downloads/code/camsketch/`. Two ways to invoke:

### CLI

```bash
cd ~/Downloads/code/camsketch
python -m camsketch.cli render \
    --move crane_arc \
    --duration 6 \
    --fps 30 \
    --width 1280 \
    --height 720 \
    --out /tmp/crane_arc.mp4
```

or if the package is pip-installed:

```bash
camsketch render --move crane_arc --duration 6 --out /tmp/crane_arc.mp4
```

To list all available moves:

```bash
camsketch list
```

### Python API

```python
from camsketch import render_camera_ref

render_camera_ref(
    move="crane_arc",
    duration_sec=6.0,
    fov=35.0,
    fps=30,
    out_path="/tmp/crane_arc.mp4",
)
```

## The 12 built-in camera moves

Pick the move that matches the user's intent. If a move name doesn't exist, extend the library — see the "Adding new moves" section below.

| Move | Best for | What it does |
|---|---|---|
| `slow_dolly_in` | Reveal / intimacy / focus | Camera pushes toward subject; subject grows in frame; background compresses |
| `slow_dolly_out` | Departure / desolation | Camera retreats from subject; subject shrinks; environment expands |
| `reverse_dolly` | Bulgari / editorial walk | Subject walks forward toward camera while camera slightly retreats — subject stays in frame center, environment scrolls past |
| `orbit_left_20deg` | Introspective side reveal | Camera arcs 20° to the left around subject |
| `orbit_right_20deg` | Introspective side reveal | Camera arcs 20° to the right around subject |
| `crane_up` | Grand reveal / spirituality | Camera rises vertically, tilting down as it climbs |
| `crane_arc` | Sorrentino / brand hero shot | 180° camera arc around subject WHILE rising + pushing in on the last 40%. Compound move — impossible to convey in text. Subject also slowly turns to face the camera's arrival |
| `arc_around` | Product-showcase orbit | Camera arcs 60° around subject while slightly rising |
| `handheld_follow` | Documentary / gritty realism | Slow forward push with subtle wobble (x/y micro-shake) |
| `parallax_pan_lr` | Motion + depth | Camera slides horizontally left → right past a fixed subject |
| `tilt_up` | Reveal above / awe | Camera stays put, tilts upward — reveals what's above subject |
| `vertigo_zoom` | Anxiety / falling / world-opening (Hitchcock) | Dolly forward + FOV widens simultaneously. Subject stays same size in frame; background "explodes" outward |

**Common defaults**: `duration=5s`, `fps=30`, `fov=35°`, `width=1280`, `height=720`. Override any as needed.

## Integration patterns

After rendering the camsketch output, **upload it to a publicly accessible URL** (S3, R2, Cloudflare, etc.) — video reference APIs need a resolvable HTTP URL. Then pass both the keyframe and the ref video to the i2v model.

### Seedance 2.0 (via apib.ai)

```python
import requests

resp = requests.post(
    "https://api.apib.ai/v1/videos/generations",
    headers={"Authorization": f"Bearer {APIMART_KEY}"},
    json={
        "model": "doubao-seedance-2.0",   # standard — fast variant may ignore video_urls
        "prompt": "6s cinematic. 参考@视频1的完整运镜.",
        "image_urls": ["https://.../keyframe.jpg"],
        "video_urls": ["https://.../camsketch_output.mp4"],
        "size": "16:9",
        "resolution": "720p",
        "duration": 6,
    },
)
```

**Critical**: use `doubao-seedance-2.0` (standard), not `doubao-seedance-2.0-fast`. Empirically fast-variant partially ignores `video_urls`.

In the prompt, reference the ref video explicitly with `@视频1` so the model knows to follow it.

### Kling / Runway

Both accept a motion reference video alongside a start frame. Consult their current API docs — the parameter names differ, but the pattern is identical:
- `image_urls` (or `start_frame`) = keyframe photo
- `video_urls` (or `motion_reference`) = camsketch output

## Adding new camera moves (advanced)

Open `~/Downloads/code/camsketch/src/camsketch/assets/scene.html`, find the `MOVES` object, and add a JavaScript function that takes normalized time `t ∈ [0, 1]` and mutates `camera` (a `THREE.PerspectiveCamera`) and optionally `subject` (a `THREE.Group`).

Example — add a "S-curve dolly" (dolly forward while weaving left-right):

```javascript
MOVES.s_curve_dolly = (t) => {
  camera.position.set(
    Math.sin(t * Math.PI * 2) * 0.8,   // horizontal S-curve
    1.55,
    5 - t * 3,                          // dolly forward
  );
  camera.lookAt(subject.position.x, 1.4, subject.position.z);
  walkCycle(t, 3, 0.5);                 // subject walk animation
};
```

Then render:

```bash
camsketch render --move s_curve_dolly --duration 5 --out /tmp/s_curve.mp4
```

The `subject` group is a Mixamo-compatible rigged humanoid loaded from `Soldier.glb`. Helper functions available inside a move: `walkCycle(t, cycles, amp)` to trigger walk animation, `idlePose(t)` for standing-still micro-motion, `useAnimation(name)` to switch to `Idle` / `Walk` / `Run`.

## Recommended workflow for the agent

When invoked in the context of building a shot or multi-shot video:

1. **Ask or infer** what camera move the user wants (they may describe it in natural language — map to the closest move name).
2. **Ask or infer** duration (typically 5-8s per shot).
3. **Render** via `camsketch render --move <name> --duration <s> --out <path>`.
4. **Upload** the mp4 to a public URL (typically S3).
5. **Submit** to the i2v provider with both `image_urls` (keyframe) and `video_urls` (camsketch output).
6. If the shot's camera move is complex (compound / not a simple push or orbit), use `crane_arc` or `vertigo_zoom` as the fallback — those are the highest-value moves the ref video technique unlocks.

## Why this exists

AI video models trained on text prompts can only *guess* what camera moves a director intends. "Cinematic tracking shot" doesn't specify: is it low-angle? Tracking left or right? At what speed? Whip pan or smooth glide?

A reference video removes all ambiguity: **the model has a concrete camera trajectory to follow**, and produces the intended shot with 10× more precision than text alone. camsketch generates those reference videos programmatically in a browser — no Blender, no Unity, no camera rig, no manual motion capture.

Empirically validated against Seedance 2.0 (standard): a `crane_arc` reference produces a genuine 180° arc around the subject in the output, tracked to the reference's rise + push-in. Same prompt without the reference produces a random near-static shot.

## Install this skill

To activate this skill for your Claude Code session, copy this `skill/` directory to `~/.claude/skills/camsketch/`:

```bash
cp -r ~/Downloads/code/camsketch/skill ~/.claude/skills/camsketch
```

Then verify by asking Claude something like: *"I need to make a Bulgari-style opening shot for my jewelry brand film. The model walks toward camera on a garden path."* — Claude should now know to invoke camsketch to render a `reverse_dolly` reference video.
