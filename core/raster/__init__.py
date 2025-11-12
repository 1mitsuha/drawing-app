"""Rasterization core package.

This package contains:
- framebuffer: QImage-backed framebuffer for per-pixel drawing
- ssaa: Super Sampling Anti-Aliasing framebuffer
- color: small helpers for color conversion and alpha blending
- algorithms: pixel generators for raster algorithms (lines etc.)
- line_renderer: high-level line rasterization with style and thickness
"""

from .framebuffer import Framebuffer
from .line_renderer import LineAlgorithm, LineStyle, LineRenderer
from .ssaa import SSAAFramebuffer, create_framebuffer

__all__ = [
	"Framebuffer",
	"SSAAFramebuffer",
	"create_framebuffer",
	"LineAlgorithm",
	"LineStyle",
	"LineRenderer",
]


