"""
图形类定义
包含所有基本图形的实现
"""

import math
import json
from abc import ABC, abstractmethod
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QPolygonF, QFont, QFontMetrics, QPainterPath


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
    
    def inverse_transform_point(self, point):
        """
        将屏幕坐标转换为原始坐标系（应用逆变换）
        用于在旋转/缩放后正确检测点击
        
        参数:
            point: QPointF 鼠标点击位置
        返回:
            QPointF 变换后的点
        """
        if self.rotation == 0 and self.scale_x == 1.0 and self.scale_y == 1.0:
            return point
        
        import math
        
        # 获取形状的中心点
        bounds = self.get_bounds()
        center_x = bounds.x() + bounds.width() / 2
        center_y = bounds.y() + bounds.height() / 2
        
        # 相对于中心点的坐标
        rel_x = point.x() - center_x
        rel_y = point.y() - center_y
        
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
        return QPointF(rel_x + center_x, rel_y + center_y)
            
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
        
    def draw_blurred_shadow(self, painter, draw_func, *args):
        """绘制模糊阴影效果"""
        if not self.shadow_enabled or self.shadow_blur <= 0:
            return
            
        # 保存当前画笔状态
        original_pen = painter.pen()
        original_brush = painter.brush()
        
        # 计算模糊层数和透明度
        blur_layers = max(1, self.shadow_blur)
        base_alpha = self.shadow_color.alpha()
        layer_alpha = max(10, base_alpha // blur_layers)
        
        # 绘制多层阴影来模拟模糊效果
        for i in range(blur_layers):
            # 计算当前层的偏移和透明度
            layer_offset_x = self.shadow_offset_x + (i - blur_layers // 2) * 0.5
            layer_offset_y = self.shadow_offset_y + (i - blur_layers // 2) * 0.5
            
            # 设置当前层的颜色（透明度递减）
            layer_color = QColor(self.shadow_color)
            layer_color.setAlpha(layer_alpha * (blur_layers - i) // blur_layers)
            
            # 设置画笔和画刷
            shadow_pen = QPen(layer_color)
            shadow_pen.setWidth(self.line_width)
            painter.setPen(shadow_pen)
            
            if self.fill_enabled:
                shadow_brush = QBrush(layer_color)
                painter.setBrush(shadow_brush)
            else:
                painter.setBrush(QBrush())
            
            # 绘制当前层的阴影
            painter.save()
            painter.translate(layer_offset_x, layer_offset_y)
            draw_func(painter, *args)
            painter.restore()
        
        # 恢复原始画笔状态
        painter.setPen(original_pen)
        painter.setBrush(original_brush)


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
        
        # 绘制模糊阴影（如果启用）
        if self.shadow_enabled:
            def draw_line_shadow(p, start, end):
                p.drawLine(start, end)
            self.draw_blurred_shadow(painter, draw_line_shadow, self.start_point, self.end_point)
        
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
        painter.drawRect(int(self.start_point.x() - handle_size//2), 
                        int(self.start_point.y() - handle_size//2),
                        handle_size, handle_size)
        painter.drawRect(int(self.end_point.x() - handle_size//2), 
                        int(self.end_point.y() - handle_size//2),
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
        
        # 绘制模糊阴影（如果启用）
        if self.shadow_enabled:
            def draw_rect_shadow(p, r):
                p.drawRect(r)
            self.draw_blurred_shadow(painter, draw_rect_shadow, rect)
        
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
            painter.drawRect(int(x - handle_size//2), int(y - handle_size//2),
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
        
        # 绘制模糊阴影（如果启用）
        if self.shadow_enabled:
            def draw_circle_shadow(p, center, radius):
                p.drawEllipse(center, radius, radius)
            self.draw_blurred_shadow(painter, draw_circle_shadow, self.center, self.radius)
        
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
            painter.drawRect(int(x - handle_size//2), int(y - handle_size//2),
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
            painter.drawRect(int(point.x() - handle_size//2), 
                           int(point.y() - handle_size//2),
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在多边形上"""
        if len(self.points) < 3:
            return False
            
        polygon = QPolygonF(self.points)
        
        if self.fill_enabled:
            # 如果有填充，检查点是否在多边形内
            return polygon.containsPoint(point, Qt.FillRule.OddEvenFill)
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


class Ellipse(Shape):
    """椭圆类"""
    
    def __init__(self, x1=0, y1=0, x2=0, y2=0):
        super().__init__()
        self.shape_type = 'ellipse'
        self.start_point = QPointF(x1, y1)
        self.end_point = QPointF(x2, y2)
        
    def draw(self, painter):
        """绘制椭圆"""
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 计算椭圆参数
        x = min(self.start_point.x(), self.end_point.x())
        y = min(self.start_point.y(), self.end_point.y())
        width = abs(self.end_point.x() - self.start_point.x())
        height = abs(self.end_point.y() - self.start_point.y())
        
        rect = QRectF(x, y, width, height)
        
        # 绘制模糊阴影（如果启用）
        if self.shadow_enabled:
            def draw_ellipse_shadow(p, r):
                p.drawEllipse(r)
            self.draw_blurred_shadow(painter, draw_ellipse_shadow, rect)
        
        # 绘制主图形
        self.setup_painter(painter)
        painter.drawEllipse(rect)
        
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
        
        # 绘制四个角和四个边中点的控制点
        handles = [
            (rect.left(), rect.top()),                    # 左上角
            (rect.right(), rect.top()),                   # 右上角
            (rect.left(), rect.bottom()),                 # 左下角
            (rect.right(), rect.bottom()),                # 右下角
            (rect.center().x(), rect.top()),              # 上边中点
            (rect.center().x(), rect.bottom()),           # 下边中点
            (rect.left(), rect.center().y()),             # 左边中点
            (rect.right(), rect.center().y())             # 右边中点
        ]
        
        for x, y in handles:
            painter.drawRect(int(x - handle_size//2), int(y - handle_size//2),
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在椭圆上"""
        # 获取椭圆的中心和半轴长度
        center_x = (self.start_point.x() + self.end_point.x()) / 2
        center_y = (self.start_point.y() + self.end_point.y()) / 2
        a = abs(self.end_point.x() - self.start_point.x()) / 2  # 长半轴
        b = abs(self.end_point.y() - self.start_point.y()) / 2  # 短半轴
        
        if a == 0 or b == 0:
            return False
        
        # 椭圆方程: (x-h)²/a² + (y-k)²/b² = 1
        dx = point.x() - center_x
        dy = point.y() - center_y
        ellipse_value = (dx * dx) / (a * a) + (dy * dy) / (b * b)
        
        if self.fill_enabled:
            # 如果有填充，检查点是否在椭圆内
            return ellipse_value <= 1.0
        else:
            # 如果没有填充，检查点是否在椭圆边界上
            tolerance = max(0.1, self.line_width / max(a, b))
            return abs(ellipse_value - 1.0) <= tolerance
        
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
        """移动椭圆"""
        self.start_point += QPointF(dx, dy)
        self.end_point += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """更新终点"""
        self.end_point = new_point
    

        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "ellipse",
            "start_point": [self.start_point.x(), self.start_point.y()],
            "end_point": [self.end_point.x(), self.end_point.y()],
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建椭圆"""
        ellipse = cls(data["start_point"][0], data["start_point"][1],
                     data["end_point"][0], data["end_point"][1])
        ellipse.set_properties(data["properties"])
        return ellipse


class Curve(Shape):
    """曲线类（平滑曲线）"""
    
    def __init__(self, points=None, brush_type="pencil"):
        super().__init__()
        self.shape_type = 'curve'
        self.raw_points = points if points else []  # 原始采样点
        self.points = []  # 简化后的控制点
        self.smoothness = 0.5  # 平滑度参数 (0-1)
        self.simplification_tolerance = 2.0  # 简化容差
        self.brush_type = brush_type  # 笔刷类型: pencil(铅笔), pen(钢笔), brush(毛笔)
        
    def add_point(self, point):
        """添加点到曲线"""
        self.raw_points.append(QPointF(point))
        # 实时简化点集
        if len(self.raw_points) > 3:
            self.points = self._simplify_path(self.raw_points, self.simplification_tolerance)
        else:
            self.points = self.raw_points.copy()
        
    def draw(self, painter):
        """绘制曲线"""
        if len(self.points) < 2:
            return
            
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 绘制模糊阴影（如果启用）
        if self.shadow_enabled:
            def draw_curve_shadow(p, points):
                self._draw_smooth_curve(p, points)
            self.draw_blurred_shadow(painter, draw_curve_shadow, self.points)
        
        # 根据笔刷类型设置绘制效果
        self.setup_painter(painter)
        
        if self.brush_type == "pencil":
            # 铅笔：略微不规则的线条
            self._draw_pencil_stroke(painter, self.points)
        elif self.brush_type == "pen":
            # 钢笔：光滑统一的线条
            self._draw_pen_stroke(painter, self.points)
        elif self.brush_type == "brush":
            # 毛笔：有粗细变化的线条
            self._draw_brush_stroke(painter, self.points)
        else:
            # 默认：平滑曲线
            self._draw_smooth_curve(painter, self.points)
        
        # 如果应用了变换，恢复painter状态
        if transform_applied:
            painter.restore()
        
        # 如果被选中，绘制选择标记
        if self.selected:
            self.draw_selection_handles(painter)
            
    def _simplify_path(self, points, tolerance):
        """使用Douglas-Peucker算法简化路径"""
        if len(points) <= 2:
            return points
            
        def perpendicular_distance(point, line_start, line_end):
            """计算点到直线的垂直距离"""
            if line_start == line_end:
                return ((point.x() - line_start.x()) ** 2 + (point.y() - line_start.y()) ** 2) ** 0.5
            
            A = line_end.y() - line_start.y()
            B = line_start.x() - line_end.x()
            C = line_end.x() * line_start.y() - line_start.x() * line_end.y()
            
            return abs(A * point.x() + B * point.y() + C) / (A * A + B * B) ** 0.5
        
        def douglas_peucker_recursive(points, start_idx, end_idx, tolerance):
            """递归简化路径"""
            if end_idx <= start_idx + 1:
                return [start_idx, end_idx]
            
            max_distance = 0
            max_idx = start_idx
            
            for i in range(start_idx + 1, end_idx):
                distance = perpendicular_distance(points[i], points[start_idx], points[end_idx])
                if distance > max_distance:
                    max_distance = distance
                    max_idx = i
            
            if max_distance > tolerance:
                left_result = douglas_peucker_recursive(points, start_idx, max_idx, tolerance)
                right_result = douglas_peucker_recursive(points, max_idx, end_idx, tolerance)
                return left_result[:-1] + right_result
            else:
                return [start_idx, end_idx]
        
        indices = douglas_peucker_recursive(points, 0, len(points) - 1, tolerance)
        return [points[i] for i in indices]
    
    def _catmull_rom_spline(self, points, num_segments=10):
        """生成Catmull-Rom样条曲线点"""
        if len(points) < 2:
            return points
        if len(points) == 2:
            return points
            
        # 为Catmull-Rom样条添加虚拟端点
        extended_points = []
        if len(points) >= 2:
            # 添加起始虚拟点
            start_virtual = QPointF(
                2 * points[0].x() - points[1].x(),
                2 * points[0].y() - points[1].y()
            )
            extended_points.append(start_virtual)
        
        extended_points.extend(points)
        
        if len(points) >= 2:
            # 添加结束虚拟点
            end_virtual = QPointF(
                2 * points[-1].x() - points[-2].x(),
                2 * points[-1].y() - points[-2].y()
            )
            extended_points.append(end_virtual)
        
        spline_points = []
        
        # 生成样条曲线点
        for i in range(1, len(extended_points) - 2):
            p0, p1, p2, p3 = extended_points[i-1:i+3]
            
            for j in range(num_segments):
                t = j / num_segments
                t2 = t * t
                t3 = t2 * t
                
                # Catmull-Rom样条公式
                x = 0.5 * ((2 * p1.x()) +
                          (-p0.x() + p2.x()) * t +
                          (2 * p0.x() - 5 * p1.x() + 4 * p2.x() - p3.x()) * t2 +
                          (-p0.x() + 3 * p1.x() - 3 * p2.x() + p3.x()) * t3)
                
                y = 0.5 * ((2 * p1.y()) +
                          (-p0.y() + p2.y()) * t +
                          (2 * p0.y() - 5 * p1.y() + 4 * p2.y() - p3.y()) * t2 +
                          (-p0.y() + 3 * p1.y() - 3 * p2.y() + p3.y()) * t3)
                
                spline_points.append(QPointF(x, y))
        
        # 添加最后一个点
        if points:
            spline_points.append(points[-1])
        
        return spline_points
    
    def _draw_smooth_curve(self, painter, points):
        """绘制平滑曲线"""
        if len(points) < 2:
            return
            
        if len(points) == 2:
            # 只有两个点时绘制直线
            painter.drawLine(points[0], points[1])
            return
            
        # 使用QPainterPath绘制平滑曲线
        from PyQt6.QtGui import QPainterPath
        
        # 生成Catmull-Rom样条曲线点
        smooth_points = self._catmull_rom_spline(points, int(10 * self.smoothness + 5))
        
        if not smooth_points:
            return
            
        path = QPainterPath()
        path.moveTo(smooth_points[0])
        
        for point in smooth_points[1:]:
            path.lineTo(point)
        
        painter.drawPath(path)
        
    def _draw_pencil_stroke(self, painter, points):
        """绘制铅笔笔触（略微不规则）"""
        import random
        if len(points) < 2:
            return
        
        # 生成样条曲线点
        smooth_points = self._catmull_rom_spline(points, int(10 * self.smoothness + 5))
        if not smooth_points:
            return
        
        # 铅笔效果：添加轻微抖动
        path = QPainterPath()
        path.moveTo(smooth_points[0])
        
        for i, point in enumerate(smooth_points[1:]):
            # 添加轻微随机偏移（铅笔的不规则感）
            offset_x = random.uniform(-0.3, 0.3)
            offset_y = random.uniform(-0.3, 0.3)
            path.lineTo(point.x() + offset_x, point.y() + offset_y)
        
        painter.drawPath(path)
    
    def _draw_pen_stroke(self, painter, points):
        """绘制钢笔笔触（光滑统一）"""
        if len(points) < 2:
            return
        
        # 钢笔效果：最光滑的曲线
        smooth_points = self._catmull_rom_spline(points, int(15 * self.smoothness + 10))
        if not smooth_points:
            return
        
        path = QPainterPath()
        path.moveTo(smooth_points[0])
        
        # 使用贝塞尔曲线使线条更平滑
        for i in range(1, len(smooth_points), 3):
            if i + 2 < len(smooth_points):
                path.cubicTo(smooth_points[i], smooth_points[i+1], smooth_points[i+2])
            else:
                path.lineTo(smooth_points[i])
        
        painter.drawPath(path)
    
    def _draw_brush_stroke(self, painter, points):
        """绘制毛笔笔触（有粗细变化）"""
        if len(points) < 2:
            return
        
        # 生成样条曲线点
        smooth_points = self._catmull_rom_spline(points, int(10 * self.smoothness + 5))
        if not smooth_points:
            return
        
        # 毛笔效果：根据速度变化线宽
        pen = painter.pen()
        base_width = pen.width()
        
        for i in range(len(smooth_points) - 1):
            # 计算当前位置在路径中的比例
            t = i / max(1, len(smooth_points) - 1)
            
            # 起笔和收笔时变细，中间变粗（毛笔效果）
            if t < 0.2:
                width_factor = 0.5 + t * 2.5  # 0.5 -> 1.0
            elif t > 0.8:
                width_factor = 0.5 + (1.0 - t) * 2.5  # 1.0 -> 0.5
            else:
                width_factor = 1.2  # 中间略粗
            
            # 设置当前线宽
            pen.setWidth(int(base_width * width_factor))
            painter.setPen(pen)
            
            # 绘制线段
            painter.drawLine(smooth_points[i], smooth_points[i + 1])
        
        # 恢复原始线宽
        pen.setWidth(base_width)
        painter.setPen(pen)
            
    def draw_selection_handles(self, painter):
        """绘制选择控制点"""
        pen = QPen(QColor("#0080ff"))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("#ffffff")))
        
        handle_size = 6
        
        # 绘制所有关键点的控制点
        for point in self.points:
            painter.drawRect(int(point.x() - handle_size//2), int(point.y() - handle_size//2),
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在曲线上"""
        if len(self.points) < 2:
            return False
            
        tolerance = max(5, self.line_width + 2)
        
        # 检查点是否接近曲线上的任何线段
        for i in range(len(self.points) - 1):
            if self._point_to_line_distance(point, self.points[i], self.points[i + 1]) <= tolerance:
                return True
        return False
        
    def _point_to_line_distance(self, point, line_start, line_end):
        """计算点到线段的距离"""
        # 向量计算
        A = point.x() - line_start.x()
        B = point.y() - line_start.y()
        C = line_end.x() - line_start.x()
        D = line_end.y() - line_start.y()
        
        dot = A * C + B * D
        len_sq = C * C + D * D
        
        if len_sq == 0:
            # 线段长度为0，返回到起点的距离
            return math.sqrt(A * A + B * B)
        
        param = dot / len_sq
        
        if param < 0:
            xx = line_start.x()
            yy = line_start.y()
        elif param > 1:
            xx = line_end.x()
            yy = line_end.y()
        else:
            xx = line_start.x() + param * C
            yy = line_start.y() + param * D
        
        dx = point.x() - xx
        dy = point.y() - yy
        return math.sqrt(dx * dx + dy * dy)
        
    def get_bounds(self):
        """获取边界矩形"""
        if not self.points:
            return QRectF(0, 0, 0, 0)
            
        min_x = min(p.x() for p in self.points)
        max_x = max(p.x() for p in self.points)
        min_y = min(p.y() for p in self.points)
        max_y = max(p.y() for p in self.points)
        
        # 考虑线宽
        margin = self.line_width / 2
        return QRectF(min_x - margin, min_y - margin,
                     max_x - min_x + 2*margin, max_y - min_y + 2*margin)
        
    def move(self, dx, dy):
        """移动曲线"""
        # 移动原始点和简化点
        for i in range(len(self.raw_points)):
            self.raw_points[i] += QPointF(dx, dy)
        for i in range(len(self.points)):
            self.points[i] += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """添加新点"""
        self.add_point(new_point)
    

        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "curve",
            "raw_points": [[p.x(), p.y()] for p in self.raw_points],
            "points": [[p.x(), p.y()] for p in self.points],
            "smoothness": self.smoothness,
            "simplification_tolerance": self.simplification_tolerance,
            "brush_type": self.brush_type,
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建曲线"""
        # 获取笔刷类型（向后兼容）
        brush_type = data.get("brush_type", "pencil")
        
        # 优先使用raw_points，如果没有则使用points（向后兼容）
        if "raw_points" in data:
            raw_points = [QPointF(p[0], p[1]) for p in data["raw_points"]]
            curve = cls(raw_points, brush_type)
            if "points" in data:
                curve.points = [QPointF(p[0], p[1]) for p in data["points"]]
        else:
            points = [QPointF(p[0], p[1]) for p in data["points"]]
            curve = cls(points, brush_type)
            curve.raw_points = points.copy()
            
        # 设置平滑参数
        if "smoothness" in data:
            curve.smoothness = data["smoothness"]
        if "simplification_tolerance" in data:
            curve.simplification_tolerance = data["simplification_tolerance"]
            
        curve.set_properties(data["properties"])
        return curve


class Text(Shape):
    """文本框类"""
    
    def __init__(self, x=0, y=0, text="", font_family="Microsoft YaHei", font_size=16):
        super().__init__()
        self.shape_type = 'text'
        self.position = QPointF(x, y)
        self.text = text
        self.font_family = font_family
        self.font_size = font_size
        self.text_color = QColor("#000000")
        self.editing = False  # 是否正在编辑
        
    def draw(self, painter):
        """绘制文本"""
        if not self.text:
            # 如果没有文本，绘制一个虚线框提示
            bounds = self.get_bounds()
            pen = QPen(QColor("#cccccc"))
            pen.setStyle(2)  # 虚线
            pen.setWidth(1)
            painter.setPen(pen)
            painter.setBrush(QBrush())
            painter.drawRect(bounds)
            return
        
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 设置字体
        font = QFont(self.font_family, self.font_size)
        painter.setFont(font)
        
        # 设置文本颜色
        painter.setPen(QPen(self.text_color))
        
        # 绘制多行文本
        lines = self.text.split('\n')
        metrics = QFontMetrics(font)
        line_height = metrics.height()
        
        y_offset = 0
        for line in lines:
            painter.drawText(
                int(self.position.x()),
                int(self.position.y() + y_offset + metrics.ascent()),
                line
            )
            y_offset += line_height
        
        # 如果应用了变换，恢复painter状态
        if transform_applied:
            painter.restore()
        
        # 如果被选中或正在编辑，绘制边框
        if self.selected or self.editing:
            self.draw_selection_handles(painter)
            
    def draw_selection_handles(self, painter):
        """绘制选择控制点"""
        pen = QPen(QColor("#0080ff"))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("#ffffff")))
        
        bounds = self.get_bounds()
        handle_size = 6
        
        # 绘制四个角的控制点
        handles = [
            (bounds.left(), bounds.top()),
            (bounds.right(), bounds.top()),
            (bounds.left(), bounds.bottom()),
            (bounds.right(), bounds.bottom())
        ]
        
        for x, y in handles:
            painter.drawRect(int(x - handle_size//2), int(y - handle_size//2),
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在文本上"""
        bounds = self.get_bounds()
        return bounds.contains(point)
        
    def get_bounds(self):
        """获取边界矩形"""
        if not self.text:
            # 默认尺寸
            return QRectF(self.position.x(), self.position.y() - self.font_size, 
                         100, self.font_size + 5)
        
        # 计算多行文本实际尺寸
        font = QFont(self.font_family, self.font_size)
        metrics = QFontMetrics(font)
        
        lines = self.text.split('\n')
        max_width = 0
        for line in lines:
            line_width = metrics.horizontalAdvance(line)
            max_width = max(max_width, line_width)
        
        total_height = metrics.height() * len(lines)
        
        return QRectF(self.position.x(), 
                     self.position.y(),
                     max_width, 
                     total_height)
        
    def move(self, dx, dy):
        """移动文本"""
        self.position += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """更新位置"""
        self.position = new_point
        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "text",
            "position": [self.position.x(), self.position.y()],
            "text": self.text,
            "font_family": self.font_family,
            "font_size": self.font_size,
            "text_color": self.text_color.name(),
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建文本"""
        text_obj = cls(data["position"][0], data["position"][1], 
                      data.get("text", ""), 
                      data.get("font_family", "Microsoft YaHei"),
                      data.get("font_size", 16))
        if "text_color" in data:
            text_obj.text_color = QColor(data["text_color"])
        text_obj.set_properties(data["properties"])
        return text_obj


class BezierCurve(Shape):
    """贝塞尔曲线类"""
    
    def __init__(self, points=None):
        super().__init__()
        self.shape_type = 'bezier'
        # 贝塞尔曲线至少需要4个点：起点、控制点1、控制点2、终点
        self.points = points if points else []
        self.show_control_points = True  # 是否显示控制点
        self.bezier_state = None  # 用于跟踪绘制状态
        
    def draw(self, painter):
        """绘制贝塞尔曲线 - Windows画图工具风格"""
        if len(self.points) < 1:
            return
        
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # Windows画图工具风格的显示
        if len(self.points) == 4:
            # 已经有4个点，绘制完整的贝塞尔曲线
            
            # 如果正在调整控制点，显示辅助线
            if hasattr(self, 'bezier_state') and self.bezier_state in ["adjust_control1", "adjust_control2"]:
                # 绘制辅助虚线
                pen = QPen(QColor("#808080"))
                pen.setWidth(1)
                pen.setStyle(Qt.PenStyle.DashLine)
                painter.setPen(pen)
                painter.drawLine(self.points[0], self.points[1])  # 起点到控制点1
                painter.drawLine(self.points[2], self.points[3])  # 控制点2到终点
                
                # 绘制控制点
                painter.setPen(QPen(QColor("#0080ff"), 2))
                painter.setBrush(QBrush(QColor("#ffffff")))
                if self.bezier_state == "adjust_control1":
                    painter.drawEllipse(self.points[1], 4, 4)  # 正在调整的控制点用实心圆
                else:
                    painter.drawEllipse(self.points[2], 4, 4)
            
            # 绘制阴影
            if self.shadow_enabled and not hasattr(self, 'bezier_state'):
                def draw_bezier_shadow(p, points):
                    self._draw_bezier_curve(p, points)
                self.draw_blurred_shadow(painter, draw_bezier_shadow, self.points)
            
            # 绘制主曲线
            self.setup_painter(painter)
            self._draw_bezier_curve(painter, self.points)
            
            # 绘制端点
            if hasattr(self, 'bezier_state') and self.bezier_state:
                painter.setPen(QPen(QColor("#000000"), 2))
                painter.setBrush(QBrush(QColor("#000000")))
                painter.drawEllipse(self.points[0], 3, 3)
                painter.drawEllipse(self.points[3], 3, 3)
        
        elif len(self.points) == 1:
            # 只有起点，绘制一个小圆点
            painter.setPen(QPen(QColor("#000000"), 2))
            painter.setBrush(QBrush(QColor("#000000")))
            painter.drawEllipse(self.points[0], 3, 3)
        
        # 如果应用了变换，恢复painter状态
        if transform_applied:
            painter.restore()
        
        # 如果被选中，绘制选择标记
        if self.selected:
            self.draw_selection_handles(painter)
            
    def _draw_bezier_curve(self, painter, points):
        """绘制贝塞尔曲线"""
        path = QPainterPath()
        path.moveTo(points[0])
        
        # 每4个点构成一段三次贝塞尔曲线
        for i in range(0, len(points) - 3, 3):
            path.cubicTo(points[i + 1], points[i + 2], points[i + 3])
        
        painter.drawPath(path)
        
    def draw_selection_handles(self, painter):
        """绘制选择控制点"""
        if not self.points:
            return
        
        # 绘制控制点
        pen = QPen(QColor("#0080ff"))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("#ffffff")))
        
        handle_size = 6
        
        # 绘制所有点
        for i, point in enumerate(self.points):
            if i % 3 == 0:
                # 端点使用方形
                painter.drawRect(int(point.x() - handle_size//2), int(point.y() - handle_size//2),
                               handle_size, handle_size)
            else:
                # 控制点使用圆形
                painter.drawEllipse(point, handle_size//2, handle_size//2)
        
        # 绘制控制线
        if self.show_control_points:
            pen.setStyle(Qt.PenStyle.DashLine)  # 虚线
            painter.setPen(pen)
            for i in range(0, len(self.points) - 3, 3):
                painter.drawLine(self.points[i], self.points[i + 1])
                painter.drawLine(self.points[i + 2], self.points[i + 3])
        
    def is_hit(self, point):
        """检查点是否在曲线上"""
        # 如果曲线还在绘制中，不响应选择
        if hasattr(self, 'bezier_state') and self.bezier_state is not None:
            return False
            
        if len(self.points) < 4:
            return False
        
        try:
            tolerance = max(8, self.line_width + 5)
            
            # 方法1：检查是否在边界矩形内（快速预检）
            bounds = self.get_bounds()
            expanded_bounds = bounds.adjusted(-tolerance, -tolerance, tolerance, tolerance)
            if not expanded_bounds.contains(point):
                return False
            
            # 方法2：采样贝塞尔曲线上的点，检查距离
            steps = 50  # 采样点数
            for i in range(steps + 1):
                t = i / steps
                # 三次贝塞尔曲线参数方程
                t2 = t * t
                t3 = t2 * t
                mt = 1 - t
                mt2 = mt * mt
                mt3 = mt2 * mt
                
                # B(t) = (1-t)³P0 + 3(1-t)²tP1 + 3(1-t)t²P2 + t³P3
                x = (mt3 * self.points[0].x() + 
                     3 * mt2 * t * self.points[1].x() +
                     3 * mt * t2 * self.points[2].x() +
                     t3 * self.points[3].x())
                y = (mt3 * self.points[0].y() + 
                     3 * mt2 * t * self.points[1].y() +
                     3 * mt * t2 * self.points[2].y() +
                     t3 * self.points[3].y())
                
                distance = math.sqrt((point.x() - x) ** 2 + (point.y() - y) ** 2)
                if distance <= tolerance:
                    return True
            
            return False
        except Exception as e:
            # 如果发生任何错误，返回False而不是崩溃
            print(f"贝塞尔曲线碰撞检测错误: {e}")
            return False
        
    def get_bounds(self):
        """获取边界矩形"""
        if not self.points:
            return QRectF(0, 0, 0, 0)
        
        min_x = min(p.x() for p in self.points)
        max_x = max(p.x() for p in self.points)
        min_y = min(p.y() for p in self.points)
        max_y = max(p.y() for p in self.points)
        
        margin = self.line_width / 2
        return QRectF(min_x - margin, min_y - margin,
                     max_x - min_x + 2*margin, max_y - min_y + 2*margin)
        
    def move(self, dx, dy):
        """移动曲线"""
        for i in range(len(self.points)):
            self.points[i] += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """添加新点"""
        self.points.append(QPointF(new_point))
        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "bezier",
            "points": [[p.x(), p.y()] for p in self.points],
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建贝塞尔曲线"""
        points = [QPointF(p[0], p[1]) for p in data["points"]]
        bezier = cls(points)
        bezier.set_properties(data["properties"])
        return bezier


class Triangle(Shape):
    """三角形类"""
    
    def __init__(self, x1=0, y1=0, x2=0, y2=0):
        super().__init__()
        self.shape_type = 'triangle'
        self.start_point = QPointF(x1, y1)
        self.end_point = QPointF(x2, y2)
        
    def draw(self, painter):
        """绘制三角形"""
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 计算三角形的三个顶点（等边三角形）
        x1 = self.start_point.x()
        y1 = self.start_point.y()
        x2 = self.end_point.x()
        y2 = self.end_point.y()
        
        # 计算中心和尺寸
        cx = (x1 + x2) / 2
        width = abs(x2 - x1)
        height = abs(y2 - y1)
        
        # 三个顶点：顶部中点、左下、右下
        top = QPointF(cx, min(y1, y2))
        left = QPointF(min(x1, x2), max(y1, y2))
        right = QPointF(max(x1, x2), max(y1, y2))
        
        polygon = QPolygonF([top, left, right])
        
        # 绘制阴影
        if self.shadow_enabled:
            def draw_triangle_shadow(p, poly):
                p.drawPolygon(poly)
            self.draw_blurred_shadow(painter, draw_triangle_shadow, polygon)
        
        # 绘制主图形
        self.setup_painter(painter)
        painter.drawPolygon(polygon)
        
        # 恢复painter状态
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
        
        handles = [
            (rect.left(), rect.top()),
            (rect.right(), rect.top()),
            (rect.left(), rect.bottom()),
            (rect.right(), rect.bottom())
        ]
        
        for x, y in handles:
            painter.drawRect(int(x - handle_size//2), int(y - handle_size//2),
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在三角形上"""
        rect = self.get_bounds()
        return rect.contains(point)
        
    def get_bounds(self):
        """获取边界矩形"""
        x = min(self.start_point.x(), self.end_point.x())
        y = min(self.start_point.y(), self.end_point.y())
        width = abs(self.end_point.x() - self.start_point.x())
        height = abs(self.end_point.y() - self.start_point.y())
        
        margin = self.line_width / 2
        return QRectF(x - margin, y - margin, 
                     width + 2*margin, height + 2*margin)
        
    def move(self, dx, dy):
        """移动三角形"""
        self.start_point += QPointF(dx, dy)
        self.end_point += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """更新终点"""
        self.end_point = new_point
        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "triangle",
            "start": [self.start_point.x(), self.start_point.y()],
            "end": [self.end_point.x(), self.end_point.y()],
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建三角形"""
        triangle = cls(data["start"][0], data["start"][1],
                      data["end"][0], data["end"][1])
        triangle.set_properties(data["properties"])
        return triangle


class Pentagon(Shape):
    """五边形类"""
    
    def __init__(self, x1=0, y1=0, x2=0, y2=0):
        super().__init__()
        self.shape_type = 'pentagon'
        self.start_point = QPointF(x1, y1)
        self.end_point = QPointF(x2, y2)
        
    def draw(self, painter):
        """绘制五边形"""
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 计算五边形的顶点
        cx = (self.start_point.x() + self.end_point.x()) / 2
        cy = (self.start_point.y() + self.end_point.y()) / 2
        radius_x = abs(self.end_point.x() - self.start_point.x()) / 2
        radius_y = abs(self.end_point.y() - self.start_point.y()) / 2
        
        points = []
        for i in range(5):
            angle = math.radians(i * 72 - 90)  # 从顶部开始
            x = cx + radius_x * math.cos(angle)
            y = cy + radius_y * math.sin(angle)
            points.append(QPointF(x, y))
        
        polygon = QPolygonF(points)
        
        # 绘制阴影
        if self.shadow_enabled:
            def draw_pentagon_shadow(p, poly):
                p.drawPolygon(poly)
            self.draw_blurred_shadow(painter, draw_pentagon_shadow, polygon)
        
        # 绘制主图形
        self.setup_painter(painter)
        painter.drawPolygon(polygon)
        
        # 恢复painter状态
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
        
        handles = [
            (rect.left(), rect.top()),
            (rect.right(), rect.top()),
            (rect.left(), rect.bottom()),
            (rect.right(), rect.bottom())
        ]
        
        for x, y in handles:
            painter.drawRect(int(x - handle_size//2), int(y - handle_size//2),
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在五边形上"""
        rect = self.get_bounds()
        return rect.contains(point)
        
    def get_bounds(self):
        """获取边界矩形"""
        x = min(self.start_point.x(), self.end_point.x())
        y = min(self.start_point.y(), self.end_point.y())
        width = abs(self.end_point.x() - self.start_point.x())
        height = abs(self.end_point.y() - self.start_point.y())
        
        margin = self.line_width / 2
        return QRectF(x - margin, y - margin, 
                     width + 2*margin, height + 2*margin)
        
    def move(self, dx, dy):
        """移动五边形"""
        self.start_point += QPointF(dx, dy)
        self.end_point += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """更新终点"""
        self.end_point = new_point
        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "pentagon",
            "start": [self.start_point.x(), self.start_point.y()],
            "end": [self.end_point.x(), self.end_point.y()],
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建五边形"""
        pentagon = cls(data["start"][0], data["start"][1],
                      data["end"][0], data["end"][1])
        pentagon.set_properties(data["properties"])
        return pentagon


class Hexagon(Shape):
    """六边形类"""
    
    def __init__(self, x1=0, y1=0, x2=0, y2=0):
        super().__init__()
        self.shape_type = 'hexagon'
        self.start_point = QPointF(x1, y1)
        self.end_point = QPointF(x2, y2)
        
    def draw(self, painter):
        """绘制六边形"""
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 计算六边形的顶点
        cx = (self.start_point.x() + self.end_point.x()) / 2
        cy = (self.start_point.y() + self.end_point.y()) / 2
        radius_x = abs(self.end_point.x() - self.start_point.x()) / 2
        radius_y = abs(self.end_point.y() - self.start_point.y()) / 2
        
        points = []
        for i in range(6):
            angle = math.radians(i * 60 - 90)  # 从顶部开始
            x = cx + radius_x * math.cos(angle)
            y = cy + radius_y * math.sin(angle)
            points.append(QPointF(x, y))
        
        polygon = QPolygonF(points)
        
        # 绘制阴影
        if self.shadow_enabled:
            def draw_hexagon_shadow(p, poly):
                p.drawPolygon(poly)
            self.draw_blurred_shadow(painter, draw_hexagon_shadow, polygon)
        
        # 绘制主图形
        self.setup_painter(painter)
        painter.drawPolygon(polygon)
        
        # 恢复painter状态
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
        
        handles = [
            (rect.left(), rect.top()),
            (rect.right(), rect.top()),
            (rect.left(), rect.bottom()),
            (rect.right(), rect.bottom())
        ]
        
        for x, y in handles:
            painter.drawRect(int(x - handle_size//2), int(y - handle_size//2),
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在六边形上"""
        rect = self.get_bounds()
        return rect.contains(point)
        
    def get_bounds(self):
        """获取边界矩形"""
        x = min(self.start_point.x(), self.end_point.x())
        y = min(self.start_point.y(), self.end_point.y())
        width = abs(self.end_point.x() - self.start_point.x())
        height = abs(self.end_point.y() - self.start_point.y())
        
        margin = self.line_width / 2
        return QRectF(x - margin, y - margin, 
                     width + 2*margin, height + 2*margin)
        
    def move(self, dx, dy):
        """移动六边形"""
        self.start_point += QPointF(dx, dy)
        self.end_point += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """更新终点"""
        self.end_point = new_point
        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "hexagon",
            "start": [self.start_point.x(), self.start_point.y()],
            "end": [self.end_point.x(), self.end_point.y()],
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建六边形"""
        hexagon = cls(data["start"][0], data["start"][1],
                     data["end"][0], data["end"][1])
        hexagon.set_properties(data["properties"])
        return hexagon


class Star(Shape):
    """五角星类"""
    
    def __init__(self, x1=0, y1=0, x2=0, y2=0):
        super().__init__()
        self.shape_type = 'star'
        self.start_point = QPointF(x1, y1)
        self.end_point = QPointF(x2, y2)
        
    def draw(self, painter):
        """绘制五角星"""
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 计算五角星的顶点
        cx = (self.start_point.x() + self.end_point.x()) / 2
        cy = (self.start_point.y() + self.end_point.y()) / 2
        outer_radius_x = abs(self.end_point.x() - self.start_point.x()) / 2
        outer_radius_y = abs(self.end_point.y() - self.start_point.y()) / 2
        inner_radius_x = outer_radius_x * 0.4  # 内半径是外半径的0.4倍
        inner_radius_y = outer_radius_y * 0.4
        
        points = []
        for i in range(10):
            angle = math.radians(i * 36 - 90)  # 从顶部开始
            if i % 2 == 0:  # 外顶点
                x = cx + outer_radius_x * math.cos(angle)
                y = cy + outer_radius_y * math.sin(angle)
            else:  # 内顶点
                x = cx + inner_radius_x * math.cos(angle)
                y = cy + inner_radius_y * math.sin(angle)
            points.append(QPointF(x, y))
        
        polygon = QPolygonF(points)
        
        # 绘制阴影
        if self.shadow_enabled:
            def draw_star_shadow(p, poly):
                p.drawPolygon(poly)
            self.draw_blurred_shadow(painter, draw_star_shadow, polygon)
        
        # 绘制主图形
        self.setup_painter(painter)
        painter.drawPolygon(polygon)
        
        # 恢复painter状态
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
        
        handles = [
            (rect.left(), rect.top()),
            (rect.right(), rect.top()),
            (rect.left(), rect.bottom()),
            (rect.right(), rect.bottom())
        ]
        
        for x, y in handles:
            painter.drawRect(int(x - handle_size//2), int(y - handle_size//2),
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在五角星上"""
        rect = self.get_bounds()
        return rect.contains(point)
        
    def get_bounds(self):
        """获取边界矩形"""
        x = min(self.start_point.x(), self.end_point.x())
        y = min(self.start_point.y(), self.end_point.y())
        width = abs(self.end_point.x() - self.start_point.x())
        height = abs(self.end_point.y() - self.start_point.y())
        
        margin = self.line_width / 2
        return QRectF(x - margin, y - margin, 
                     width + 2*margin, height + 2*margin)
        
    def move(self, dx, dy):
        """移动五角星"""
        self.start_point += QPointF(dx, dy)
        self.end_point += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """更新终点"""
        self.end_point = new_point
        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "star",
            "start": [self.start_point.x(), self.start_point.y()],
            "end": [self.end_point.x(), self.end_point.y()],
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建五角星"""
        star = cls(data["start"][0], data["start"][1],
                  data["end"][0], data["end"][1])
        star.set_properties(data["properties"])
        return star


class RoundedRectangle(Shape):
    """圆角矩形类"""
    
    def __init__(self, x1=0, y1=0, x2=0, y2=0, corner_radius=20):
        super().__init__()
        self.shape_type = 'rounded_rectangle'
        self.start_point = QPointF(x1, y1)
        self.end_point = QPointF(x2, y2)
        self.corner_radius = corner_radius  # 圆角半径
        
    def draw(self, painter):
        """绘制圆角矩形"""
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 计算矩形参数
        x = min(self.start_point.x(), self.end_point.x())
        y = min(self.start_point.y(), self.end_point.y())
        width = abs(self.end_point.x() - self.start_point.x())
        height = abs(self.end_point.y() - self.start_point.y())
        
        rect = QRectF(x, y, width, height)
        
        # 绘制阴影
        if self.shadow_enabled:
            def draw_rounded_rect_shadow(p, r):
                p.drawRoundedRect(r, self.corner_radius, self.corner_radius)
            self.draw_blurred_shadow(painter, draw_rounded_rect_shadow, rect)
        
        # 绘制主图形
        self.setup_painter(painter)
        painter.drawRoundedRect(rect, self.corner_radius, self.corner_radius)
        
        # 恢复painter状态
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
        
        handles = [
            (rect.left(), rect.top()),
            (rect.right(), rect.top()),
            (rect.left(), rect.bottom()),
            (rect.right(), rect.bottom())
        ]
        
        for x, y in handles:
            painter.drawRect(int(x - handle_size//2), int(y - handle_size//2),
                           handle_size, handle_size)
        
    def is_hit(self, point):
        """检查点是否在圆角矩形上"""
        rect = self.get_bounds()
        
        if self.fill_enabled:
            return rect.contains(point)
        else:
            tolerance = max(5, self.line_width + 2)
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
        
        margin = self.line_width / 2
        return QRectF(x - margin, y - margin, 
                     width + 2*margin, height + 2*margin)
        
    def move(self, dx, dy):
        """移动圆角矩形"""
        self.start_point += QPointF(dx, dy)
        self.end_point += QPointF(dx, dy)
        
    def update_points(self, new_point):
        """更新终点"""
        self.end_point = new_point
        
    def to_dict(self):
        """转换为字典"""
        return {
            "type": "rounded_rectangle",
            "start": [self.start_point.x(), self.start_point.y()],
            "end": [self.end_point.x(), self.end_point.y()],
            "corner_radius": self.corner_radius,
            "properties": self.get_properties()
        }
        
    @classmethod
    def from_dict(cls, data):
        """从字典创建圆角矩形"""
        rounded_rect = cls(data["start"][0], data["start"][1],
                          data["end"][0], data["end"][1],
                          data.get("corner_radius", 20))
        rounded_rect.set_properties(data["properties"])
        return rounded_rect


def create_shape_from_dict(data):
    """从字典数据创建图形对象"""
    from core.parametric_curves import ParametricBezierCurve, BSplineCurve
    try:
        from core.parametric_surfaces_new import BicubicBezierSurface, TriangularBezierSurface
        has_new_surfaces = True
    except ImportError:
        from core.parametric_surfaces import BezierSurface
        has_new_surfaces = False
    
    shape_type = data.get("type")
    
    shape_classes = {
        "line": Line,
        "rectangle": Rectangle,
        "circle": Circle,
        "ellipse": Ellipse,
        "curve": Curve,
        "polygon": Polygon,
        "text": Text,
        "bezier": BezierCurve,
        "triangle": Triangle,
        "pentagon": Pentagon,
        "hexagon": Hexagon,
        "star": Star,
        "rounded_rectangle": RoundedRectangle,
        # 新增：参数曲线和曲面
        "parametric_bezier": ParametricBezierCurve,
        "bspline": BSplineCurve,
    }
    
    # 添加曲面类型
    if has_new_surfaces:
        shape_classes["bicubic_bezier_surface"] = BicubicBezierSurface
        shape_classes["triangular_bezier_surface"] = TriangularBezierSurface
        shape_classes["bezier_surface"] = BicubicBezierSurface  # 向后兼容
    else:
        shape_classes["bezier_surface"] = BezierSurface
    
    if shape_type in shape_classes:
        return shape_classes[shape_type].from_dict(data)
    else:
        raise ValueError(f"Unknown shape type: {shape_type}")