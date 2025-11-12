from __future__ import annotations

from typing import Iterable, List, Tuple

from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QColor

from .framebuffer import Framebuffer


def get_scanline_intersections(points: List[QPointF], y: float) -> List[float]:
	"""获取扫描线与多边形的交点X坐标
	
	参数:
		points: 多边形顶点
		y: 扫描线Y坐标
		
	返回:
		交点X坐标列表
	"""
	intersections = []
	n = len(points)
	for i in range(n):
		p1 = points[i]
		p2 = points[(i + 1) % n]
		
		y1, y2 = p1.y(), p2.y()
		if y1 == y2:  # 水平边
			continue
			
		# 确保y1 < y2
		if y1 > y2:
			p1, p2 = p2, p1
			y1, y2 = y2, y1
		
		# 检查扫描线是否与边相交
		if y1 <= y < y2:
			x1, x2 = p1.x(), p2.x()
			# 计算交点X坐标
			t = (y - y1) / (y2 - y1)
			x = x1 + t * (x2 - x1)
			intersections.append(x)
	
	return intersections


def _build_edge_table(points: List[QPointF]) -> Tuple[int, int, dict[int, list[tuple]]]:
	"""构建边表（ET）。

	返回: (y_min, y_max, et)
	- et[y] = [ (x, inv_slope, y_max_exclusive), ... ]
	说明：水平边被忽略；顶点共享采用"上闭下开"规则：对具有更大 y 的端点不计入，以避免扫描线在公共顶点处重复计数。
	"""
	if len(points) < 3:
		return 0, -1, {}
	# 转为整数像素坐标
	pts = [(int(round(p.x())), int(round(p.y()))) for p in points]
	# 闭合
	if pts[0] != pts[-1]:
		pts.append(pts[0])

	y_min = min(y for _, y in pts)
	y_max = max(y for _, y in pts)
	et: dict[int, list[tuple]] = {}
	for i in range(len(pts) - 1):
		x0, y0 = pts[i]
		x1, y1 = pts[i + 1]
		if y0 == y1:
			# 水平边跳过
			continue
		# 确保 y0 < y1
		if y0 > y1:
			x0, x1 = x1, x0
			y0, y1 = y1, y0
		# 斜率倒数
		inv_slope = (x1 - x0) / (y1 - y0)
		# 顶点共享：y1 作为上界不包含
		et.setdefault(y0, []).append((x0, inv_slope, y1))
	return y_min, y_max, et


def fill_polygon_scanline(fb: Framebuffer, points: List[QPointF], color: QColor):
	"""使用扫描线 AET（奇偶规则）填充多边形。

	- points: 顶点序列（顺时针或逆时针）
	- 采用奇偶规则处理凹多边形与自交情况
	"""
	y_min, y_max, et = _build_edge_table(points)
	if y_max < y_min:
		return

	# 活动边表 AET: 列表元素为 (x, inv_slope, y_max_exclusive)
	aet: List[tuple] = []
	for y in range(y_min, y_max + 1):
		# 1) 插入当前扫描线的新边
		if y in et:
			aet.extend(et[y])
		# 2) 删除已结束的边（y >= y_max_exclusive）
		aet = [e for e in aet if y < e[2]]
		# 3) 按当前 x 排序
		aet.sort(key=lambda e: e[0])
		# 4) 成对填充：奇偶规则 -> (x0,x1), (x2,x3) ...
		for i in range(0, len(aet), 2):
			if i + 1 >= len(aet):
				break
			x_start = int(round(aet[i][0]))
			x_end = int(round(aet[i + 1][0]))
			if x_end < x_start:
				x_start, x_end = x_end, x_start
			for x in range(x_start, x_end + 1):
				fb.set_pixel(x, y, color)
		# 5) 边推进：x += inv_slope
		aet = [(e[0] + e[1], e[1], e[2]) for e in aet]


