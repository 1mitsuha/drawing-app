from __future__ import annotations

from typing import Iterable, Tuple

from PyQt6.QtGui import QColor

from .framebuffer import Framebuffer


def _plot_circle_points(cx: int, cy: int, x: int, y: int) -> Iterable[Tuple[int, int]]:
	"""利用八向对称生成圆上的8个像素点。"""
	yield cx + x, cy + y
	yield cx - x, cy + y
	yield cx + x, cy - y
	yield cx - x, cy - y
	yield cx + y, cy + x
	yield cx - y, cy + x
	yield cx + y, cy - x
	yield cx - y, cy - x


def draw_circle_midpoint(fb: Framebuffer, cx: int, cy: int, r: int, color: QColor, filled: bool = False, width: int = 1):
	"""中点圆算法（Midpoint Circle）。

	参数:
		fb: 帧缓冲
		cx, cy: 圆心
		r: 半径
		color: 颜色
		filled: 是否填充
		width: 线条宽度（仅在非填充模式下使用）
	"""
	r = max(0, int(round(r)))
	if r == 0:
		fb.set_pixel(cx, cy, color)
		return

	x = 0
	y = r
	d = 1 - r  # 判别式

	while x <= y:
		if filled:
			# 填充：绘制当前y层的水平扫描线（利用对称性）
			for xi in range(cx - x, cx + x + 1):
				fb.set_pixel(xi, cy + y, color)
				fb.set_pixel(xi, cy - y, color)
			for xi in range(cx - y, cx + y + 1):
				fb.set_pixel(xi, cy + x, color)
				fb.set_pixel(xi, cy - x, color)
		else:
			for px, py in _plot_circle_points(cx, cy, x, y):
				for w in range(width):
					offset = w - (width - 1) // 2
					if x != 0 or y != 0:
						dx = px - cx
						dy = py - cy
						dist = (dx*dx + dy*dy) ** 0.5
						if dist > 0:
							ux = dx / dist
							uy = dy / dist
							ox = int(round(ux * offset))
							oy = int(round(uy * offset))
							fb.set_pixel(px + ox, py + oy, color)
						else:
							fb.set_pixel(px, py, color)
					else:
						fb.set_pixel(px, py, color)

		# 更新判别式
		if d < 0:
			d += 2 * x + 3
		else:
			d += 2 * (x - y) + 5
			y -= 1
		x += 1


def draw_ellipse_midpoint(
	fb: Framebuffer,
	cx: int,
	cy: int,
	rx: int,
	ry: int,
	color: QColor,
	filled: bool = False,
	width: int = 1,
):
	"""中点椭圆算法（Midpoint Ellipse）。

	参数:
		cx, cy: 椭圆中心
		rx, ry: x/y 方向半轴
		color: 颜色
		filled: 是否填充
		width: 线条宽度（仅在非填充模式下使用）
	"""
	rx = max(0, int(round(rx)))
	ry = max(0, int(round(ry)))
	if rx == 0 and ry == 0:
		fb.set_pixel(cx, cy, color)
		return

	# 区域1
	x = 0
	y = ry
	rx2 = rx * rx
	ry2 = ry * ry
	d1 = ry2 - rx2 * ry + rx2 // 4
	dx = 2 * ry2 * x
	dy = 2 * rx2 * y

	while dx < dy:
		if filled:
			for xi in range(cx - x, cx + x + 1):
				fb.set_pixel(xi, cy + y, color)
				fb.set_pixel(xi, cy - y, color)
		else:
			# 非填充模式：使用线宽绘制椭圆的4个对称点
			points = [(cx + x, cy + y), (cx - x, cy + y), (cx + x, cy - y), (cx - x, cy - y)]
			for px, py in points:
				for w in range(width):
					offset = w - (width - 1) // 2
					# 计算径向偏移
					dx_rad = px - cx
					dy_rad = py - cy
					dist = (dx_rad*dx_rad + dy_rad*dy_rad) ** 0.5
					if dist > 0:
						ux = dx_rad / dist
						uy = dy_rad / dist
						ox = int(round(ux * offset))
						oy = int(round(uy * offset))
						fb.set_pixel(px + ox, py + oy, color)
					else:
						fb.set_pixel(px, py, color)

		if d1 < 0:
			x += 1
			dx = 2 * ry2 * x
			d1 += dx + ry2
		else:
			x += 1
			y -= 1
			dx = 2 * ry2 * x
			dy = 2 * rx2 * y
			d1 += dx - dy + ry2

	# 区域2
	x = rx
	y = 0
	d2 = rx2 - ry2 * rx + ry2 // 4
	dx = 2 * ry2 * x
	dy = 2 * rx2 * y

	while dx > dy:
		if filled:
			for xi in range(cx - x, cx + x + 1):
				fb.set_pixel(xi, cy + y, color)
				fb.set_pixel(xi, cy - y, color)
		else:
			# 非填充模式：使用线宽绘制椭圆的4个对称点
			points = [(cx + x, cy + y), (cx - x, cy + y), (cx + x, cy - y), (cx - x, cy - y)]
			for px, py in points:
				for w in range(width):
					offset = w - (width - 1) // 2
					# 计算径向偏移
					dx_rad = px - cx
					dy_rad = py - cy
					dist = (dx_rad*dx_rad + dy_rad*dy_rad) ** 0.5
					if dist > 0:
						ux = dx_rad / dist
						uy = dy_rad / dist
						ox = int(round(ux * offset))
						oy = int(round(uy * offset))
						fb.set_pixel(px + ox, py + oy, color)
					else:
						fb.set_pixel(px, py, color)

		if d2 < 0:
			y += 1
			dy = 2 * rx2 * y
			d2 += dy + rx2
		else:
			x -= 1
			y += 1
			dx = 2 * ry2 * x
			dy = 2 * rx2 * y
			d2 += rx2 - dx + dy


