"""
参数曲面模块 - 手动实现算法(不使用库函数)
包含：
1. 双三次Bézier曲面 (张量积原理)
2. 三角域Bézier曲面
"""

import math
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QPolygonF
from .shapes import Shape
from .parametric_curves import bernstein_basis, binomial_coefficient


class Point3D:
    """简单的3D点类"""
    
    def __init__(self, x=0, y=0, z=0):
        self.x = x
        self.y = y
        self.z = z
    
    def __repr__(self):
        return f"Point3D({self.x}, {self.y}, {self.z})"
    
    def to_tuple(self):
        return (self.x, self.y, self.z)
    
    @classmethod
    def from_tuple(cls, t):
        return cls(t[0], t[1], t[2])


def bezier_surface_point(control_grid, u, v):
    """
    使用张量积原理计算双三次Bézier曲面上的点
    
    参数:
        control_grid: 4x4控制点网格 [[Point3D, ...], ...]
        u, v: 参数值 [0, 1]
    返回:
        Point3D 曲面上的点
    """
    n = len(control_grid) - 1  # u方向阶数
    m = len(control_grid[0]) - 1  # v方向阶数
    
    x = 0.0
    y = 0.0
    z = 0.0
    
    # 双重求和：P(u,v) = ΣΣ B_{i,n}(u) * B_{j,m}(v) * P_{i,j}
    for i in range(n + 1):
        for j in range(m + 1):
            basis_u = bernstein_basis(n, i, u)
            basis_v = bernstein_basis(m, j, v)
            basis = basis_u * basis_v
            
            point = control_grid[i][j]
            x += basis * point.x
            y += basis * point.y
            z += basis * point.z
    
    return Point3D(x, y, z)


def triangular_bezier_point(control_points, u, v, w):
    """
    计算三角域Bézier曲面上的点
    使用重心坐标 (u, v, w)，其中 u + v + w = 1
    
    参数:
        control_points: 控制点字典 {(i,j,k): Point3D}，其中 i+j+k = n
        u, v, w: 重心坐标
    返回:
        Point3D 曲面上的点
    """
    # 获取阶数
    n = 0
    for key in control_points.keys():
        n = sum(key)
        break
    
    x = 0.0
    y = 0.0
    z = 0.0
    
    # 计算：P(u,v,w) = Σ B_{i,j,k}^n(u,v,w) * P_{i,j,k}
    for (i, j, k), point in control_points.items():
        # 三角域Bernstein基函数：B_{i,j,k}^n = (n!/(i!j!k!)) * u^i * v^j * w^k
        basis = (math.factorial(n) / (math.factorial(i) * math.factorial(j) * math.factorial(k))) * \
                (u ** i) * (v ** j) * (w ** k)
        
        x += basis * point.x
        y += basis * point.y
        z += basis * point.z
    
    return Point3D(x, y, z)


def project_3d_to_2d(point3d, view_type="orthographic", distance=500):
    """
    将3D点投影到2D屏幕
    
    参数:
        point3d: Point3D对象
        view_type: "orthographic" (正交投影) 或 "perspective" (透视投影)
        distance: 观察距离（用于透视投影）
    返回:
        (x, y) 2D坐标
    """
    if view_type == "orthographic":
        # 正交投影：直接丢弃z坐标
        return (point3d.x, point3d.y)
    else:
        # 简单透视投影
        if distance - point3d.z == 0:
            return (point3d.x, point3d.y)
        scale = distance / (distance - point3d.z)
        return (point3d.x * scale, point3d.y * scale)


def rotate_3d_point(point, angle_x=0, angle_y=0, angle_z=0, center=None):
    """
    3D点旋转
    
    参数:
        point: Point3D对象
        angle_x, angle_y, angle_z: 绕x, y, z轴的旋转角度（度）
        center: 旋转中心点，如果为None则绕原点旋转
    返回:
        旋转后的Point3D对象
    """
    if center is None:
        center = Point3D(0, 0, 0)
    
    # 平移到原点
    x = point.x - center.x
    y = point.y - center.y
    z = point.z - center.z
    
    # 绕X轴旋转
    if angle_x != 0:
        rad = math.radians(angle_x)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        y_new = y * cos_a - z * sin_a
        z_new = y * sin_a + z * cos_a
        y = y_new
        z = z_new
    
    # 绕Y轴旋转
    if angle_y != 0:
        rad = math.radians(angle_y)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        x_new = x * cos_a + z * sin_a
        z_new = -x * sin_a + z * cos_a
        x = x_new
        z = z_new
    
    # 绕Z轴旋转
    if angle_z != 0:
        rad = math.radians(angle_z)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        x_new = x * cos_a - y * sin_a
        y_new = x * sin_a + y * cos_a
        x = x_new
        y = y_new
    
    # 平移回去
    return Point3D(x + center.x, y + center.y, z + center.z)


class BezierSurface(Shape):
    """
    双三次Bézier曲面类
    使用4x4控制点网格
    """
    
    def __init__(self, control_grid=None):
        super().__init__()
        self.shape_type = 'bezier_surface'
        
        # 控制点网格 (4x4)
        if control_grid is None:
            # 创建默认的4x4网格
            self.control_grid = self._create_default_grid()
        else:
            self.control_grid = control_grid
        
        self.surface_points = []  # 缓存的曲面点
        self.display_mode = "wireframe"  # "wireframe", "filled", "both"
        self.color_mode = "gradient"  # "solid", "gradient", "height"
        self.sample_rate_u = 20  # u方向采样率
        self.sample_rate_v = 20  # v方向采样率
        self.show_control_grid = True
        self.dragging_point_index = (-1, -1)  # (i, j)
        
        # 3D旋转角度
        self.rotation_x = 0
        self.rotation_y = 0
        self.rotation_z = 0
        
        # 投影类型
        self.projection_type = "orthographic"
        
        # 生成曲面
        self._generate_surface()
    
    def _create_default_grid(self):
        """创建默认的4x4控制点网格"""
        grid = []
        for i in range(4):
            row = []
            for j in range(4):
                # 创建一个波浪形曲面
                x = i * 100
                y = j * 100
                z = 30 * math.sin(i * 0.5) * math.cos(j * 0.5)
                row.append(Point3D(x, y, z))
            grid.append(row)
        return grid
    
    def update_control_point(self, i, j, point3d):
        """更新控制点"""
        if 0 <= i < 4 and 0 <= j < 4:
            self.control_grid[i][j] = point3d
            self._generate_surface()
    
    def _generate_surface(self):
        """生成曲面上的采样点"""
        self.surface_points = []
        
        # 生成网格点
        for i in range(self.sample_rate_u + 1):
            row = []
            u = i / self.sample_rate_u
            for j in range(self.sample_rate_v + 1):
                v = j / self.sample_rate_v
                point = bezier_surface_point(self.control_grid, u, v)
                
                # 应用旋转
                if self.rotation_x != 0 or self.rotation_y != 0 or self.rotation_z != 0:
                    center = self._get_surface_center()
                    point = rotate_3d_point(point, self.rotation_x, self.rotation_y, 
                                          self.rotation_z, center)
                
                row.append(point)
            self.surface_points.append(row)
    
    def _get_surface_center(self):
        """获取曲面中心点"""
        x_sum = 0
        y_sum = 0
        z_sum = 0
        count = 0
        
        for row in self.control_grid:
            for point in row:
                x_sum += point.x
                y_sum += point.y
                z_sum += point.z
                count += 1
        
        return Point3D(x_sum / count, y_sum / count, z_sum / count)
    
    def draw(self, painter):
        """绘制Bézier曲面"""
        if not self.surface_points:
            return
        
        # 应用变换
        transform_applied = self.apply_transform(painter)
        
        # 绘制填充曲面
        if self.display_mode in ["filled", "both"]:
            self._draw_filled_surface(painter)
        
        # 绘制网格线
        if self.display_mode in ["wireframe", "both"]:
            self._draw_wireframe(painter)
        
        # 绘制控制网格
        if self.show_control_grid:
            self._draw_control_grid(painter)
        
        # 恢复painter状态
        if transform_applied:
            painter.restore()
        
        # 如果被选中，绘制选择标记
        if self.selected:
            self.draw_selection_handles(painter)
    
    def _draw_wireframe(self, painter):
        """绘制网格线"""
        pen = QPen(self.line_color)
        pen.setWidth(self.line_width)
        painter.setPen(pen)
        painter.setBrush(QBrush())
        
        # 绘制u方向的线
        for i in range(len(self.surface_points)):
            for j in range(len(self.surface_points[i]) - 1):
                p1_3d = self.surface_points[i][j]
                p2_3d = self.surface_points[i][j + 1]
                
                p1_2d = project_3d_to_2d(p1_3d, self.projection_type)
                p2_2d = project_3d_to_2d(p2_3d, self.projection_type)
                
                painter.drawLine(QPointF(p1_2d[0], p1_2d[1]), 
                               QPointF(p2_2d[0], p2_2d[1]))
        
        # 绘制v方向的线
        for j in range(len(self.surface_points[0])):
            for i in range(len(self.surface_points) - 1):
                p1_3d = self.surface_points[i][j]
                p2_3d = self.surface_points[i + 1][j]
                
                p1_2d = project_3d_to_2d(p1_3d, self.projection_type)
                p2_2d = project_3d_to_2d(p2_3d, self.projection_type)
                
                painter.drawLine(QPointF(p1_2d[0], p1_2d[1]), 
                               QPointF(p2_2d[0], p2_2d[1]))
    
    def _draw_filled_surface(self, painter):
        """绘制填充曲面"""
        painter.setBrush(QBrush(self.fill_color))
        painter.setPen(QPen(Qt.PenStyle.NoPen))
        
        # 将曲面分解为小四边形并填充
        for i in range(len(self.surface_points) - 1):
            for j in range(len(self.surface_points[i]) - 1):
                # 获取四个顶点
                p1_3d = self.surface_points[i][j]
                p2_3d = self.surface_points[i][j + 1]
                p3_3d = self.surface_points[i + 1][j + 1]
                p4_3d = self.surface_points[i + 1][j]
                
                # 投影到2D
                p1_2d = project_3d_to_2d(p1_3d, self.projection_type)
                p2_2d = project_3d_to_2d(p2_3d, self.projection_type)
                p3_2d = project_3d_to_2d(p3_3d, self.projection_type)
                p4_2d = project_3d_to_2d(p4_3d, self.projection_type)
                
                # 计算颜色（根据颜色模式）
                if self.color_mode == "gradient":
                    # 根据位置渐变
                    t = i / (len(self.surface_points) - 1)
                    color = self._interpolate_color(self.gradient_start_color, 
                                                    self.gradient_end_color, t)
                elif self.color_mode == "height":
                    # 根据高度(z值)渐变
                    avg_z = (p1_3d.z + p2_3d.z + p3_3d.z + p4_3d.z) / 4
                    # 归一化z值到[0, 1]
                    z_min = min(p.z for row in self.surface_points for p in row)
                    z_max = max(p.z for row in self.surface_points for p in row)
                    if z_max - z_min > 0:
                        t = (avg_z - z_min) / (z_max - z_min)
                    else:
                        t = 0.5
                    color = self._interpolate_color(QColor("#0000ff"), QColor("#ff0000"), t)
                else:
                    color = self.fill_color
                
                # 设置颜色并绘制四边形
                painter.setBrush(QBrush(color))
                polygon = QPolygonF([
                    QPointF(p1_2d[0], p1_2d[1]),
                    QPointF(p2_2d[0], p2_2d[1]),
                    QPointF(p3_2d[0], p3_2d[1]),
                    QPointF(p4_2d[0], p4_2d[1])
                ])
                painter.drawPolygon(polygon)
    
    def _interpolate_color(self, color1, color2, t):
        """在两个颜色之间插值"""
        r = int(color1.red() * (1 - t) + color2.red() * t)
        g = int(color1.green() * (1 - t) + color2.green() * t)
        b = int(color1.blue() * (1 - t) + color2.blue() * t)
        return QColor(r, g, b)
    
    def _draw_control_grid(self, painter):
        """绘制控制点网格"""
        pen = QPen(QColor("#ff0000"))
        pen.setWidth(1)
        pen.setDashPattern([3, 3])
        painter.setPen(pen)
        
        # 绘制控制网格线
        for i in range(4):
            for j in range(3):
                p1 = self.control_grid[i][j]
                p2 = self.control_grid[i][j + 1]
                
                # 应用旋转
                center = self._get_surface_center()
                p1_rot = rotate_3d_point(p1, self.rotation_x, self.rotation_y, 
                                        self.rotation_z, center)
                p2_rot = rotate_3d_point(p2, self.rotation_x, self.rotation_y, 
                                        self.rotation_z, center)
                
                p1_2d = project_3d_to_2d(p1_rot, self.projection_type)
                p2_2d = project_3d_to_2d(p2_rot, self.projection_type)
                
                painter.drawLine(QPointF(p1_2d[0], p1_2d[1]), 
                               QPointF(p2_2d[0], p2_2d[1]))
        
        for j in range(4):
            for i in range(3):
                p1 = self.control_grid[i][j]
                p2 = self.control_grid[i + 1][j]
                
                # 应用旋转
                center = self._get_surface_center()
                p1_rot = rotate_3d_point(p1, self.rotation_x, self.rotation_y, 
                                        self.rotation_z, center)
                p2_rot = rotate_3d_point(p2, self.rotation_x, self.rotation_y, 
                                        self.rotation_z, center)
                
                p1_2d = project_3d_to_2d(p1_rot, self.projection_type)
                p2_2d = project_3d_to_2d(p2_rot, self.projection_type)
                
                painter.drawLine(QPointF(p1_2d[0], p1_2d[1]), 
                               QPointF(p2_2d[0], p2_2d[1]))
        
        # 绘制控制点
        for i in range(4):
            for j in range(4):
                p = self.control_grid[i][j]
                
                # 应用旋转
                center = self._get_surface_center()
                p_rot = rotate_3d_point(p, self.rotation_x, self.rotation_y, 
                                       self.rotation_z, center)
                
                p_2d = project_3d_to_2d(p_rot, self.projection_type)
                
                if (i, j) == self.dragging_point_index:
                    painter.setBrush(QBrush(QColor("#ffff00")))
                else:
                    painter.setBrush(QBrush(QColor("#ff0000")))
                
                painter.setPen(QPen(QColor("#ffffff"), 2))
                painter.drawEllipse(QPointF(p_2d[0], p_2d[1]), 5, 5)
    
    def draw_selection_handles(self, painter):
        """绘制选择标记"""
        pen = QPen(QColor("#00ff00"))
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(QBrush())
        
        bounds = self.get_bounds()
        painter.drawRect(bounds)
    
    def is_hit(self, point):
        """检查点是否在曲面上"""
        # 检查是否点击了控制点
        for i in range(4):
            for j in range(4):
                cp = self.control_grid[i][j]
                center = self._get_surface_center()
                cp_rot = rotate_3d_point(cp, self.rotation_x, self.rotation_y, 
                                        self.rotation_z, center)
                cp_2d = project_3d_to_2d(cp_rot, self.projection_type)
                
                dist = math.sqrt((point.x() - cp_2d[0]) ** 2 + (point.y() - cp_2d[1]) ** 2)
                if dist <= 8:
                    return True
        
        # 检查是否在曲面区域内
        bounds = self.get_bounds()
        return bounds.contains(point)
    
    def hit_control_point(self, point):
        """检查是否点击了控制点，返回控制点索引 (i, j)"""
        for i in range(4):
            for j in range(4):
                cp = self.control_grid[i][j]
                center = self._get_surface_center()
                cp_rot = rotate_3d_point(cp, self.rotation_x, self.rotation_y, 
                                        self.rotation_z, center)
                cp_2d = project_3d_to_2d(cp_rot, self.projection_type)
                
                dist = math.sqrt((point.x() - cp_2d[0]) ** 2 + (point.y() - cp_2d[1]) ** 2)
                if dist <= 8:
                    return (i, j)
        return (-1, -1)
    
    def get_bounds(self):
        """获取边界矩形"""
        if not self.surface_points:
            return QRectF(0, 0, 0, 0)
        
        xs = []
        ys = []
        
        for row in self.surface_points:
            for point in row:
                p_2d = project_3d_to_2d(point, self.projection_type)
                xs.append(p_2d[0])
                ys.append(p_2d[1])
        
        min_x = min(xs)
        max_x = max(xs)
        min_y = min(ys)
        max_y = max(ys)
        
        margin = 10
        return QRectF(min_x - margin, min_y - margin,
                     max_x - min_x + 2 * margin, max_y - min_y + 2 * margin)
    
    def move(self, dx, dy):
        """移动曲面"""
        for i in range(4):
            for j in range(4):
                self.control_grid[i][j].x += dx
                self.control_grid[i][j].y += dy
        self._generate_surface()
    
    def update_points(self, new_point):
        """更新点（在绘制过程中）"""
        pass
    
    def rotate(self, angle_x=0, angle_y=0, angle_z=0):
        """旋转曲面"""
        self.rotation_x += angle_x
        self.rotation_y += angle_y
        self.rotation_z += angle_z
        self._generate_surface()
    
    def scale(self, scale_factor):
        """缩放曲面"""
        center = self._get_surface_center()
        for i in range(4):
            for j in range(4):
                cp = self.control_grid[i][j]
                cp.x = center.x + (cp.x - center.x) * scale_factor
                cp.y = center.y + (cp.y - center.y) * scale_factor
                cp.z = center.z + (cp.z - center.z) * scale_factor
        self._generate_surface()
    
    def to_dict(self):
        """转换为字典"""
        grid_data = []
        for row in self.control_grid:
            row_data = [p.to_tuple() for p in row]
            grid_data.append(row_data)
        
        return {
            "type": "bezier_surface",
            "control_grid": grid_data,
            "display_mode": self.display_mode,
            "color_mode": self.color_mode,
            "rotation_x": self.rotation_x,
            "rotation_y": self.rotation_y,
            "rotation_z": self.rotation_z,
            "properties": self.get_properties()
        }
    
    @classmethod
    def from_dict(cls, data):
        """从字典创建曲面"""
        grid_data = data["control_grid"]
        control_grid = []
        for row_data in grid_data:
            row = [Point3D.from_tuple(p) for p in row_data]
            control_grid.append(row)
        
        surface = cls(control_grid)
        surface.display_mode = data.get("display_mode", "wireframe")
        surface.color_mode = data.get("color_mode", "gradient")
        surface.rotation_x = data.get("rotation_x", 0)
        surface.rotation_y = data.get("rotation_y", 0)
        surface.rotation_z = data.get("rotation_z", 0)
        surface.set_properties(data["properties"])
        surface._generate_surface()
        return surface
