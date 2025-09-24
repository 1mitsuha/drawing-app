"""
实用工具函数
"""

import math
from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QColor


def distance_point_to_point(p1, p2):
    """计算两点之间的距离"""
    return math.sqrt((p1.x() - p2.x()) ** 2 + (p1.y() - p2.y()) ** 2)


def distance_point_to_line(point, line_start, line_end):
    """计算点到线段的距离"""
    # 线段长度
    line_length = distance_point_to_point(line_start, line_end)
    if line_length == 0:
        return distance_point_to_point(point, line_start)
    
    # 计算投影参数
    t = ((point.x() - line_start.x()) * (line_end.x() - line_start.x()) + 
         (point.y() - line_start.y()) * (line_end.y() - line_start.y())) / (line_length ** 2)
    
    # 限制在线段范围内
    t = max(0, min(1, t))
    
    # 计算投影点
    projection = QPointF(
        line_start.x() + t * (line_end.x() - line_start.x()),
        line_start.y() + t * (line_end.y() - line_start.y())
    )
    
    return distance_point_to_point(point, projection)


def point_in_polygon(point, polygon_points):
    """判断点是否在多边形内（射线法）"""
    if len(polygon_points) < 3:
        return False
        
    x, y = point.x(), point.y()
    n = len(polygon_points)
    inside = False
    
    p1x, p1y = polygon_points[0].x(), polygon_points[0].y()
    for i in range(1, n + 1):
        p2x, p2y = polygon_points[i % n].x(), polygon_points[i % n].y()
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        inside = not inside
        p1x, p1y = p2x, p2y
        
    return inside


def lerp_color(color1, color2, t):
    """颜色线性插值"""
    t = max(0, min(1, t))
    r = int(color1.red() + (color2.red() - color1.red()) * t)
    g = int(color1.green() + (color2.green() - color1.green()) * t)
    b = int(color1.blue() + (color2.blue() - color1.blue()) * t)
    a = int(color1.alpha() + (color2.alpha() - color1.alpha()) * t)
    return QColor(r, g, b, a)


def get_contrasting_color(color):
    """获取对比色（用于选择框等）"""
    # 计算亮度
    brightness = (color.red() * 299 + color.green() * 587 + color.blue() * 114) / 1000
    
    # 根据亮度返回黑色或白色
    if brightness > 128:
        return QColor(0, 0, 0)  # 黑色
    else:
        return QColor(255, 255, 255)  # 白色


def clamp(value, min_val, max_val):
    """限制数值在指定范围内"""
    return max(min_val, min(max_val, value))


def normalize_rect(p1, p2):
    """标准化矩形坐标（确保左上角和右下角）"""
    left = min(p1.x(), p2.x())
    top = min(p1.y(), p2.y())
    right = max(p1.x(), p2.x())
    bottom = max(p1.y(), p2.y())
    
    return QPointF(left, top), QPointF(right, bottom)


def get_default_colors():
    """获取默认调色板"""
    return [
        QColor("#000000"),  # 黑色
        QColor("#FFFFFF"),  # 白色
        QColor("#FF0000"),  # 红色
        QColor("#00FF00"),  # 绿色
        QColor("#0000FF"),  # 蓝色
        QColor("#FFFF00"),  # 黄色
        QColor("#FF00FF"),  # 洋红
        QColor("#00FFFF"),  # 青色
        QColor("#808080"),  # 灰色
        QColor("#800000"),  # 深红
        QColor("#008000"),  # 深绿
        QColor("#000080"),  # 深蓝
        QColor("#808000"),  # 橄榄色
        QColor("#800080"),  # 紫色
        QColor("#008080"),  # 青绿色
        QColor("#C0C0C0"),  # 银色
    ]


def format_file_size(size_bytes):
    """格式化文件大小"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    
    return f"{s} {size_names[i]}"


def validate_json_data(data):
    """验证JSON数据格式"""
    if not isinstance(data, dict):
        return False, "数据必须是字典格式"
        
    if 'shapes' not in data:
        return False, "缺少shapes字段"
        
    if not isinstance(data['shapes'], list):
        return False, "shapes必须是列表格式"
        
    # 验证每个图形数据
    for i, shape_data in enumerate(data['shapes']):
        if not isinstance(shape_data, dict):
            return False, f"图形{i}数据格式错误"
            
        if 'type' not in shape_data:
            return False, f"图形{i}缺少type字段"
            
        required_fields = ['line_color', 'fill_color', 'line_width', 'line_style', 'fill_enabled']
        for field in required_fields:
            if field not in shape_data:
                return False, f"图形{i}缺少{field}字段"
                
    return True, "数据格式正确"