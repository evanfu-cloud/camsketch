"""camsketch CLI — render camera reference videos from the command line.

Usage:
  camsketch render --move crane_arc --duration 6 --out crane_arc.mp4
  camsketch list
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from .render import HTML_PATH, render_camera_ref


def _available_moves() -> list[str]:
    """Parse scene.html and return the list of move names defined in MOVES."""
    text = HTML_PATH.read_text(encoding="utf-8")
    # Match "  name: (t) =>" (top-level keys inside the MOVES object)
    pattern = re.compile(r"^\s{2}([a-z_][a-z_0-9]*):\s*\(t\)\s*=>", re.MULTILINE)
    return pattern.findall(text)


def _cmd_render(args: argparse.Namespace) -> int:
    out = render_camera_ref(
        move=args.move,
        duration_sec=args.duration,
        fov=args.fov,
        fps=args.fps,
        width=args.width,
        height=args.height,
        out_path=Path(args.out),
    )
    print(f"✅ {out}")
    return 0


def _cmd_list(_: argparse.Namespace) -> int:
    moves = _available_moves()
    if not moves:
        print("(no moves found — scene.html unparseable?)")
        return 1
    print("Available camera moves:")
    for m in moves:
        print(f"  · {m}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="camsketch")
    sub = parser.add_subparsers(dest="command", required=True)

    p_render = sub.add_parser("render", help="Render a camera reference video")
    p_render.add_argument("--move", required=True, help="Camera move name (see `camsketch list`)")
    p_render.add_argument("--duration", type=float, default=5.0, help="Duration in seconds (default 5)")
    p_render.add_argument("--fov", type=float, default=35.0, help="Vertical FOV in degrees (default 35)")
    p_render.add_argument("--fps", type=int, default=30, help="Frames per second (default 30)")
    p_render.add_argument("--width", type=int, default=1280, help="Output width (default 1280)")
    p_render.add_argument("--height", type=int, default=720, help="Output height (default 720)")
    p_render.add_argument("--out", required=True, help="Output mp4 path")
    p_render.set_defaults(func=_cmd_render)

    p_list = sub.add_parser("list", help="List available camera moves")
    p_list.set_defaults(func=_cmd_list)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
