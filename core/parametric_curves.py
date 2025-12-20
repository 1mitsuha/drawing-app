"""
参数曲线模块 - 手动实现算法(不使用库函数)
包含：
1. Bézier 曲线 (de Casteljau 算法)
2. Bézier 曲线 (Bernstein 基函数)
3. B样条曲线 (Cox-de Boor 算法)
"""

import math
from PyQt6.QtCore import QPointF, QRectF
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor
from .shapes import Shape


def factorial(n):
    """计算阶乘"""
    if n <= 1:
        return 1
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result


def binomial_coefficient(n, i):
    """计算二项式系数 C(n, i)"""
    if i < 0 or i > n:
        return 0
    return factorial(n) // (factorial(i) * factorial(n - i))


def bernstein_basis(n, i, t):
    """
    计算Bernstein基函数 B_{i,n}(t)
    B_{i,n}(t) = C(n,i) * t^i * (1-t)^(n-i)
    """
    return binomial_coefficient(n, i) * (t ** i) * ((1 - t) ** (n - i))


def de_casteljau(control_points, t):
    """
    de Casteljau 算法计算Bézier曲线上的点
    递归线性插值算法
    
    参数:
        control_points: 控制点列表 [(x, y), ...]
        t: 参数值 [0, 1]
    返回:
        (x, y) 曲线上的点坐标
    """
    n = len(control_points)
    if n == 1:
        return control_points[0]
    
    # 创建新的点列表，每对相邻点进行线性插值
    new_points = []
    for i in range(n - 1):
        x = (1 - t) * control_points[i][0] + t * control_points[i + 1][0]
        y = (1 - t) * control_points[i][1] + t * control_points[i + 1][1]
        new_points.append((x, y))
    
    # 递归调用
    return de_casteljau(new_points, t)


def bezier_point_bernstein(control_points, t):
    """
    使用Bernstein基函数计算Bézier曲线上的点
    P(t) = Σ B_{i,n}(t) * P_i
    
    参数:
        control_points: 控制点列表 [(x, y), ...]
        t: 参数值 [0, 1]
    返回:
        (x, y) 曲线上的点坐标
    """
    n = len(control_points) - 1
    x = 0.0
    y = 0.0
    
    for i in range(n + 1):
        basis = bernstein_basis(n, i, t)
        x += basis * control_points[i][0]
        y += basis * control_points[i][1]
    
    return (x, y)


def cox_de_boor_basis(i, k, t, knots):
    """
    Cox-de Boor递归公式计算B样条基函数 N_{i,k}(t)
    
    参数:
        i: 基函数索引
        k: 阶数(次数+1)
        t: 参数值
        knots: 节点向量
    返回:
        基函数值
    """
    # 递归基础：k=1时
    if k == 1:
        if knots[i] <= t < knots[i + 1]:
            return 1.0
        else:
            return 0.0
    
    # 递归计算
    denom1 = knots[i + k - 1] - knots[i]
    denom2 = knots[i + k] - knots[i + 1]
    
    term1 = 0.0
    term2 = 0.0
    
    if denom1 != 0:
        term1 = ((t - knots[i]) / denom1) * cox_de_boor_basis(i, k - 1, t, knots)
    
    if denom2 != 0:
        term2 = ((knots[i + k] - t) / denom2) * cox_de_boor_basis(i + 1, k - 1, t, knots)
    
    return term1 + term2


def bspline_point(control_points, t, k, knots):
    """
    使用Cox-de Boor算法计算B样条曲线上的点
    P(t) = Σ N_{i,k}(t) * P_i
    
    参数:
        control_points: 控制点列表 [(x, y), ...]
        t: 参数值
        k: 阶数(次数+1)，通常为4(三次B样条)
        knots: 节点向量
    返回:
        (x, y) 曲线上的点坐标
    """
    n = len(control_points)
    x = 0.0
    y = 0.0
    
    for i in range(n):
        basis = cox_de_boor_basis(i, k, t, knots)
        x += basis * control_points[i][0]
        y += basis * control_points[i][1]
    
    return (x, y)


def generate_uniform_knots(n, k):
    """
    生成均匀节点向量
    
    参数:
        n: 控制点数量
        k: 阶数
    返回:
        节点向量列表
    """
    knots = []
    m = n + k  # 节点向量长度
    for i in range(m):
        knots.append(float(i))
    return knots


def generate_open_uniform_knots(n, k):
    """
    生成开放均匀节点向量（首末节点重复度为k）
    
    参数:
        n: 控制点数量
        k: 阶数
    返回:
        节点向量列表
    """
    knots = []
    m = n + k  # 节点向量长度
    
    # 前k个节点为0
    for i in range(k):
        knots.append(0.0)
    
    # 中间节点均匀分布
    for i in range(1, n - k + 1):
        knots.append(float(i))
    
    # 后k个节点为最大值
    max_val = float(n - k + 1)
    for i in range(k):
        knots.append(max_val)
    
    return knots


class ParametricBezierCurve(Shape):
    """
    参数化Bézier曲线类
    支持两种算法：de Casteljau 和 Bernstein基函数
    """
    
    def __init__(self, control_points=None, algorithm="de_casteljau"):
        super().__init__()
        self.shape_type = 'parametric_bezier'
        self.control_points = control_points if control_points else []
        self.algorithm = algorithm  # "de_casteljau" 或 "bernstein"
        self.curve_points = []  # 缓存的曲线点
        self.show_control_polygon = True  # 显示控制多边形
        self.dragging_point_index = -1  # 正在拖拽的控制点索引
        self.sample_rate = 100  # 采样率
        self.finished = False  # 是否已完成绘制
        
    def add_control_point(self, point):
        """添加控制点"""
        self.control_points.append((point.x(), point.y()))
        self._generate_curve()
        
    def update_control_point(self, index, point):
        """更新控制点位置"""
        if 0 <= index < len(self.control_points):
            # 将屏幕坐标转换回原始坐标系
            original_pos = self._inverse_transform_point(point.x(), point.y())
            self.control_points[index] = original_pos
            self._generate_curve()
            
    def _generate_curve(self):
        """生成曲线上的采样点"""
        if len(self.control_points) < 2:
            self.curve_points = []
            return
        
        self.curve_points = []
        steps = self.sample_rate
        
        for i in range(steps + 1):
            t = i / steps
            if self.algorithm == "de_casteljau":
                point = de_casteljau(self.control_points, t)
            else:  # bernstein
                point = bezier_point_bernstein(self.control_points, t)
            self.curve_points.append(point)
    
    def draw(self, painter):
        """绘制Bézier曲线"""
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 只在选中或绘制中时显示控制多边形
        show_controls = self.selected or not self.finished
        
        # 绘制控制多边形（虚线）
        if self.show_control_polygon and len(self.control_points) >= 2 and show_controls:
            pen = QPen(QColor("#808080"))
            pen.setWidth(1)
            pen.setDashPattern([5, 5])
            painter.setPen(pen)
            
            for i in range(len(self.control_points) - 1):
                p1 = QPointF(self.control_points[i][0], self.control_points[i][1])
                p2 = QPointF(self.control_points[i + 1][0], self.control_points[i + 1][1])
                painter.drawLine(p1, p2)
        
        # 绘制曲线
        if len(self.curve_points) > 1:
            self.setup_painter(painter)
            
            for i in range(len(self.curve_points) - 1):
                p1 = QPointF(self.curve_points[i][0], self.curve_points[i][1])
                p2 = QPointF(self.curve_points[i + 1][0], self.curve_points[i + 1][1])
                painter.drawLine(p1, p2)
        
        # 只在选中或绘制中时显示控制点
        if not show_controls:
            # 恢复painter状态
            if transform_applied:
                painter.restore()
            return
        
        # 绘制控制点
        for i, cp in enumerate(self.control_points):
            if i == self.dragging_point_index:
                painter.setBrush(QBrush(QColor("#ff8800")))
            else:
                painter.setBrush(QBrush(QColor("#0080ff")))
            
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.drawEllipse(QPointF(cp[0], cp[1]), 5, 5)
        
        # 恢复painter状态
        if transform_applied:
            painter.restore()
        
        # 如果被选中，绘制选择标记
        if self.selected:
            self.draw_selection_handles(painter)
    
    def draw_selection_handles(self, painter):
        """绘制选择控制点"""
        pen = QPen(QColor("#00ff00"))
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(QBrush())
        
        bounds = self.get_bounds()
        painter.drawRect(bounds)
    
    def is_hit(self, point):
        """检查点是否在曲线上"""
        # 首先检查是否点击了控制点
        for cp in self.control_points:
            dist = math.sqrt((point.x() - cp[0]) ** 2 + (point.y() - cp[1]) ** 2)
            if dist <= 8:
                return True
        
        # 检查是否在曲线上
        tolerance = max(8, self.line_width + 5)
        for cp in self.curve_points:
            dist = math.sqrt((point.x() - cp[0]) ** 2 + (point.y() - cp[1]) ** 2)
            if dist <= tolerance:
                return True
        
        return False
    
    def _transform_point(self, x, y):
        """应用旋转和缩放变换到点坐标"""
        if self.rotation == 0 and self.scale_x == 1.0 and self.scale_y == 1.0:
            return (x, y)
        
        # 获取边界中心点
        bounds = self.get_bounds()
        center_x = bounds.x() + bounds.width() / 2
        center_y = bounds.y() + bounds.height() / 2
        
        # 相对于中心点的坐标
        rel_x = x - center_x
        rel_y = y - center_y
        
        # 应用旋转
        if self.rotation != 0:
            angle_rad = math.radians(self.rotation)
            cos_a = math.cos(angle_rad)
            sin_a = math.sin(angle_rad)
            new_x = rel_x * cos_a - rel_y * sin_a
            new_y = rel_x * sin_a + rel_y * cos_a
            rel_x, rel_y = new_x, new_y
        
        # 应用缩放
        rel_x *= self.scale_x
        rel_y *= self.scale_y
        
        # 转换回全局坐标
        return (rel_x + center_x, rel_y + center_y)
    
    def _inverse_transform_point(self, x, y):
        """应用逆变换到点坐标（从屏幕坐标到原始坐标）"""
        if self.rotation == 0 and self.scale_x == 1.0 and self.scale_y == 1.0:
            return (x, y)
        
        # 获取边界中心点
        bounds = self.get_bounds()
        center_x = bounds.x() + bounds.width() / 2
        center_y = bounds.y() + bounds.height() / 2
        
        # 相对于中心点的坐标
        rel_x = x - center_x
        rel_y = y - center_y
        
        # 应用逆缩放
        if self.scale_x != 0:
            rel_x /= self.scale_x
        if self.scale_y != 0:
            rel_y /= self.scale_y
        
        # 应用逆旋转
        if self.rotation != 0:
            angle_rad = math.radians(-self.rotation)  # 负角度为逆旋转
            cos_a = math.cos(angle_rad)
            sin_a = math.sin(angle_rad)
            new_x = rel_x * cos_a - rel_y * sin_a
            new_y = rel_x * sin_a + rel_y * cos_a
            rel_x, rel_y = new_x, new_y
        
        # 转换回全局坐标
        return (rel_x + center_x, rel_y + center_y)
    
    def hit_control_point(self, point):
        """检查是否点击了控制点，返回控制点索引"""
        for i, cp in enumerate(self.control_points):
            # 将控制点坐标转换到屏幕坐标系
            transformed_cp = self._transform_point(cp[0], cp[1])
            dist = math.sqrt((point.x() - transformed_cp[0]) ** 2 + (point.y() - transformed_cp[1]) ** 2)
            if dist <= 8:
                return i
        return -1
    
    def get_bounds(self):
        """获取边界矩形"""
        if not self.control_points:
            return QRectF(0, 0, 0, 0)
        
        xs = [p[0] for p in self.control_points]
        ys = [p[1] for p in self.control_points]
        
        min_x = min(xs)
        max_x = max(xs)
        min_y = min(ys)
        max_y = max(ys)
        
        margin = 10
        return QRectF(min_x - margin, min_y - margin,
                     max_x - min_x + 2 * margin, max_y - min_y + 2 * margin)
    
    def move(self, dx, dy):
        """移动曲线"""
        for i in range(len(self.control_points)):
            x, y = self.control_points[i]
            self.control_points[i] = (x + dx, y + dy)
        self._generate_curve()
    
    def update_points(self, new_point):
        """添加新点（在绘制过程中）"""
        self.add_control_point(new_point)
    
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "parametric_bezier",
            "control_points": self.control_points,
            "algorithm": self.algorithm,
            "properties": self.get_properties()
        }
    
    @classmethod
    def from_dict(cls, data):
        """从字典创建曲线"""
        curve = cls(data["control_points"], data.get("algorithm", "de_casteljau"))
        curve.set_properties(data["properties"])
        curve._generate_curve()
        return curve


class BSplineCurve(Shape):
    """
    B样条曲线类
    使用Cox-de Boor递归算法
    """
    
    def __init__(self, control_points=None, degree=3):
        super().__init__()
        self.shape_type = 'bspline'
        self.control_points = control_points if control_points else []
        self.degree = degree  # 次数（阶数k = degree + 1）
        self.k = degree + 1  # 阶数
        self.knots = []  # 节点向量
        self.curve_points = []  # 缓存的曲线点
        self.show_control_polygon = True
        self.dragging_point_index = -1
        self.sample_rate = 100
        self.knot_type = "open_uniform"  # "uniform" 或 "open_uniform"
        self.finished = False  # 是否已完成绘制
        
    def add_control_point(self, point):
        """添加控制点"""
        self.control_points.append((point.x(), point.y()))
        self._update_knots()
        self._generate_curve()
        
    def update_control_point(self, index, point):
        """更新控制点位置"""
        if 0 <= index < len(self.control_points):
            # 将屏幕坐标转换回原始坐标系
            original_pos = self._inverse_transform_point(point.x(), point.y())
            self.control_points[index] = original_pos
            self._generate_curve()
            
    def _update_knots(self):
        """更新节点向量"""
        n = len(self.control_points)
        if n < self.k:
            self.knots = []
            return
        
        if self.knot_type == "open_uniform":
            self.knots = generate_open_uniform_knots(n, self.k)
        else:
            self.knots = generate_uniform_knots(n, self.k)
    
    def _generate_curve(self):
        """生成B样条曲线上的采样点"""
        if len(self.control_points) < self.k:
            self.curve_points = []
            return
        
        self.curve_points = []
        
        # 确定参数范围
        if self.knot_type == "open_uniform":
            t_min = self.knots[self.k - 1]
            t_max = self.knots[len(self.control_points)]
        else:
            t_min = self.knots[self.k - 1]
            t_max = self.knots[len(self.control_points)]
        
        # 采样
        steps = self.sample_rate
        for i in range(steps + 1):
            # 确保最后一个点在范围内
            if i == steps:
                t = t_max - 0.0001
            else:
                t = t_min + (t_max - t_min) * i / steps
            
            try:
                point = bspline_point(self.control_points, t, self.k, self.knots)
                self.curve_points.append(point)
            except:
                pass
    
    def draw(self, painter):
        """绘制B样条曲线"""
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 只在选中或绘制中时显示控制多边形
        show_controls = self.selected or not self.finished
        
        # 绘制控制多边形（虚线）
        if self.show_control_polygon and len(self.control_points) >= 2 and show_controls:
            pen = QPen(QColor("#808080"))
            pen.setWidth(1)
            pen.setDashPattern([5, 5])
            painter.setPen(pen)
            
            for i in range(len(self.control_points) - 1):
                p1 = QPointF(self.control_points[i][0], self.control_points[i][1])
                p2 = QPointF(self.control_points[i + 1][0], self.control_points[i + 1][1])
                painter.drawLine(p1, p2)
        
        # 绘制曲线
        if len(self.curve_points) > 1:
            self.setup_painter(painter)
            
            for i in range(len(self.curve_points) - 1):
                p1 = QPointF(self.curve_points[i][0], self.curve_points[i][1])
                p2 = QPointF(self.curve_points[i + 1][0], self.curve_points[i + 1][1])
                painter.drawLine(p1, p2)
        
        # 只在选中或绘制中时显示控制点
        if not show_controls:
            # 恢复painter状态
            if transform_applied:
                painter.restore()
            return
        
        # 绘制控制点
        for i, cp in enumerate(self.control_points):
            if i == self.dragging_point_index:
                painter.setBrush(QBrush(QColor("#ff8800")))
            else:
                painter.setBrush(QBrush(QColor("#ff0080")))
            
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.drawEllipse(QPointF(cp[0], cp[1]), 5, 5)
        
        # 恢复painter状态
        if transform_applied:
            painter.restore()
        
        # 如果被选中，绘制选择标记
        if self.selected:
            self.draw_selection_handles(painter)
    
    def draw_selection_handles(self, painter):
        """绘制选择控制点"""
        pen = QPen(QColor("#00ff00"))
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(QBrush())
        
        bounds = self.get_bounds()
        painter.drawRect(bounds)
    
    def is_hit(self, point):
        """检查点是否在曲线上"""
        # 首先检查是否点击了控制点
        for cp in self.control_points:
            dist = math.sqrt((point.x() - cp[0]) ** 2 + (point.y() - cp[1]) ** 2)
            if dist <= 8:
                return True
        
        # 检查是否在曲线上
        tolerance = max(8, self.line_width + 5)
        for cp in self.curve_points:
            dist = math.sqrt((point.x() - cp[0]) ** 2 + (point.y() - cp[1]) ** 2)
            if dist <= tolerance:
                return True
        
        return False
    
    def _transform_point(self, x, y):
        """应用旋转和缩放变换到点坐标"""
        if self.rotation == 0 and self.scale_x == 1.0 and self.scale_y == 1.0:
            return (x, y)
        
        # 获取边界中心点
        bounds = self.get_bounds()
        center_x = bounds.x() + bounds.width() / 2
        center_y = bounds.y() + bounds.height() / 2
        
        # 相对于中心点的坐标
        rel_x = x - center_x
        rel_y = y - center_y
        
        # 应用旋转
        if self.rotation != 0:
            angle_rad = math.radians(self.rotation)
            cos_a = math.cos(angle_rad)
            sin_a = math.sin(angle_rad)
            new_x = rel_x * cos_a - rel_y * sin_a
            new_y = rel_x * sin_a + rel_y * cos_a
            rel_x, rel_y = new_x, new_y
        
        # 应用缩放
        rel_x *= self.scale_x
        rel_y *= self.scale_y
        
        # 转换回全局坐标
        return (rel_x + center_x, rel_y + center_y)
    
    def _inverse_transform_point(self, x, y):
        """应用逆变换到点坐标（从屏幕坐标到原始坐标）"""
        if self.rotation == 0 and self.scale_x == 1.0 and self.scale_y == 1.0:
            return (x, y)
        
        # 获取边界中心点
        bounds = self.get_bounds()
        center_x = bounds.x() + bounds.width() / 2
        center_y = bounds.y() + bounds.height() / 2
        
        # 相对于中心点的坐标
        rel_x = x - center_x
        rel_y = y - center_y
        
        # 应用逆缩放
        if self.scale_x != 0:
            rel_x /= self.scale_x
        if self.scale_y != 0:
            rel_y /= self.scale_y
        
        # 应用逆旋转
        if self.rotation != 0:
            angle_rad = math.radians(-self.rotation)  # 负角度为逆旋转
            cos_a = math.cos(angle_rad)
            sin_a = math.sin(angle_rad)
            new_x = rel_x * cos_a - rel_y * sin_a
            new_y = rel_x * sin_a + rel_y * cos_a
            rel_x, rel_y = new_x, new_y
        
        # 转换回全局坐标
        return (rel_x + center_x, rel_y + center_y)
    
    def hit_control_point(self, point):
        """检查是否点击了控制点，返回控制点索引"""
        for i, cp in enumerate(self.control_points):
            # 将控制点坐标转换到屏幕坐标系
            transformed_cp = self._transform_point(cp[0], cp[1])
            dist = math.sqrt((point.x() - transformed_cp[0]) ** 2 + (point.y() - transformed_cp[1]) ** 2)
            if dist <= 8:
                return i
        return -1
    
    def get_bounds(self):
        """获取边界矩形"""
        if not self.control_points:
            return QRectF(0, 0, 0, 0)
        
        xs = [p[0] for p in self.control_points]
        ys = [p[1] for p in self.control_points]
        
        min_x = min(xs)
        max_x = max(xs)
        min_y = min(ys)
        max_y = max(ys)
        
        margin = 10
        return QRectF(min_x - margin, min_y - margin,
                     max_x - min_x + 2 * margin, max_y - min_y + 2 * margin)
    
    def move(self, dx, dy):
        """移动曲线"""
        for i in range(len(self.control_points)):
            x, y = self.control_points[i]
            self.control_points[i] = (x + dx, y + dy)
        self._generate_curve()
    
    def update_points(self, new_point):
        """添加新点（在绘制过程中）"""
        self.add_control_point(new_point)
    
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "bspline",
            "control_points": self.control_points,
            "degree": self.degree,
            "knot_type": self.knot_type,
            "properties": self.get_properties()
        }
    
    @classmethod
    def from_dict(cls, data):
        """从字典创建曲线"""
        curve = cls(data["control_points"], data.get("degree", 3))
        curve.knot_type = data.get("knot_type", "open_uniform")
        curve.set_properties(data["properties"])
        curve._update_knots()
        curve._generate_curve()
        return curve
