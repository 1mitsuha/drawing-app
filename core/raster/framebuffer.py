from __future__ import annotations
from typing import Optional

from PyQt6.QtGui import QImage, QColor
from PyQt6.QtCore import QPoint


class Framebuffer:
	"""A simple QImage-backed framebuffer for per-pixel rasterization.

	The framebuffer owns a QImage in ARGB32 format. All coordinates are in
	integer pixel space with origin at top-left.
	"""

	def __init__(self, width: int, height: int, background: Optional[QColor] = None):
		self.image = QImage(max(1, int(width)), max(1, int(height)), QImage.Format.Format_ARGB32)
		self.clear(background or QColor(255, 255, 255, 0))

	def size(self):
		"""返回 (width, height)"""
		return (self.image.width(), self.image.height())

	def resize(self, width: int, height: int, background: Optional[QColor] = None):
		if width == self.image.width() and height == self.image.height():
			return
		self.image = QImage(max(1, int(width)), max(1, int(height)), QImage.Format.Format_ARGB32)
		self.clear(background or QColor(255, 255, 255, 0))

	def clear(self, color: QColor):
		self.image.fill(color)

	def in_bounds(self, x: int, y: int) -> bool:
		return 0 <= x < self.image.width() and 0 <= y < self.image.height()

	def set_pixel(self, x: int, y: int, color: QColor, alpha: float | None = None):
		"""Write a pixel with optional extra alpha [0,1].

		If alpha is provided, it will be multiplied with color.alpha and blended
		over existing pixel using standard src-over.
		"""
		if not self.in_bounds(x, y):
			return
		if alpha is None:
			self.image.setPixelColor(x, y, color)
			return
		# Blend with existing pixel
		dst = self.image.pixelColor(x, y)
		self.image.setPixelColor(x, y, blend_src_over(dst, color, alpha))

	def draw_image(self, painter):
		"""Helper to blit framebuffer using a QPainter in caller's transform."""
		painter.drawImage(QPoint(0, 0), self.image)


def blend_src_over(dst: QColor, src: QColor, extra_alpha: float = 1.0) -> QColor:
	"""Standard src-over alpha blending.

	Args:
		dst: destination color
		src: source color
		extra_alpha: multiplies src alpha in [0,1]
	"""
	sa = int(round(src.alpha() * max(0.0, min(1.0, extra_alpha))))
	da = dst.alpha()
	out_a = sa + (255 - sa) * da // 255
	if out_a == 0:
		return QColor(0, 0, 0, 0)
	def comp(sc, dc):
		return (sc * sa + dc * (255 - sa)) // 255
	r = comp(src.red(), dst.red())
	g = comp(src.green(), dst.green())
	b = comp(src.blue(), dst.blue())
	res = QColor(r, g, b, out_a)
	return res


