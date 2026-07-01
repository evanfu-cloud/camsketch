"""Render a camera-ref video from scene.html via Playwright.

Frame-by-frame screenshot approach: deterministic, exact timing, no dropped
frames. Slower than native video recording but predictable.
"""
from __future__ import annotations

import http.server
import socketserver
import subprocess
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import sync_playwright


ASSET_DIR = Path(__file__).resolve().parent / "assets"
HTML_PATH = ASSET_DIR / "scene.html"


@contextmanager
def _local_server(directory: Path):
    """Serve the given directory over HTTP on an ephemeral port. Yields base URL."""
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=str(directory), **kw)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        httpd.shutdown()
        httpd.server_close()


def render_camera_ref(
    *,
    move: str,
    duration_sec: float = 5.0,
    fov: float = 35.0,
    fps: int = 30,
    width: int = 1280,
    height: int = 720,
    out_path: Path,
) -> Path:
    """Render a camera reference video and return the output mp4 path."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    total_frames = int(round(duration_sec * fps))
    frame_dir = out_path.parent / f"_frames_{out_path.stem}"
    if frame_dir.exists():
        for p in frame_dir.iterdir():
            p.unlink()
    frame_dir.mkdir(parents=True, exist_ok=True)

    with _local_server(ASSET_DIR) as base_url, sync_playwright() as p:
        url = (
            f"{base_url}/scene.html"
            f"?move={move}"
            f"&duration={duration_sec}"
            f"&fov={fov}"
            f"&fps={fps}"
            f"&width={width}"
            f"&height={height}"
        )
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": width, "height": height})
        page = context.new_page()
        # Surface browser console + page errors so problems don't hide
        page.on("console", lambda m: print(f"[console.{m.type}] {m.text}"))
        page.on("pageerror", lambda e: print(f"[pageerror] {e}"))
        page.goto(url)

        # Wait until scene signals READY (GLB may take a moment to load)
        for _ in range(300):
            title = page.title()
            if title == "READY":
                break
            if title == "ERROR":
                raise RuntimeError("scene.html reported ERROR — see console")
            time.sleep(0.05)
        else:
            raise RuntimeError("scene.html never signaled READY (title stuck)")

        # Drive each frame explicitly via window.renderAt(t) then screenshot
        for i in range(total_frames):
            t = i / max(1, total_frames - 1)
            page.evaluate(f"window.renderAt({t})")
            page.screenshot(path=str(frame_dir / f"f_{i:04d}.png"), full_page=False)

        browser.close()

    # ffmpeg concat frames → mp4
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-framerate", str(fps),
            "-i", str(frame_dir / "f_%04d.png"),
            "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-crf", "18", "-preset", "medium",
            "-movflags", "+faststart",
            str(out_path),
        ],
        check=True,
        stderr=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
    )
    return out_path


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--move", required=True)
    ap.add_argument("--duration", type=float, default=5.0)
    ap.add_argument("--fov", type=float, default=35.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    out = render_camera_ref(
        move=args.move,
        duration_sec=args.duration,
        fov=args.fov,
        fps=args.fps,
        out_path=Path(args.out),
    )
    print(f"✅ {out}")
