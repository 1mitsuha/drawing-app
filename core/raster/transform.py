from __future__ import annotations

from typing import Iterable, List

from PyQt6.QtCore import QPointF


def get_center_from_bounds(bounds) -> QPointF:
	"""根据边界矩形返回中心点。"""
	return QPointF(bounds.x() + bounds.width() / 2.0, bounds.y() + bounds.height() / 2.0)


def transform_point(p: QPointF, center: QPointF, rotation_deg: float, scale_x: float, scale_y: float) -> QPointF:
	"""围绕 center 对点进行缩放与旋转（度）。"""
	# 平移到中心
	x = p.x() - center.x()
	y = p.y() - center.y()
	# 缩放
	x *= scale_x
	y *= scale_y
	# 旋转
	if rotation_deg:
		import math
		r = math.radians(rotation_deg)
		cosr = math.cos(r)
		sinr = math.sin(r)
		x, y = x * cosr - y * sinr, x * sinr + y * cosr
	# 平移回去
	return QPointF(x + center.x(), y + center.y())


def transform_points(points: List[QPointF], center: QPointF, rotation_deg: float, scale_x: float, scale_y: float) -> List[QPointF]:
	"""批量变换点集合。"""
	return [transform_point(p, center, rotation_deg, scale_x, scale_y) for p in points]


