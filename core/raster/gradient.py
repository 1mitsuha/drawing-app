"""
渐变填充算法 - 用于光栅化渲染中的渐变效果
"""

from PyQt6.QtGui import QColor
from PyQt6.QtCore import QPointF
import math


class GradientFiller:
    """渐变填充计算器"""
    
    def __init__(self, gradient_type, start_color, end_color, bounds):
        """
        初始化渐变填充器
        
        参数:
            gradient_type: "线性渐变" 或 "径向渐变"
            start_color: QColor 起始颜色
            end_color: QColor 结束颜色
            bounds: (x_min, y_min, x_max, y_max) 边界
        """
        self.gradient_type = gradient_type
        self.start_color = start_color
        self.end_color = end_color
        self.x_min, self.y_min, self.x_max, self.y_max = bounds
        
        # 预计算径向渐变的中心和最大距离
        if gradient_type == "径向渐变":
            self.cx = (self.x_min + self.x_max) / 2
            self.cy = (self.y_min + self.y_max) / 2
            self.max_dist = math.sqrt((self.x_max - self.x_min)**2 + (self.y_max - self.y_min)**2) / 2
    
    def get_color_at(self, x, y):
        """
        获取指定位置的渐变颜色
        
        参数:
            x, y: 像素坐标
            
        返回:
            QColor 对象
        """
        if self.gradient_type == "线性渐变":
            # 从上到下的线性渐变
            if self.y_max > self.y_min:
                t = (y - self.y_min) / (self.y_max - self.y_min)
            else:
                t = 0
        else:  # 径向渐变
            # 从中心到边缘
            if self.max_dist > 0:
                dist = math.sqrt((x - self.cx)**2 + (y - self.cy)**2)
                t = dist / self.max_dist
            else:
                t = 0
        
        # 限制t在[0,1]范围
        t = max(0, min(1, t))
        
        # 插值颜色
        r = int(self.start_color.red() + t * (self.end_color.red() - self.start_color.red()))
        g = int(self.start_color.green() + t * (self.end_color.green() - self.start_color.green()))
        b = int(self.start_color.blue() + t * (self.end_color.blue() - self.start_color.blue()))
        a = int(self.start_color.alpha() + t * (self.end_color.alpha() - self.start_color.alpha()))
        
        return QColor(r, g, b, a)


def fill_with_gradient(framebuffer, points, gradient_filler):
    """
    使用渐变填充多边形
    
    参数:
        framebuffer: Framebuffer 对象
        points: QPointF列表，多边形顶点
        gradient_filler: GradientFiller对象
    """
    from core.raster.scanline import get_scanline_intersections
    
    if len(points) < 3:
        return
    
    # 获取边界
    xs = [p.x() for p in points]
    ys = [p.y() for p in points]
    y_min = int(min(ys))
    y_max = int(max(ys))
    
    # 扫描线填充，对每个像素应用渐变色
    for y in range(y_min, y_max + 1):
        intersections = get_scanline_intersections(points, y)
        if len(intersections) < 2:
            continue
        
        intersections.sort()
        
        # 奇偶填充规则
        for i in range(0, len(intersections) - 1, 2):
            x_start = int(intersections[i])
            x_end = int(intersections[i + 1])
            
            for x in range(x_start, x_end + 1):
                color = gradient_filler.get_color_at(x, y)
                framebuffer.set_pixel(x, y, color)

