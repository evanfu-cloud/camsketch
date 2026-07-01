# camsketch

**Programmatic camera reference videos for AI video generation — Blender-free.**

<p align="center">
  <img src="docs/images/pipeline.png" alt="camsketch pipeline" width="820">
</p>

Feed the output `.mp4` as a video reference (`video_urls`) to **Seedance**, **Kling**, **Runway Gen-4**, or any image-to-video model that accepts motion-guidance video — and get precise camera control that text prompts can't reliably produce.

- 🎥 **Real 3D camera motion** — Three.js scene with a rigged humanoid (Mixamo-compatible), rendered deterministically frame-by-frame via Playwright.
- ⚡ **Zero external deps** — no Blender, no Unity, no Maya. Just Python + Chromium.
- 🔁 **Deterministic & reproducible** — same params → identical output. Agent-friendly.
- 🧩 **12 built-in camera moves** — dolly, orbit, crane, arc, vertigo zoom, handheld follow, and more.
- 🔧 **Extensible** — add new moves by writing a single JavaScript function in `scene.html`.

## Why

<p align="center">
  <img src="docs/images/before_after.png" alt="text-only prompt vs camsketch reference video" width="820">
</p>

AI video models like Seedance 2.0 can accept a *reference video* alongside a *keyframe image* — but authoring that reference used to require Blender or a physical camera rig. **camsketch renders it programmatically in a browser**.

## Install

```bash
pip install camsketch
python -m playwright install chromium
```

You also need `ffmpeg` on PATH:

```bash
# macOS
brew install ffmpeg
# Ubuntu / Debian
sudo apt-get install ffmpeg
```

## Quick start

Render a 5-second reverse-dolly reference video:

```bash
camsketch render --move reverse_dolly --duration 5 --out reverse_dolly.mp4
```

List all available moves:

```bash
camsketch list
```

Or use the Python API:

```python
from camsketch import render_camera_ref

render_camera_ref(
    move="crane_arc",
    duration_sec=6.0,
    fov=35.0,
    fps=30,
    out_path="crane_arc.mp4",
)
```

## Camera move library

<p align="center">
  <img src="docs/images/moves_gallery.png" alt="12 camera moves" width="820">
</p>

Each move is a normalized-time function `(t) => { ... }` that mutates the camera
(and optionally the subject) at any `t ∈ [0, 1]`. All 12 built-in moves live in
`src/camsketch/assets/scene.html` under the `MOVES` object.

**Live example filmstrips** (each = 6-9 sampled frames from the rendered `.mp4`):

| Move | Filmstrip |
|---|---|
| `crane_arc` — 180° orbit + rise + push-in | ![crane_arc](gallery/filmstrips/crane_arc.jpg) |
| `reverse_dolly` — subject walks forward, camera retreats | ![reverse_dolly](gallery/filmstrips/reverse_dolly.jpg) |
| `vertigo_zoom` — dolly in + FOV wide (Hitchcock effect) | ![vertigo_zoom](gallery/filmstrips/vertigo_zoom.jpg) |

## Real-world validation

Sending `crane_arc.mp4` + a keyframe photo to **Seedance 2.0 standard** via
`video_urls`:

**Reference video (camsketch output)**: 3D grey-box humanoid + camera arcs 180°
around while rising. The camera path is a single deterministic curve.

**Seedance output** (using camsketch as `video_urls[0]`):

![Seedance crane_arc output](gallery/filmstrips/seedance_crane_arc_output.jpg)

The generated video precisely tracks the reference camera arc: front view →
side view → back view, with the model turning naturally as the camera moves.
The rocky Mediterranean setting from the keyframe is preserved throughout.
Identity holds across the whole arc.

## Integration examples

### Seedance 2.0 (via apib.ai)

```python
import requests

resp = requests.post(
    "https://api.apib.ai/v1/videos/generations",
    headers={"Authorization": f"Bearer {APIMART_KEY}"},
    json={
        "model": "doubao-seedance-2.0",
        "prompt": "6s cinematic brand film. 参考@视频1的完整运镜.",
        "image_urls": ["https://.../keyframe.jpg"],
        "video_urls": ["https://.../camsketch_crane_arc.mp4"],
        "size": "16:9",
        "resolution": "720p",
        "duration": 6,
    },
)
```

Note: `video_urls` must be publicly accessible URLs. Upload the camsketch
output to S3 / R2 / any CDN first.

### Kling / Runway

Similar pattern — both accept a motion reference video alongside a start
frame. See `examples/` for provider-specific glue code.

## How it works

```
┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│  Move name   │─▶ │  scene.html  │─▶ │  Playwright  │─▶ │   ffmpeg     │
│  + duration  │   │  (Three.js)  │   │  frame-by-   │   │   PNG →      │
│              │   │  + Soldier   │   │  frame       │   │   H.264 mp4  │
│              │   │  .glb        │   │  screenshot  │   │              │
└──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘
```

1. **`scene.html`** — a self-contained Three.js scene with a rigged humanoid
   (Soldier.glb from Three.js examples, Mixamo-compatible) walking or idling,
   a ground plane, tree columns for parallax depth cue, and 12+ camera-move
   functions in a `MOVES` object.

2. **`render.py`** — starts a local HTTP server serving the asset directory,
   navigates a headless Chromium instance via Playwright, waits for the GLB
   to load, then calls `window.renderAt(t)` for each frame index and captures
   a screenshot. Deterministic — no dropped frames, no timing jitter.

3. **`ffmpeg`** — assembles the PNG frames into an H.264 mp4 (yuv420p, CRF 18).

## Extending: add your own camera move

Open `src/camsketch/assets/scene.html`, find the `MOVES` object, and add a
function. `t` is normalized `[0, 1]`.

```javascript
MOVES.my_hero_shot = (t) => {
  // Camera starts high behind subject, arcs to front eye-level while
  // subject also walks forward.
  subject.position.z = t * 2;         // subject walks
  walkCycle(t, 3, 0.5);               // Mixamo walk animation
  const angle = Math.PI - t * Math.PI;
  camera.position.set(
    Math.sin(angle) * 4,
    3 - t * 1.4,
    Math.cos(angle) * 4 + subject.position.z,
  );
  camera.lookAt(subject.position.x, 1.4, subject.position.z);
};
```

Then:

```bash
camsketch render --move my_hero_shot --duration 6 --out my_hero.mp4
```

## Roadmap

- [ ] More rigged humanoids (female/male variants, kids, animals)
- [ ] Environment presets (interior room / exterior street / studio / nature)
- [ ] Multi-subject scenes (dialogue framing, group shots)
- [ ] GLTF/FBX import for custom Mixamo animations
- [ ] Rive / Lottie 2.5D fallback for lower-end machines
- [ ] Web UI for interactive move design (Theatre.js integration)

## License

MIT — see [LICENSE](LICENSE).

Soldier.glb model is from the [Three.js examples repository](https://github.com/mrdoob/three.js/tree/master/examples/models/gltf) (MIT-licensed).

## Contributing

PRs welcome — especially new camera moves and integration examples for other
i2v providers. Please include a filmstrip preview of your move in the PR.
