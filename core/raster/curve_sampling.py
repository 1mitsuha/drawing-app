from __future__ import annotations

from typing import Iterable, List, Tuple

from PyQt6.QtCore import QPointF


def sample_polyline(points: List[QPointF]) -> Iterable[Tuple[int, int]]:
	"""直接输出折线端点序列（整数像素）。"""
	for p in points:
		yield int(round(p.x())), int(round(p.y()))


def sample_bezier4(points: List[QPointF], segments: int = 64) -> List[Tuple[int, int]]:
	"""对四点三次贝塞尔曲线进行均匀参数采样，返回像素坐标点序列。"""
	if len(points) < 4:
		return []
	P0, P1, P2, P3 = points[:4]
	res: List[Tuple[int, int]] = []
	for i in range(segments + 1):
		t = i / segments
		mt = 1 - t
		mt2 = mt * mt
		mt3 = mt2 * mt
		t2 = t * t
		t3 = t2 * t
		x = mt3 * P0.x() + 3 * mt2 * t * P1.x() + 3 * mt * t2 * P2.x() + t3 * P3.x()
		y = mt3 * P0.y() + 3 * mt2 * t * P1.y() + 3 * mt * t2 * P2.y() + t3 * P3.y()
		res.append((int(round(x)), int(round(y))))
	return res


