"""
图形类定义
包含所有基本图形的实现
"""

import math
import json
from abc import ABC, abstractmethod
from PyQt6.QtCore import QPointF, QRectF
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QPolygonF


class Shape(ABC):
    """图形基类"""
    
    def __init__(self):
        # 基本图形属性
        self.line_color = QColor("#000000")
        self.fill_color = QColor("#ffffff")
        self.line_width = 2
        self.line_style = "solid"
        self.fill_enabled = False
        
        # 高级属性 - 阴影效果
        self.shadow_enabled = False
        self.shadow_color = QColor("#808080")
        self.shadow_offset_x = 3
        self.shadow_offset_y = 3
        self.shadow_blur = 5
        
        # 高级属性 - 渐变效果
        self.gradient_enabled = False
        self.gradient_type = "线性渐变"  # "线性渐变" 或 "径向渐变"
        self.gradient_start_color = QColor("#ffffff")
        self.gradient_end_color = QColor("#000000")
        
        # 变换属性
        self.fill_opacity = 1.0  # 填充透明度 (0.0-1.0)
        self.rotation = 0.0      # 旋转角度 (度)
        self.scale_x = 1.0       # X轴缩放
        self.scale_y = 1.0       # Y轴缩放
        
        # 图形状态
        self.selected = False
        self.visible = True
        self.layer_id = 1  # 默认图层ID
        
    def set_properties(self, properties):
        """设置图形属性"""
        # 基本属性
        if "line_color" in properties:
            self.line_color = QColor(properties["line_color"])
        if "fill_color" in properties:
            self.fill_color = QColor(properties["fill_color"])
        if "line_width" in properties:
            self.line_width = properties["line_width"]
        if "line_style" in properties:
            self.line_style = properties["line_style"]
        if "fill_enabled" in properties:
            self.fill_enabled = properties["fill_enabled"]
            
        # 阴影属性
        if "shadow_enabled" in properties:
            self.shadow_enabled = properties["shadow_enabled"]
        if "shadow_color" in properties:
            self.shadow_color = QColor(properties["shadow_color"])
        if "shadow_offset_x" in properties:
            self.shadow_offset_x = properties["shadow_offset_x"]
        if "shadow_offset_y" in properties:
            self.shadow_offset_y = properties["shadow_offset_y"]
        if "shadow_blur" in properties:
            self.shadow_blur = properties["shadow_blur"]
            
        # 渐变属性
        if "gradient_enabled" in properties:
            self.gradient_enabled = properties["gradient_enabled"]
        if "gradient_type" in properties:
            self.gradient_type = properties["gradient_type"]
        if "gradient_start_color" in properties:
            self.gradient_start_color = QColor(properties["gradient_start_color"])
        if "gradient_end_color" in properties:
            self.gradient_end_color = QColor(properties["gradient_end_color"])
            
        # 变换属性
        if "fill_opacity" in properties:
            self.fill_opacity = properties["fill_opacity"]
        if "rotation" in properties:
            self.rotation = properties["rotation"]
        if "scale_x" in properties:
            self.scale_x = properties["scale_x"]
        if "scale_y" in properties:
            self.scale_y = properties["scale_y"]
            
    def get_properties(self):
        """获取图形属性"""
        return {
            # 基本属性
            "line_color": self.line_color.name(),
            "fill_color": self.fill_color.name(),
            "line_width": self.line_width,
            "line_style": self.line_style,
            "fill_enabled": self.fill_enabled,
            
            # 阴影属性
            "shadow_enabled": self.shadow_enabled,
            "shadow_color": self.shadow_color.name(),
            "shadow_offset_x": self.shadow_offset_x,
            "shadow_offset_y": self.shadow_offset_y,
            "shadow_blur": self.shadow_blur,
            
            # 渐变属性
            "gradient_enabled": self.gradient_enabled,
            "gradient_type": self.gradient_type,
            "gradient_start_color": self.gradient_start_color.name(),
            "gradient_end_color": self.gradient_end_color.name(),
            
            # 变换属性
            "fill_opacity": self.fill_opacity,
            "rotation": self.rotation,
            "scale_x": self.scale_x,
            "scale_y": self.scale_y
        }
        
    @abstractmethod
    def draw(self, painter):
        """绘制图形"""
        pass
        
    @abstractmethod
    def is_hit(self, point):
        """检查点是否在图形上"""
        pass
        
    @abstractmethod
    def get_bounds(self):
        """获取图形边界矩形"""
        pass
        
    @abstractmethod
    def move(self, dx, dy):
        """移动图形"""
        pass
        
    @abstractmethod
    def update_points(self, new_point):
        """在绘制过程中更新点"""
        pass
        
    @abstractmethod
    def to_dict(self):
        """转换为字典格式"""
        pass
        
    @classmethod
    @abstractmethod
    def from_dict(cls, data):
        """从字典创建图形"""
        pass
        
    def setup_painter(self, painter):
        """设置画笔和画刷"""
        # 设置画笔
        pen = QPen(self.line_color)
        pen.setWidth(self.line_width)
        
        # 设置线条样式（支持中文和英文样式名称）
        if self.line_style in ["dash", "虚线"]:
            pen.setDashPattern([5, 5])
        elif self.line_style in ["dot", "点线"]:
            pen.setDashPattern([2, 2])
        elif self.line_style in ["dashdot", "点划线"]:
            pen.setDashPattern([5, 2, 2, 2])
        # 实线样式（默认）不需要设置虚线模式
        # elif self.line_style in ["solid", "实线"]: 
        #     pen.setStyle(Qt.SolidLine)  # 这是默认值
            
        painter.setPen(pen)
        
        # 设置画刷（包括渐变效果和透明度）
        if self.fill_enabled:
            if self.gradient_enabled:
                self.setup_gradient_brush(painter)
            else:
                # 应用填充透明度
                fill_color = QColor(self.fill_color)
                fill_color.setAlphaF(self.fill_opacity)
                brush = QBrush(fill_color)
                painter.setBrush(brush)
        else:
            painter.setBrush(QBrush())
            
    def apply_transform(self, painter):
        """应用变换（旋转和缩放）"""
        if self.rotation != 0 or self.scale_x != 1.0 or self.scale_y != 1.0:
            # 获取形状的中心点
            bounds = self.get_bounds()
            center_x = bounds.x() + bounds.width() / 2
            center_y = bounds.y() + bounds.height() / 2
            
            # 保存当前变换状态
            painter.save()
            
            # 移动到中心点
            painter.translate(center_x, center_y)
            
            # 应用旋转
            if self.rotation != 0:
                painter.rotate(self.rotation)
            
            # 应用缩放
            if self.scale_x != 1.0 or self.scale_y != 1.0:
                painter.scale(self.scale_x, self.scale_y)
            
            # 移回原位置
            painter.translate(-center_x, -center_y)
            
            return True  # 表示应用了变换
        return False  # 表示没有应用变换
            
    def setup_gradient_brush(self, painter):
        """设置渐变画刷"""
        from PyQt6.QtGui import QLinearGradient, QRadialGradient
        
        # 获取图形边界
        bounds = self.get_bounds()
        
        if self.gradient_type == "线性渐变":
            gradient = QLinearGradient(bounds.left(), bounds.top(), 
                                     bounds.right(), bounds.bottom())
            gradient.setColorAt(0, self.gradient_start_color)
            gradient.setColorAt(1, self.gradient_end_color)
            brush = QBrush(gradient)
        else:  # 径向渐变
            center_x = bounds.center().x()
            center_y = bounds.center().y()
            radius = max(bounds.width(), bounds.height()) / 2
            gradient = QRadialGradient(center_x, center_y, radius)
            gradient.setColorAt(0, self.gradient_start_color)
            gradient.setColorAt(1, self.gradient_end_color)
            brush = QBrush(gradient)
            
        painter.setBrush(brush)
            
    def setup_shadow_painter(self, painter):
        """设置阴影画笔和画刷"""
        if not self.shadow_enabled:
            return False
            
        # 设置阴影画笔
        shadow_pen = QPen(self.shadow_color)
        shadow_pen.setWidth(self.line_width)
        
        # 设置阴影线条样式（支持中文和英文样式名称）
        if self.line_style in ["dash", "虚线"]:
            shadow_pen.setDashPattern([5, 5])
        elif self.line_style in ["dot", "点线"]:
            shadow_pen.setDashPattern([2, 2])
        elif self.line_style in ["dashdot", "点划线"]:
            shadow_pen.setDashPattern([5, 2, 2, 2])
            
        painter.setPen(shadow_pen)
        
        # 设置阴影画刷
        if self.fill_enabled:
            shadow_brush = QBrush(self.shadow_color)
            painter.setBrush(shadow_brush)
        else:
            painter.setBrush(QBrush())
            
        return True


class Line(Shape):
    """线条类"""
    
    def __init__(self, x1=0, y1=0, x2=0, y2=0):
        super().__init__()
        self.shape_type = 'line'
        self.start_point = QPointF(x1, y1)
        self.end_point = QPointF(x2, y2)
        
    def draw(self, painter):
        """绘制直线"""
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 绘制阴影（如果启用）
        if self.setup_shadow_painter(painter):
            shadow_start = QPointF(self.start_point.x() + self.shadow_offset_x,
                                 self.start_point.y() + self.shadow_offset_y)
            shadow_end = QPointF(self.end_point.x() + self.shadow_offset_x,
                                self.end_point.y() + self.shadow_offset_y)
            painter.drawLine(shadow_start, shadow_end)
        
        # 绘制主图形
        self.setup_painter(painter)
        painter.drawLine(self.start_point, self.end_point)
        
        # 如果应用了变换，恢复painter状态
        if transform_applied:
            painter.restore()
        
        # 如果被选中，绘制选择标记
        if self.selected:
            self.draw_selection_handles(painter)
            
    def draw_selection_handles(self, painter):
        """绘制选择控制点"""
        pen = QPen(QColor("#0080ff"))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("#ffffff")))
        
        # 绘制起点和终点的控制点
        handle_size = 6
        painter.drawRect(self.start_point.x() - handle_size//2, 
                        self.start_point.y() - handle_size//2,
                        handle_size, handle_size)
        painter.drawRect(self.end_point.x() - handle_size//2, 
                        self.end_point.y() - handle_size//2,
                        handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在直线上"""
        # 计算点到线段的距离
        tolerance = max(5, self.line_width + 2)
        
        # 线段长度
        line_length = math.sqrt((self.end_point.x() - self.start_point.x())**2 + 
                               (self.end_point.y() - self.start_point.y())**2)
        
        if line_length == 0:
            # 起点和终点重合
            return math.sqrt((point.x() - self.start_point.x())**2 + 
                           (point.y() - self.start_point.y())**2) <= tolerance
        
        # 计算点到直线的距离
        A = self.end_point.y() - self.start_point.y()
        B = self.start_point.x() - self.end_point.x()
        C = self.end_point.x() * self.start_point.y() - self.start_point.x() * self.end_point.y()
        
        distance = abs(A * point.x() + B * point.y() + C) / math.sqrt(A*A + B*B)
        
        if distance > tolerance:
            return False
            
        # 检查点是否在线段范围内
        dot_product = ((point.x() - self.start_point.x()) * (self.end_point.x() - self.start_point.x()) +
                      (point.y() - self.start_point.y()) * (self.end_point.y() - self.start_point.y()))
        
        if dot_product < 0 or dot_product > line_length * line_length:
            return False
            
        return True
        
    def get_bounds(self):
        """获取边界矩形"""
        min_x = min(self.start_point.x(), self.end_point.x())
        max_x = max(self.start_point.x(), self.end_point.x())
        min_y = min(self.start_point.y(), self.end_point.y())
        max_y = max(self.start_point.y(), self.end_point.y())
        
        # 考虑线宽
        margin = self.line_width / 2
        return QRectF(min_x - margin, min_y - margin, 
                     max_x - min_x + 2*margin, max_y - min_y + 2*margin)
        
    def move(self, dx, dy):
        """移动直线"""
        self.start_point += QPointF(dx, dy)
        self.end_point += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """更新终点"""
        self.end_point = new_point
        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "line",
            "start_point": [self.start_point.x(), self.start_point.y()],
            "end_point": [self.end_point.x(), self.end_point.y()],
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建直线"""
        line = cls(data["start_point"][0], data["start_point"][1],
                  data["end_point"][0], data["end_point"][1])
        line.set_properties(data["properties"])
        return line


class Rectangle(Shape):
    """矩形类"""
    
    def __init__(self, x1=0, y1=0, x2=0, y2=0):
        super().__init__()
        self.shape_type = 'rectangle'
        self.start_point = QPointF(x1, y1)
        self.end_point = QPointF(x2, y2)
        
    def draw(self, painter):
        """绘制矩形"""
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 计算矩形参数
        x = min(self.start_point.x(), self.end_point.x())
        y = min(self.start_point.y(), self.end_point.y())
        width = abs(self.end_point.x() - self.start_point.x())
        height = abs(self.end_point.y() - self.start_point.y())
        
        rect = QRectF(x, y, width, height)
        
        # 绘制阴影（如果启用）
        if self.setup_shadow_painter(painter):
            shadow_rect = QRectF(x + self.shadow_offset_x, y + self.shadow_offset_y, width, height)
            painter.drawRect(shadow_rect)
        
        # 绘制主图形
        self.setup_painter(painter)
        painter.drawRect(rect)
        
        # 如果应用了变换，恢复painter状态
        if transform_applied:
            painter.restore()
        
        # 如果被选中，绘制选择标记
        if self.selected:
            self.draw_selection_handles(painter)
            
    def draw_selection_handles(self, painter):
        """绘制选择控制点"""
        pen = QPen(QColor("#0080ff"))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("#ffffff")))
        
        rect = self.get_bounds()
        handle_size = 6
        
        # 绘制四个角的控制点
        handles = [
            (rect.left(), rect.top()),
            (rect.right(), rect.top()),
            (rect.left(), rect.bottom()),
            (rect.right(), rect.bottom())
        ]
        
        for x, y in handles:
            painter.drawRect(x - handle_size//2, y - handle_size//2,
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在矩形上"""
        rect = self.get_bounds()
        
        if self.fill_enabled:
            # 如果有填充，检查点是否在矩形内
            return rect.contains(point)
        else:
            # 如果没有填充，检查点是否在边框上
            tolerance = max(5, self.line_width + 2)
            
            # 检查是否在边框附近
            return (rect.contains(point) and 
                   (point.x() <= rect.left() + tolerance or
                    point.x() >= rect.right() - tolerance or
                    point.y() <= rect.top() + tolerance or
                    point.y() >= rect.bottom() - tolerance))
        
    def get_bounds(self):
        """获取边界矩形"""
        x = min(self.start_point.x(), self.end_point.x())
        y = min(self.start_point.y(), self.end_point.y())
        width = abs(self.end_point.x() - self.start_point.x())
        height = abs(self.end_point.y() - self.start_point.y())
        
        # 考虑线宽
        margin = self.line_width / 2
        return QRectF(x - margin, y - margin, 
                     width + 2*margin, height + 2*margin)
        
    def move(self, dx, dy):
        """移动矩形"""
        self.start_point += QPointF(dx, dy)
        self.end_point += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """更新终点"""
        self.end_point = new_point
        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "rectangle",
            "start_point": [self.start_point.x(), self.start_point.y()],
            "end_point": [self.end_point.x(), self.end_point.y()],
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建矩形"""
        rect = cls(data["start_point"][0], data["start_point"][1],
                  data["end_point"][0], data["end_point"][1])
        rect.set_properties(data["properties"])
        return rect


class Circle(Shape):
    """圆形类"""
    
    def __init__(self, center_x=0, center_y=0, radius=0):
        super().__init__()
        self.shape_type = 'circle'
        self.center = QPointF(center_x, center_y)
        self.radius = radius
        
    def draw(self, painter):
        """绘制圆形"""
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 绘制阴影（如果启用）
        if self.setup_shadow_painter(painter):
            shadow_center = QPointF(self.center.x() + self.shadow_offset_x, 
                                  self.center.y() + self.shadow_offset_y)
            painter.drawEllipse(shadow_center, self.radius, self.radius)
        
        # 绘制主图形
        self.setup_painter(painter)
        painter.drawEllipse(self.center, self.radius, self.radius)
        
        # 如果应用了变换，恢复painter状态
        if transform_applied:
            painter.restore()
        
        # 如果被选中，绘制选择标记
        if self.selected:
            self.draw_selection_handles(painter)
            
    def draw_selection_handles(self, painter):
        """绘制选择控制点"""
        pen = QPen(QColor("#0080ff"))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("#ffffff")))
        
        handle_size = 6
        
        # 绘制四个方向的控制点
        handles = [
            (self.center.x(), self.center.y() - self.radius),  # 上
            (self.center.x(), self.center.y() + self.radius),  # 下
            (self.center.x() - self.radius, self.center.y()),  # 左
            (self.center.x() + self.radius, self.center.y())   # 右
        ]
        
        for x, y in handles:
            painter.drawRect(x - handle_size//2, y - handle_size//2,
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在圆形上"""
        distance = math.sqrt((point.x() - self.center.x())**2 + 
                           (point.y() - self.center.y())**2)
        
        if self.fill_enabled:
            # 如果有填充，检查点是否在圆内
            return distance <= self.radius
        else:
            # 如果没有填充，检查点是否在圆周上
            tolerance = max(5, self.line_width + 2)
            return abs(distance - self.radius) <= tolerance
        
    def get_bounds(self):
        """获取边界矩形"""
        margin = self.line_width / 2
        return QRectF(self.center.x() - self.radius - margin,
                     self.center.y() - self.radius - margin,
                     2 * (self.radius + margin),
                     2 * (self.radius + margin))
        
    def move(self, dx, dy):
        """移动圆形"""
        self.center += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """更新半径"""
        self.radius = math.sqrt((new_point.x() - self.center.x())**2 + 
                               (new_point.y() - self.center.y())**2)
        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "circle",
            "center": [self.center.x(), self.center.y()],
            "radius": self.radius,
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建圆形"""
        circle = cls(data["center"][0], data["center"][1], data["radius"])
        circle.set_properties(data["properties"])
        return circle


class Polygon(Shape):
    """多边形类"""
    
    def __init__(self, points=None):
        super().__init__()
        self.shape_type = 'polygon'
        self.points = points if points else []
        
    def add_point(self, point):
        """添加点"""
        self.points.append(QPointF(point.x(), point.y()))
        
    def draw(self, painter):
        """绘制多边形"""
        if len(self.points) < 2:
            return
        
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 绘制阴影（如果启用）
        if self.setup_shadow_painter(painter):
            if len(self.points) == 2:
                # 只有两个点时绘制直线阴影
                shadow_start = QPointF(self.points[0].x() + self.shadow_offset_x,
                                     self.points[0].y() + self.shadow_offset_y)
                shadow_end = QPointF(self.points[1].x() + self.shadow_offset_x,
                                   self.points[1].y() + self.shadow_offset_y)
                painter.drawLine(shadow_start, shadow_end)
            else:
                # 多于两个点时绘制多边形阴影
                shadow_points = [QPointF(p.x() + self.shadow_offset_x, p.y() + self.shadow_offset_y) 
                               for p in self.points]
                shadow_polygon = QPolygonF(shadow_points)
                painter.drawPolygon(shadow_polygon)
        
        # 绘制主图形
        self.setup_painter(painter)
        
        if len(self.points) == 2:
            # 只有两个点时绘制直线
            painter.drawLine(self.points[0], self.points[1])
        else:
            # 多于两个点时绘制多边形
            polygon = QPolygonF(self.points)
            painter.drawPolygon(polygon)
        
        # 如果应用了变换，恢复painter状态
        if transform_applied:
            painter.restore()
        
        # 如果被选中，绘制选择标记
        if self.selected:
            self.draw_selection_handles(painter)
            
    def draw_selection_handles(self, painter):
        """绘制选择控制点"""
        pen = QPen(QColor("#0080ff"))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("#ffffff")))
        
        handle_size = 6
        
        # 绘制每个顶点的控制点
        for point in self.points:
            painter.drawRect(point.x() - handle_size//2, 
                           point.y() - handle_size//2,
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在多边形上"""
        if len(self.points) < 3:
            return False
            
        polygon = QPolygonF(self.points)
        
        if self.fill_enabled:
            # 如果有填充，检查点是否在多边形内
            return polygon.containsPoint(point, 1)  # 1 表示 Qt.OddEvenFill
        else:
            # 如果没有填充，检查点是否在边上
            tolerance = max(5, self.line_width + 2)
            
            for i in range(len(self.points)):
                p1 = self.points[i]
                p2 = self.points[(i + 1) % len(self.points)]
                
                # 检查点到线段的距离
                if self._point_to_line_distance(point, p1, p2) <= tolerance:
                    return True
                    
            return False
            
    def _point_to_line_distance(self, point, line_start, line_end):
        """计算点到线段的距离"""
        A = line_end.y() - line_start.y()
        B = line_start.x() - line_end.x()
        C = line_end.x() * line_start.y() - line_start.x() * line_end.y()
        
        line_length = math.sqrt(A*A + B*B)
        if line_length == 0:
            return math.sqrt((point.x() - line_start.x())**2 + 
                           (point.y() - line_start.y())**2)
        
        distance = abs(A * point.x() + B * point.y() + C) / line_length
        
        # 检查点是否在线段范围内
        dot_product = ((point.x() - line_start.x()) * (line_end.x() - line_start.x()) +
                      (point.y() - line_start.y()) * (line_end.y() - line_start.y()))
        
        line_length_sq = (line_end.x() - line_start.x())**2 + (line_end.y() - line_start.y())**2
        
        if dot_product < 0 or dot_product > line_length_sq:
            # 点在线段延长线上，计算到端点的距离
            dist_to_start = math.sqrt((point.x() - line_start.x())**2 + 
                                    (point.y() - line_start.y())**2)
            dist_to_end = math.sqrt((point.x() - line_end.x())**2 + 
                                  (point.y() - line_end.y())**2)
            return min(dist_to_start, dist_to_end)
            
        return distance
        
    def get_bounds(self):
        """获取边界矩形"""
        if not self.points:
            return QRectF()
            
        min_x = min(p.x() for p in self.points)
        max_x = max(p.x() for p in self.points)
        min_y = min(p.y() for p in self.points)
        max_y = max(p.y() for p in self.points)
        
        margin = self.line_width / 2
        return QRectF(min_x - margin, min_y - margin,
                     max_x - min_x + 2*margin, max_y - min_y + 2*margin)
        
    def move(self, dx, dy):
        """移动多边形"""
        for i in range(len(self.points)):
            self.points[i] += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """添加新点"""
        self.add_point(new_point)
        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "polygon",
            "points": [[p.x(), p.y()] for p in self.points],
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建多边形"""
        points = [QPointF(p[0], p[1]) for p in data["points"]]
        polygon = cls(points)
        polygon.set_properties(data["properties"])
        return polygon


def create_shape_from_dict(data):
    """从字典数据创建图形对象"""
    shape_type = data.get("type")
    
    shape_classes = {
        "line": Line,
        "rectangle": Rectangle,
        "circle": Circle,
        "polygon": Polygon
    }
    
    if shape_type in shape_classes:
        return shape_classes[shape_type].from_dict(data)
    else:
        raise ValueError(f"Unknown shape type: {shape_type}")