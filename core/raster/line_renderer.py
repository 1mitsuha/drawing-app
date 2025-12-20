from __future__ import annotations

from enum import Enum, auto
from typing import Iterable, Tuple

from PyQt6.QtGui import QColor

from .framebuffer import Framebuffer


class LineAlgorithm(Enum):
	DDA = auto()
	BRESENHAM = auto()
	WU_AA = auto()  # Xiaolin Wu 抗锯齿直线


class LineStyle(Enum):
	SOLID = auto()
	DASH = auto()
	DOT = auto()
	DASH_DOT = auto()


def _dda_points(x0: int, y0: int, x1: int, y1: int) -> Iterable[Tuple[int, int]]:
	dx = x1 - x0
	dy = y1 - y0
	steps = max(abs(dx), abs(dy))
	if steps == 0:
		yield (x0, y0)
		return
	x_inc = dx / steps
	y_inc = dy / steps
	x = x0
	y = y0
	for _ in range(steps + 1):
		yield (int(round(x)), int(round(y)))
		x += x_inc
		y += y_inc


def _bresenham_points(x0: int, y0: int, x1: int, y1: int) -> Iterable[Tuple[int, int]]:
	# Handle all octants by swapping roles when |slope| > 1
	steep = abs(y1 - y0) > abs(x1 - x0)
	if steep:
		x0, y0 = y0, x0
		x1, y1 = y1, x1
	if x0 > x1:
		x0, x1 = x1, x0
		y0, y1 = y1, y0
	dx = x1 - x0
	dy = abs(y1 - y0)
	err = dx // 2
	ystep = 1 if y0 < y1 else -1
	y = y0
	for x in range(x0, x1 + 1):
		yield (y, x) if steep else (x, y)
		err -= dy
		if err < 0:
			y += ystep
			err += dx


def _style_mask(style: LineStyle) -> Tuple[int, int]:
	"""Return (on, off) pattern lengths in pixels for simple styles."""
	if style == LineStyle.SOLID:
		return (1_000_000, 0)  # essentially continuous
	if style == LineStyle.DASH:
		return (8, 4)
	if style == LineStyle.DOT:
		return (1, 3)
	if style == LineStyle.DASH_DOT:
		return (8, 3)  # simple approximation
	return (1_000_000, 0)


class LineRenderer:
	"""High level line rasterization onto a Framebuffer.

	Supports DDA/Bresenham, simple line styles and integer thickness by
	painting multiple offset parallel lines.
	"""

	def __init__(self, fb: Framebuffer):
		self.fb = fb

	def draw_line(
		self,
		x0: int,
		y0: int,
		x1: int,
		y1: int,
		color: QColor,
		algorithm: LineAlgorithm = LineAlgorithm.BRESENHAM,
		style: LineStyle = LineStyle.SOLID,
		width: int = 1,
	):
		# Wu 抗锯齿优先（仅对 SOLID 和 width==1 生效，其他情况回退）
		if algorithm == LineAlgorithm.WU_AA and style == LineStyle.SOLID and int(width) <= 1:
			self._draw_line_wu(x0, y0, x1, y1, color)
			return
		points_iter = _bresenham_points if algorithm == LineAlgorithm.BRESENHAM else _dda_points
		on_len, off_len = _style_mask(style)
		pattern_len = max(1, on_len + off_len)
		# Render thickness by orthogonal offsets. For simplicity we approximate
		# with Manhattan offsets which is adequate for this assignment.
		width = max(1, int(width))
		for offset in range(-(width // 2), (width - 1) // 2 + 1):
			for i, (px, py) in enumerate(points_iter(x0, y0, x1, y1)):
				# style pattern
				p = i % pattern_len
				if p >= on_len:
					continue
				# orthogonal offset
				dx = x1 - x0
				dy = y1 - y0
				if abs(dx) >= abs(dy):
					# mostly horizontal → offset in y
					ox, oy = 0, offset
				else:
					# mostly vertical → offset in x
					ox, oy = offset, 0
				self.fb.set_pixel(px + ox, py + oy, color)

	def _draw_line_wu(self, x0: int, y0: int, x1: int, y1: int, color: QColor):
		"""Xiaolin Wu 抗锯齿直线（仅 width=1）。

		参考原算法，按象限归一和轴交换处理，分别对主像素与相邻像素按亮度混合。
		"""
		def ipart(x: float) -> int:
			return int(x)
		def fpart(x: float) -> float:
			return x - int(x)
		def rfpart(x: float) -> float:
			return 1.0 - fpart(x)

		steep = abs(y1 - y0) > abs(x1 - x0)
		if steep:
			x0, y0 = y0, x0
			x1, y1 = y1, x1
		if x0 > x1:
			x0, x1 = x1, x0
			y0, y1 = y1, y0
		dx = x1 - x0
		dy = y1 - y0
		gradient = dy / dx if dx != 0 else 0.0

		# 第一个端点
		xend = round(x0)
		yend = y0 + gradient * (xend - x0)
		xgap = rfpart(x0 + 0.5)
		xpxl1 = int(xend)
		ypxl1 = int(ipart(yend))
		if steep:
			self.fb.set_pixel(ypxl1, xpxl1, color, rfpart(yend) * xgap)
			self.fb.set_pixel(ypxl1 + 1, xpxl1, color, fpart(yend) * xgap)
		else:
			self.fb.set_pixel(xpxl1, ypxl1, color, rfpart(yend) * xgap)
			self.fb.set_pixel(xpxl1, ypxl1 + 1, color, fpart(yend) * xgap)
		yintery = yend + gradient

		# 第二个端点
		xend = round(x1)
		yend = y1 + gradient * (xend - x1)
		xgap = fpart(x1 + 0.5)
		xpxl2 = int(xend)
		ypxl2 = int(ipart(yend))
		if steep:
			self.fb.set_pixel(ypxl2, xpxl2, color, rfpart(yend) * xgap)
			self.fb.set_pixel(ypxl2 + 1, xpxl2, color, fpart(yend) * xgap)
		else:
			self.fb.set_pixel(xpxl2, ypxl2, color, rfpart(yend) * xgap)
			self.fb.set_pixel(xpxl2, ypxl2 + 1, color, fpart(yend) * xgap)

		# 主循环
		for x in range(xpxl1 + 1, xpxl2):
			yi = int(ipart(yintery))
			if steep:
				self.fb.set_pixel(yi, x, color, rfpart(yintery))
				self.fb.set_pixel(yi + 1, x, color, fpart(yintery))
			else:
				self.fb.set_pixel(x, yi, color, rfpart(yintery))
				self.fb.set_pixel(x, yi + 1, color, fpart(yintery))
			yintery += gradient


