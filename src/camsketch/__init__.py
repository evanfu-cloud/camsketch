"""camsketch — programmatic camera reference videos for AI video generation.

Feed the output mp4 as a video reference to Seedance, Kling, Runway, or any
image-to-video model that accepts a motion-guidance video — and get precise
camera control that text prompts can't reliably produce.
"""
from .render import render_camera_ref

__version__ = "0.1.0"
__all__ = ["render_camera_ref"]
