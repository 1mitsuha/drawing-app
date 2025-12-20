"""
参数曲面模块 - 重新实现
包含：
1. 双三次Bézier曲面 (基于De Casteljau算法和张量积原理)
2. 三边Bézier曲面 (基于重心坐标)
3. 两种可视化模式：网格线显示、曲面填充（Z-Buffer深度测试）
"""

import math
import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QPolygonF, QImage, QPainterPath
from .shapes import Shape


class Point3D:
    """3D点类"""
    
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)
    
    def __repr__(self):
        return f"Point3D({self.x:.2f}, {self.y:.2f}, {self.z:.2f})"
    
    def __add__(self, other):
        return Point3D(self.x + other.x, self.y + other.y, self.z + other.z)
    
    def __sub__(self, other):
        return Point3D(self.x - other.x, self.y - other.y, self.z - other.z)
    
    def __mul__(self, scalar):
        return Point3D(self.x * scalar, self.y * scalar, self.z * scalar)
    
    def __truediv__(self, scalar):
        return Point3D(self.x / scalar, self.y / scalar, self.z / scalar)
    
    def to_tuple(self):
        return (self.x, self.y, self.z)
    
    @classmethod
    def from_tuple(cls, t):
        return cls(t[0], t[1], t[2])
    
    def copy(self):
        return Point3D(self.x, self.y, self.z)


def de_casteljau_1d(points, t):
    """
    一维De Casteljau算法
    
    参数:
        points: Point3D列表
        t: 参数值 [0, 1]
    返回:
        Point3D 曲线上的点
    """
    if len(points) == 1:
        return points[0].copy()
    
    # 递归计算
    new_points = []
    for i in range(len(points) - 1):
        # 线性插值: P'_i = (1-t) * P_i + t * P_{i+1}
        p = points[i] * (1 - t) + points[i + 1] * t
        new_points.append(p)
    
    return de_casteljau_1d(new_points, t)


def bezier_surface_point_decasteljau(control_grid, u, v):
    """
    使用De Casteljau算法计算双三次Bézier曲面上的点
    基于张量积原理：先对每行应用De Casteljau，再对结果列应用De Casteljau
    
    参数:
        control_grid: 4x4控制点网格 [[Point3D, ...], ...]
        u, v: 参数值 [0, 1]
    返回:
        Point3D 曲面上的点
    """
    # Step 1: 行归约 - 对每一行应用De Casteljau算法
    intermediate_points = []
    for row in control_grid:
        # 每一行是一条Bézier曲线，使用参数u计算中间点
        point = de_casteljau_1d(row, u)
        intermediate_points.append(point)
    
    # Step 2: 列计算 - 对中间点列表应用De Casteljau算法
    # 现在有4个中间点，使用参数v计算最终点
    final_point = de_casteljau_1d(intermediate_points, v)
    
    return final_point


def de_casteljau_triangular(control_points, u, v, w):
    """
    三角域De Casteljau算法
    
    使用Bernstein多项式直接计算三边Bézier曲面上的点
    
    参数:
        control_points: 控制点列表（金字塔形数据结构），10个点用于三次曲面
                       索引方式: points[层][行内索引]
                       层0: [P300]
                       层1: [P210, P201]
                       层2: [P120, P111, P102]
                       层3: [P030, P021, P012, P003]
        u, v, w: 重心坐标，满足 u + v + w = 1
    返回:
        Point3D 曲面上的点
    """
    # 安全检查：确保控制点结构正确
    if len(control_points) < 4:
        # 控制点不足，返回第一个控制点
        if control_points and control_points[0]:
            return control_points[0][0].copy()
        return Point3D(0, 0, 0)
    
    # 检查每层的点数
    if (len(control_points[0]) < 1 or len(control_points[1]) < 2 or 
        len(control_points[2]) < 3 or len(control_points[3]) < 4):
        # 控制点不足，返回第一个控制点
        return control_points[0][0].copy()
    
    # 三次三边Bezier曲面的Bernstein多项式：
    # P(u,v,w) = Σ_{i+j+k=3} (3!/(i!j!k!)) * u^i * v^j * w^k * P_{ijk}
    #
    # 展开为：
    # P = u³*P300 + 3u²v*P210 + 3u²w*P201 
    #   + 3uv²*P120 + 6uvw*P111 + 3uw²*P102
    #   + v³*P030 + 3v²w*P021 + 3vw²*P012 + w³*P003
    
    # 获取控制点（按照金字塔结构）
    # 层0: P300
    P300 = control_points[0][0]
    # 层1: P210, P201
    P210 = control_points[1][0]
    P201 = control_points[1][1]
    # 层2: P120, P111, P102
    P120 = control_points[2][0]
    P111 = control_points[2][1]
    P102 = control_points[2][2]
    # 层3: P030, P021, P012, P003
    P030 = control_points[3][0]
    P021 = control_points[3][1]
    P012 = control_points[3][2]
    P003 = control_points[3][3]
    
    # 计算Bernstein多项式的系数
    u2 = u * u
    u3 = u2 * u
    v2 = v * v
    v3 = v2 * v
    w2 = w * w
    w3 = w2 * w
    
    # 计算曲面点
    result = P300 * u3
    result = result + P210 * (3 * u2 * v)
    result = result + P201 * (3 * u2 * w)
    result = result + P120 * (3 * u * v2)
    result = result + P111 * (6 * u * v * w)
    result = result + P102 * (3 * u * w2)
    result = result + P030 * v3
    result = result + P021 * (3 * v2 * w)
    result = result + P012 * (3 * v * w2)
    result = result + P003 * w3
    
    return result


def triangular_bezier_point_decasteljau(control_points, u, v):
    """
    计算三边Bézier曲面上的点（使用De Casteljau算法）
    
    参数:
        control_points: 10个控制点的列表（三次曲面）
                       排列顺序：[[P300], [P210, P201], [P120, P111, P102], [P030, P021, P012, P003]]
        u, v: 参数值，满足 u + v <= 1
    返回:
        Point3D 曲面上的点
    """
    # 钳位参数到有效范围，避免浮点误差导致的问题
    eps = 1e-10
    u = max(0.0, min(1.0, u))
    v = max(0.0, min(1.0, v))
    w = 1.0 - u - v
    
    # 如果w为负（由于浮点误差），重新归一化
    if w < -eps:
        # 超出三角形域，钳位到边界
        total = u + v
        if total > eps:
            u = u / total
            v = v / total
            w = 0.0
        else:
            u = 1.0
            v = 0.0
            w = 0.0
    elif w < 0:
        w = 0.0
    
    return de_casteljau_triangular(control_points, u, v, w)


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


def project_3d_to_2d(point3d, view_type="orthographic", distance=500, scale=1.0, center_2d=None):
    """
    将3D点投影到2D屏幕
    
    参数:
        point3d: Point3D对象
        view_type: "orthographic" (正交投影) 或 "perspective" (透视投影)
        distance: 观察距离（用于透视投影）
        scale: 缩放因子
        center_2d: 缩放中心点 (x, y)，如果提供，则缩放相对于此中心进行
    返回:
        (x, y, z) - x,y是2D坐标，z用于深度测试
    """
    if view_type == "orthographic":
        # 正交投影：直接丢弃z坐标
        x_2d = point3d.x
        y_2d = point3d.y
    else:
        # 透视投影
        if distance - point3d.z == 0:
            x_2d = point3d.x
            y_2d = point3d.y
        else:
            s = distance / (distance - point3d.z)
            x_2d = point3d.x * s
            y_2d = point3d.y * s
    
    # 应用缩放：相对于中心点进行
    if center_2d is not None:
        # 缩放相对于指定中心
        x_2d = center_2d[0] + (x_2d - center_2d[0]) * scale
        y_2d = center_2d[1] + (y_2d - center_2d[1]) * scale
    else:
        # 传统方式：相对于原点缩放
        x_2d *= scale
        y_2d *= scale
    
    return (x_2d, y_2d, point3d.z)


class ZBuffer:
    """Z-Buffer深度缓存"""
    
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.reset()
    
    def reset(self):
        """重置深度缓存"""
        # 使用负无穷初始化（Z越大越近）
        self.buffer = np.full((self.height, self.width), -float('inf'), dtype=np.float32)
        # 颜色缓存（RGBA格式，背景透明）
        self.color_buffer = np.zeros((self.height, self.width, 4), dtype=np.uint8)
    
    def test_and_set(self, x, y, z, color):
        """
        深度测试并设置像素
        
        参数:
            x, y: 像素坐标
            z: 深度值
            color: QColor对象
        返回:
            bool: 是否通过深度测试
        """
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        
        # 深度测试：Z越大越近
        if z > self.buffer[y, x]:
            self.buffer[y, x] = z
            self.color_buffer[y, x] = [color.red(), color.green(), color.blue(), 255]  # RGBA
            return True
        return False
    
    def get_image(self):
        """获取渲染结果的QImage"""
        # 创建QImage（RGBA格式，支持透明）
        height, width = self.color_buffer.shape[:2]
        bytes_per_line = 4 * width
        image = QImage(self.color_buffer.data, width, height, bytes_per_line, QImage.Format.Format_RGBA8888)
        return image.copy()


def rasterize_triangle(zbuffer, v0, v1, v2, c0, c1, c2, z0, z1, z2):
    """
    使用NumPy向量化光栅化填充三角形（带Z-Buffer深度测试）
    
    参数:
        zbuffer: ZBuffer对象
        v0, v1, v2: 三角形顶点的2D坐标 (x, y)
        c0, c1, c2: 三角形顶点的颜色 (QColor)
        z0, z1, z2: 三角形顶点的深度值
    """
    # 计算包围盒
    min_x = max(0, int(min(v0[0], v1[0], v2[0])))
    max_x = min(zbuffer.width - 1, int(max(v0[0], v1[0], v2[0])))
    min_y = max(0, int(min(v0[1], v1[1], v2[1])))
    max_y = min(zbuffer.height - 1, int(max(v0[1], v1[1], v2[1])))
    
    if min_x > max_x or min_y > max_y:
        return
    
    # 生成像素坐标网格
    xs = np.arange(min_x, max_x + 1) + 0.5
    ys = np.arange(min_y, max_y + 1) + 0.5
    xx, yy = np.meshgrid(xs, ys)
    
    # 向量化计算重心坐标
    x0, y0 = v0
    x1, y1 = v1
    x2, y2 = v2
    
    denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(denom) < 1e-10:
        return  # 退化三角形
    
    alpha = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / denom
    beta = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / denom
    gamma = 1.0 - alpha - beta
    
    # 筛选在三角形内的像素
    inside = (alpha >= 0) & (beta >= 0) & (gamma >= 0)
    
    if not np.any(inside):
        return
    
    # 提取在三角形内的像素坐标和重心坐标
    ys_inside, xs_inside = np.where(inside)
    xs_pixel = xs_inside + min_x
    ys_pixel = ys_inside + min_y
    alpha_inside = alpha[inside]
    beta_inside = beta[inside]
    gamma_inside = gamma[inside]
    
    # 向量化计算深度
    z_vals = alpha_inside * z0 + beta_inside * z1 + gamma_inside * z2
    
    # 向量化计算颜色
    r0, g0, b0 = c0.red(), c0.green(), c0.blue()
    r1, g1, b1 = c1.red(), c1.green(), c1.blue()
    r2, g2, b2 = c2.red(), c2.green(), c2.blue()
    
    r_vals = (alpha_inside * r0 + beta_inside * r1 + gamma_inside * r2).astype(np.uint8)
    g_vals = (alpha_inside * g0 + beta_inside * g1 + gamma_inside * g2).astype(np.uint8)
    b_vals = (alpha_inside * b0 + beta_inside * b1 + gamma_inside * b2).astype(np.uint8)
    
    # 批量深度测试和像素设置（使用NumPy高级索引）
    xs_int = xs_pixel.astype(np.int32)
    ys_int = ys_pixel.astype(np.int32)
    
    # 获取当前深度值
    current_depths = zbuffer.buffer[ys_int, xs_int]
    
    # 找出需要更新的像素（深度测试通过：Z越大越近）
    update_mask = z_vals > current_depths
    
    if np.any(update_mask):
        # 只更新通过深度测试的像素
        update_ys = ys_int[update_mask]
        update_xs = xs_int[update_mask]
        
        zbuffer.buffer[update_ys, update_xs] = z_vals[update_mask]
        zbuffer.color_buffer[update_ys, update_xs, 0] = r_vals[update_mask]
        zbuffer.color_buffer[update_ys, update_xs, 1] = g_vals[update_mask]
        zbuffer.color_buffer[update_ys, update_xs, 2] = b_vals[update_mask]
        zbuffer.color_buffer[update_ys, update_xs, 3] = 255


class BicubicBezierSurface(Shape):
    """
    双三次Bézier曲面类（基于De Casteljau算法）
    使用4x4控制点网格
    """
    
    def __init__(self, control_grid=None):
        super().__init__()
        self.shape_type = 'bicubic_bezier_surface'
        
        # 控制点网格 (4x4)
        if control_grid is None:
            self.control_grid = self._create_default_grid()
        else:
            self.control_grid = control_grid
        
        # 渲染参数
        self.display_mode = "wireframe"  # "wireframe" 或 "filled"
        self.sample_rate_u = 20  # u方向采样率
        self.sample_rate_v = 20  # v方向采样率
        self.show_control_grid = False  # 默认不显示，选中后才显示
        self.dragging_point_index = (-1, -1)
        
        # 3D变换
        self.rotation_x = 0
        self.rotation_y = 0
        self.rotation_z = 0
        self.projection_type = "orthographic"
        self.scale = 1.0
        
        # 坐标轴显示
        self.show_axes = False  # 是否显示XYZ坐标轴
        self.axes_length = 100  # 坐标轴长度
        
        # Z-Buffer（用于填充模式）
        self.zbuffer = None
        
        # 曲面填充渐变颜色
        self.surface_gradient_start = QColor(0, 0, 255)  # 蓝色
        self.surface_gradient_end = QColor(255, 0, 0)    # 红色
        
        # 渲染缓存（避免每帧重新光栅化）
        self._cached_fill_image = None
        self._cache_valid = False
        
        # 缓存的曲面点
        self.surface_points = []
        self._generate_surface()
    
    def _create_default_grid(self):
        """创建默认的4x4控制点网格"""
        grid = []
        for i in range(4):
            row = []
            for j in range(4):
                x = i * 80 - 120
                y = j * 80 - 120
                z = 30 * math.sin(i * 0.7) * math.cos(j * 0.7)
                row.append(Point3D(x, y, z))
            grid.append(row)
        return grid
    
    def _generate_surface(self):
        """生成曲面上的采样点"""
        self.surface_points = []
        self._cache_valid = False  # 使渲染缓存失效
        
        for i in range(self.sample_rate_u + 1):
            row = []
            u = i / self.sample_rate_u
            for j in range(self.sample_rate_v + 1):
                v = j / self.sample_rate_v
                # 使用De Casteljau算法计算曲面点
                point = bezier_surface_point_decasteljau(self.control_grid, u, v)
                
                # 应用旋转
                if self.rotation_x != 0 or self.rotation_y != 0 or self.rotation_z != 0:
                    center = self._get_surface_center()
                    point = rotate_3d_point(point, self.rotation_x, self.rotation_y,
                                          self.rotation_z, center)
                
                row.append(point)
            self.surface_points.append(row)
    
    def _get_surface_center(self):
        """获取曲面中心点"""
        x_sum = y_sum = z_sum = 0
        count = 0
        for row in self.control_grid:
            for point in row:
                x_sum += point.x
                y_sum += point.y
                z_sum += point.z
                count += 1
        return Point3D(x_sum / count, y_sum / count, z_sum / count)
    
    def _get_2d_center(self):
        """获取曲面在2D屏幕上的中心位置（不带缩放）"""
        center_3d = self._get_surface_center()
        # 应用旋转
        if self.rotation_x != 0 or self.rotation_y != 0 or self.rotation_z != 0:
            center_3d = rotate_3d_point(center_3d, self.rotation_x, self.rotation_y,
                                        self.rotation_z, center_3d)
        # 投影到2D（不带缩放）
        center_2d = project_3d_to_2d(center_3d, self.projection_type, scale=1.0)
        return (center_2d[0], center_2d[1])
    
    def apply_transform(self, painter):
        """重写：3D曲面不使用Shape的2D变换"""
        return False
    
    def draw(self, painter):
        """绘制Bézier曲面"""
        if not self.surface_points:
            return
        
        # 绘制坐标轴（在曲面之前绘制，作为背景参考）
        if self.show_axes:
            self._draw_axes(painter)
        
        # 根据模式绘制
        if self.display_mode == "wireframe":
            self._draw_wireframe(painter)
        elif self.display_mode == "filled":
            self._draw_filled_surface(painter)
        
        # 绘制控制网格（仅在选中时显示）
        if self.selected:
            self._draw_control_grid(painter)
        
        if self.selected:
            self.draw_selection_handles(painter)
    
    def _draw_axes(self, painter):
        """绘制3D坐标轴（带立体感和箭头）"""
        center_3d = self._get_surface_center()
        center_2d = self._get_2d_center()
        
        # 轴线长度随缩放变化
        axis_length = self.axes_length * self.scale
        
        # X轴（红色）- 向右
        x_end = Point3D(center_3d.x + axis_length, center_3d.y, center_3d.z)
        # Y轴（绿色）- 向下
        y_end = Point3D(center_3d.x, center_3d.y + axis_length, center_3d.z)
        # Z轴（蓝色）- 向外（屏幕外）
        z_end = Point3D(center_3d.x, center_3d.y, center_3d.z + axis_length)
        
        # 负方向端点（用于绘制完整坐标轴）
        x_neg = Point3D(center_3d.x - axis_length * 0.3, center_3d.y, center_3d.z)
        y_neg = Point3D(center_3d.x, center_3d.y - axis_length * 0.3, center_3d.z)
        z_neg = Point3D(center_3d.x, center_3d.y, center_3d.z - axis_length * 0.3)
        
        # 应用旋转变换
        if self.rotation_x != 0 or self.rotation_y != 0 or self.rotation_z != 0:
            x_end = rotate_3d_point(x_end, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
            y_end = rotate_3d_point(y_end, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
            z_end = rotate_3d_point(z_end, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
            x_neg = rotate_3d_point(x_neg, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
            y_neg = rotate_3d_point(y_neg, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
            z_neg = rotate_3d_point(z_neg, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
        
        # 投影到2D
        origin_2d = project_3d_to_2d(center_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
        x_2d = project_3d_to_2d(x_end, self.projection_type, scale=self.scale, center_2d=center_2d)
        y_2d = project_3d_to_2d(y_end, self.projection_type, scale=self.scale, center_2d=center_2d)
        z_2d = project_3d_to_2d(z_end, self.projection_type, scale=self.scale, center_2d=center_2d)
        x_neg_2d = project_3d_to_2d(x_neg, self.projection_type, scale=self.scale, center_2d=center_2d)
        y_neg_2d = project_3d_to_2d(y_neg, self.projection_type, scale=self.scale, center_2d=center_2d)
        z_neg_2d = project_3d_to_2d(z_neg, self.projection_type, scale=self.scale, center_2d=center_2d)
        
        ox, oy = origin_2d[0], origin_2d[1]
        
        # 辅助函数：绘制带箭头的轴线
        def draw_axis_with_arrow(start, end, color, label, is_neg_start=None):
            # 计算方向向量
            dx = end[0] - ox
            dy = end[1] - oy
            length = (dx*dx + dy*dy) ** 0.5
            if length < 1:
                return
            
            # 单位向量
            ux, uy = dx / length, dy / length
            
            # 绘制阴影（立体感）
            shadow_pen = QPen(QColor(50, 50, 50, 80))
            shadow_pen.setWidth(4)
            painter.setPen(shadow_pen)
            painter.drawLine(QPointF(ox + 2, oy + 2), QPointF(end[0] + 2, end[1] + 2))
            
            # 绘制负方向（虚线，较短）
            if is_neg_start:
                neg_pen = QPen(color)
                neg_pen.setWidth(2)
                neg_pen.setStyle(Qt.PenStyle.DashLine)
                painter.setPen(neg_pen)
                painter.drawLine(QPointF(is_neg_start[0], is_neg_start[1]), QPointF(ox, oy))
            
            # 绘制主轴线
            pen = QPen(color)
            pen.setWidth(3)
            painter.setPen(pen)
            painter.drawLine(QPointF(ox, oy), QPointF(end[0], end[1]))
            
            # 绘制箭头
            arrow_size = min(15, length * 0.15)
            # 箭头两翼的角度
            angle1 = math.atan2(uy, ux) + math.radians(150)
            angle2 = math.atan2(uy, ux) - math.radians(150)
            
            arrow1_x = end[0] + arrow_size * math.cos(angle1)
            arrow1_y = end[1] + arrow_size * math.sin(angle1)
            arrow2_x = end[0] + arrow_size * math.cos(angle2)
            arrow2_y = end[1] + arrow_size * math.sin(angle2)
            
            # 填充箭头
            arrow_path = QPainterPath()
            arrow_path.moveTo(end[0], end[1])
            arrow_path.lineTo(arrow1_x, arrow1_y)
            arrow_path.lineTo(arrow2_x, arrow2_y)
            arrow_path.closeSubpath()
            
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawPath(arrow_path)
            
            # 绘制标签（带背景）
            font = painter.font()
            font.setBold(True)
            font.setPointSize(10)
            painter.setFont(font)
            
            label_x = end[0] + ux * 12
            label_y = end[1] + uy * 12
            
            # 标签背景
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor(255, 255, 255, 200)))
            painter.drawEllipse(QPointF(label_x, label_y), 10, 10)
            
            # 标签文字
            painter.setPen(QPen(color))
            painter.drawText(QPointF(label_x - 4, label_y + 4), label)
        
        # 按深度排序绘制（远的先画）
        axes = [
            (z_2d, QColor(0, 100, 255), "Z", z_neg_2d, z_end.z),
            (y_2d, QColor(0, 200, 0), "Y", y_neg_2d, y_end.z),
            (x_2d, QColor(255, 50, 50), "X", x_neg_2d, x_end.z),
        ]
        # 按Z深度排序，远的先画
        axes.sort(key=lambda a: a[4])
        
        for end_2d, color, label, neg_2d, _ in axes:
            draw_axis_with_arrow((ox, oy), (end_2d[0], end_2d[1]), color, label, (neg_2d[0], neg_2d[1]))
    
    def _draw_wireframe(self, painter):
        """绘制网格线模式"""
        pen = QPen(self.line_color)
        pen.setWidth(self.line_width)
        painter.setPen(pen)
        painter.setBrush(QBrush())
        
        center_2d = self._get_2d_center()  # 获取2D中心用于缩放
        
        # 绘制U线
        for i in range(len(self.surface_points)):
            for j in range(len(self.surface_points[i]) - 1):
                p1_3d = self.surface_points[i][j]
                p2_3d = self.surface_points[i][j + 1]
                
                p1_2d = project_3d_to_2d(p1_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                p2_2d = project_3d_to_2d(p2_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                
                painter.drawLine(QPointF(p1_2d[0], p1_2d[1]),
                               QPointF(p2_2d[0], p2_2d[1]))
        
        # 绘制V线
        for j in range(len(self.surface_points[0])):
            for i in range(len(self.surface_points) - 1):
                p1_3d = self.surface_points[i][j]
                p2_3d = self.surface_points[i + 1][j]
                
                p1_2d = project_3d_to_2d(p1_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                p2_2d = project_3d_to_2d(p2_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                
                painter.drawLine(QPointF(p1_2d[0], p1_2d[1]),
                               QPointF(p2_2d[0], p2_2d[1]))
    
    def _draw_filled_surface(self, painter):
        """绘制填充曲面模式（使用Z-Buffer，带缓存优化）"""
        # 获取2D中心用于缩放
        center_2d = self._get_2d_center()
        
        # 计算曲面在2D空间的边界
        all_points_2d = []
        for row in self.surface_points:
            for point in row:
                p_2d = project_3d_to_2d(point, self.projection_type, scale=self.scale, center_2d=center_2d)
                all_points_2d.append(p_2d)
        
        if not all_points_2d:
            return
        
        # 计算边界框（带margin）
        xs = [p[0] for p in all_points_2d]
        ys = [p[1] for p in all_points_2d]
        min_x = int(min(xs)) - 5
        max_x = int(max(xs)) + 5
        min_y = int(min(ys)) - 5
        max_y = int(max(ys)) + 5
        
        # 计算局部缓冲区大小
        buf_width = max_x - min_x + 1
        buf_height = max_y - min_y + 1
        
        if buf_width <= 0 or buf_height <= 0:
            return
        
        # 检查缓存是否有效
        if self._cache_valid and self._cached_fill_image is not None:
            # 绘制缓存图像到正确位置
            if hasattr(self, '_cache_offset'):
                painter.drawImage(int(self._cache_offset[0]), int(self._cache_offset[1]), self._cached_fill_image)
            return
        
        # 初始化局部Z-Buffer（只覆盖曲面区域）
        self.zbuffer = ZBuffer(buf_width, buf_height)
        self.zbuffer.reset()
        
        # 离散化：将曲面切分成小三角形
        for i in range(len(self.surface_points) - 1):
            for j in range(len(self.surface_points[i]) - 1):
                # 获取四个顶点
                p1_3d = self.surface_points[i][j]
                p2_3d = self.surface_points[i][j + 1]
                p3_3d = self.surface_points[i + 1][j + 1]
                p4_3d = self.surface_points[i + 1][j]
                
                # 投影到2D并转换到局部坐标
                p1 = project_3d_to_2d(p1_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                p2 = project_3d_to_2d(p2_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                p3 = project_3d_to_2d(p3_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                p4 = project_3d_to_2d(p4_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                
                # 转换到局部坐标（相对于缓冲区）
                p1_local = (p1[0] - min_x, p1[1] - min_y)
                p2_local = (p2[0] - min_x, p2[1] - min_y)
                p3_local = (p3[0] - min_x, p3[1] - min_y)
                p4_local = (p4[0] - min_x, p4[1] - min_y)
                
                # 计算颜色（根据高度）
                t1 = i / (len(self.surface_points) - 1)
                t2 = (i + 1) / (len(self.surface_points) - 1)
                c1 = self._get_color_by_parameter(t1)
                c2 = self._get_color_by_parameter(t2)
                
                # 将四边形分成两个三角形并光栅化
                # 三角形1: p1, p2, p3
                rasterize_triangle(
                    self.zbuffer,
                    p1_local,
                    p2_local,
                    p3_local,
                    c1, c1, c2,
                    p1[2], p2[2], p3[2]
                )
                
                # 三角形2: p1, p3, p4
                rasterize_triangle(
                    self.zbuffer,
                    p1_local,
                    p3_local,
                    p4_local,
                    c1, c2, c2,
                    p1[2], p3[2], p4[2]
                )
        
        # 将Z-Buffer的结果绘制到画布并缓存
        self._cached_fill_image = self.zbuffer.get_image()
        self._cache_offset = (min_x, min_y)  # 记录绘制偏移
        self._cache_valid = True
        painter.drawImage(min_x, min_y, self._cached_fill_image)
    
    def _get_color_by_parameter(self, t):
        """根据参数t生成渐变颜色"""
        # 使用用户指定的起始和结束颜色进行插值
        t = max(0.0, min(1.0, t))
        r = int(self.surface_gradient_start.red() * (1 - t) + self.surface_gradient_end.red() * t)
        g = int(self.surface_gradient_start.green() * (1 - t) + self.surface_gradient_end.green() * t)
        b = int(self.surface_gradient_start.blue() * (1 - t) + self.surface_gradient_end.blue() * t)
        return QColor(r, g, b)
    
    def _draw_control_grid(self, painter):
        """绘制控制点网格"""
        pen = QPen(QColor("#ff0000"))
        pen.setWidth(1)
        pen.setDashPattern([3, 3])
        painter.setPen(pen)
        
        center = self._get_surface_center()
        center_2d = self._get_2d_center()  # 获取2D中心用于缩放
        
        # 绘制控制网格线
        for i in range(4):
            for j in range(3):
                p1 = self.control_grid[i][j]
                p2 = self.control_grid[i][j + 1]
                
                p1_rot = rotate_3d_point(p1, self.rotation_x, self.rotation_y,
                                        self.rotation_z, center)
                p2_rot = rotate_3d_point(p2, self.rotation_x, self.rotation_y,
                                        self.rotation_z, center)
                
                p1_2d = project_3d_to_2d(p1_rot, self.projection_type, scale=self.scale, center_2d=center_2d)
                p2_2d = project_3d_to_2d(p2_rot, self.projection_type, scale=self.scale, center_2d=center_2d)
                
                painter.drawLine(QPointF(p1_2d[0], p1_2d[1]),
                               QPointF(p2_2d[0], p2_2d[1]))
        
        for j in range(4):
            for i in range(3):
                p1 = self.control_grid[i][j]
                p2 = self.control_grid[i + 1][j]
                
                p1_rot = rotate_3d_point(p1, self.rotation_x, self.rotation_y,
                                        self.rotation_z, center)
                p2_rot = rotate_3d_point(p2, self.rotation_x, self.rotation_y,
                                        self.rotation_z, center)
                
                p1_2d = project_3d_to_2d(p1_rot, self.projection_type, scale=self.scale, center_2d=center_2d)
                p2_2d = project_3d_to_2d(p2_rot, self.projection_type, scale=self.scale, center_2d=center_2d)
                
                painter.drawLine(QPointF(p1_2d[0], p1_2d[1]),
                               QPointF(p2_2d[0], p2_2d[1]))
        
        # 绘制控制点
        for i in range(4):
            for j in range(4):
                p = self.control_grid[i][j]
                p_rot = rotate_3d_point(p, self.rotation_x, self.rotation_y,
                                       self.rotation_z, center)
                p_2d = project_3d_to_2d(p_rot, self.projection_type, scale=self.scale, center_2d=center_2d)
                
                if (i, j) == self.dragging_point_index:
                    painter.setBrush(QBrush(QColor("#ffff00")))
                else:
                    painter.setBrush(QBrush(QColor("#ff0000")))
                
                painter.setPen(QPen(QColor("#ffffff"), 2))
                painter.drawEllipse(QPointF(p_2d[0], p_2d[1]), 5, 5)
    
    def hit_control_point(self, pos, threshold=10):
        """检测鼠标是否点击了控制点，返回(i, j)或(-1, -1)"""
        center = self._get_surface_center()
        center_2d = self._get_2d_center()  # 获取2D中心用于缩放
        
        for i in range(4):
            for j in range(4):
                p = self.control_grid[i][j]
                p_rot = rotate_3d_point(p, self.rotation_x, self.rotation_y,
                                       self.rotation_z, center)
                p_2d = project_3d_to_2d(p_rot, self.projection_type, scale=self.scale, center_2d=center_2d)
                
                dx = pos.x() - p_2d[0]
                dy = pos.y() - p_2d[1]
                distance = (dx*dx + dy*dy) ** 0.5
                
                if distance <= threshold:
                    return (i, j)
        
        return (-1, -1)
    
    def update_control_point(self, i, j, new_point):
        """更新控制点位置"""
        if 0 <= i < 4 and 0 <= j < 4:
            self.control_grid[i][j] = new_point
            self._generate_surface()
    
    def rotate(self, angle_x=0, angle_y=0, angle_z=0):
        """旋转曲面"""
        self.rotation_x += angle_x
        self.rotation_y += angle_y
        self.rotation_z += angle_z
        self._generate_surface()
    
    def draw_selection_handles(self, painter):
        """绘制选择标记"""
        pen = QPen(QColor("#00ff00"))
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(QBrush())
        bounds = self.get_bounds()
        painter.drawRect(bounds)
    
    def get_bounds(self):
        """获取边界矩形"""
        if not self.surface_points:
            return QRectF(0, 0, 0, 0)
        
        center_2d = self._get_2d_center()  # 获取2D中心用于缩放
        xs = []
        ys = []
        
        for row in self.surface_points:
            for point in row:
                p_2d = project_3d_to_2d(point, self.projection_type, scale=self.scale, center_2d=center_2d)
                xs.append(p_2d[0])
                ys.append(p_2d[1])
        
        min_x = min(xs)
        max_x = max(xs)
        min_y = min(ys)
        max_y = max(ys)
        
        margin = 10
        return QRectF(min_x - margin, min_y - margin,
                     max_x - min_x + 2 * margin, max_y - min_y + 2 * margin)
    
    def is_hit(self, point):
        """检查点是否在曲面上"""
        # 使用扩大的边界来提高选中容易度
        bounds = self.get_bounds()
        # 额外扩大边界，使缩放后的曲面更容易选中
        expanded_margin = max(20, 10 * self.scale)
        expanded_bounds = bounds.adjusted(-expanded_margin, -expanded_margin, 
                                          expanded_margin, expanded_margin)
        return expanded_bounds.contains(point)
    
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
    
    def scale_shape(self, scale_factor):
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
        """转换为字典（用于序列化）"""
        grid_data = []
        for row in self.control_grid:
            row_data = [p.to_tuple() for p in row]
            grid_data.append(row_data)
        
        return {
            "type": "bicubic_bezier_surface",
            "control_grid": grid_data,
            "display_mode": self.display_mode,
            "rotation_x": self.rotation_x,
            "rotation_y": self.rotation_y,
            "rotation_z": self.rotation_z,
            "projection_type": self.projection_type,
            "scale": self.scale,
            "sample_rate_u": self.sample_rate_u,
            "sample_rate_v": self.sample_rate_v,
            "surface_gradient_start": self.surface_gradient_start.name(),
            "surface_gradient_end": self.surface_gradient_end.name(),
            "properties": {
                "line_color": self.line_color.name(),
                "line_width": self.line_width,
                "fill_color": self.fill_color.name() if hasattr(self, 'fill_color') else "#ffffff"
            }
        }
    
    @classmethod
    def from_dict(cls, data):
        """从字典创建曲面（用于反序列化）"""
        grid_data = data["control_grid"]
        control_grid = []
        for row_data in grid_data:
            row = [Point3D.from_tuple(p) for p in row_data]
            control_grid.append(row)
        
        surface = cls(control_grid)
        surface.display_mode = data.get("display_mode", "wireframe")
        surface.rotation_x = data.get("rotation_x", 0)
        surface.rotation_y = data.get("rotation_y", 0)
        surface.rotation_z = data.get("rotation_z", 0)
        surface.projection_type = data.get("projection_type", "orthographic")
        surface.scale = data.get("scale", 1.0)
        surface.sample_rate_u = data.get("sample_rate_u", 20)
        surface.sample_rate_v = data.get("sample_rate_v", 20)
        
        # 恢复属性
        if "properties" in data:
            props = data["properties"]
            surface.line_color = QColor(props.get("line_color", "#000000"))
            surface.line_width = props.get("line_width", 2)
            if "fill_color" in props:
                surface.fill_color = QColor(props["fill_color"])
        
        # 恢复渐变颜色
        if "surface_gradient_start" in data:
            surface.surface_gradient_start = QColor(data["surface_gradient_start"])
        if "surface_gradient_end" in data:
            surface.surface_gradient_end = QColor(data["surface_gradient_end"])
        
        surface._generate_surface()
        return surface


class TriangularBezierSurface(Shape):
    """
    三边Bézier曲面类（基于重心坐标和De Casteljau算法）
    使用10个控制点（三次曲面）
    """
    
    def __init__(self, control_points=None):
        super().__init__()
        self.shape_type = 'triangular_bezier_surface'
        
        # 控制点（金字塔形数据结构）
        # [[P300], [P210, P201], [P120, P111, P102], [P030, P021, P012, P003]]
        if control_points is None:
            self.control_points = self._create_default_points()
        else:
            self.control_points = control_points
        
        # 渲染参数
        self.display_mode = "wireframe"  # "wireframe" 或 "filled"
        self.sample_rate = 20
        self.show_control_points = False  # 默认不显示，选中后才显示
        self.dragging_point_index = (-1, -1)
        
        # 3D变换
        self.rotation_x = 0
        self.rotation_y = 0
        self.rotation_z = 0
        self.projection_type = "orthographic"
        self.scale = 1.0
        
        # 坐标轴显示
        self.show_axes = False  # 是否显示XYZ坐标轴
        self.axes_length = 100  # 坐标轴长度
        
        # Z-Buffer
        self.zbuffer = None
        
        # 曲面填充渐变颜色
        self.surface_gradient_start = QColor(0, 0, 255)  # 蓝色
        self.surface_gradient_end = QColor(255, 0, 0)    # 红色
        
        # 渲染缓存（避免每帧重新光栅化）
        self._cached_fill_image = None
        self._cache_valid = False
        
        # 缓存的曲面点
        self.surface_points = []
        self._generate_surface()
    
    def _create_default_points(self):
        """创建默认的10个控制点"""
        # 三角形的三个顶点
        size = 150
        p0 = Point3D(0, -size * 0.866, 0)
        p1 = Point3D(-size, size * 0.866, 0)
        p2 = Point3D(size, size * 0.866, 0)
        
        # 按金字塔形排列10个控制点
        points = [
            [p0],  # 层0: 1个点
            [
                Point3D((2*p0.x + p1.x)/3, (2*p0.y + p1.y)/3, 20),
                Point3D((2*p0.x + p2.x)/3, (2*p0.y + p2.y)/3, 20)
            ],  # 层1: 2个点
            [
                Point3D((p0.x + 2*p1.x)/3, (p0.y + 2*p1.y)/3, 30),
                Point3D((p0.x + p1.x + p2.x)/3, (p0.y + p1.y + p2.y)/3, 40),
                Point3D((p0.x + 2*p2.x)/3, (p0.y + 2*p2.y)/3, 30)
            ],  # 层2: 3个点
            [p1, Point3D((2*p1.x + p2.x)/3, (2*p1.y + p2.y)/3, 10),
             Point3D((p1.x + 2*p2.x)/3, (p1.y + 2*p2.y)/3, 10), p2]  # 层3: 4个点
        ]
        
        return points
    
    def _generate_surface(self):
        """生成曲面上的采样点"""
        self.surface_points = []
        self._cache_valid = False  # 使渲染缓存失效
        
        # 在三角形参数域内采样
        for i in range(self.sample_rate + 1):
            row = []
            u = i / self.sample_rate
            for j in range(self.sample_rate + 1 - i):
                v = j / self.sample_rate
                if u + v <= 1.0 + 1e-6:  # 确保在三角形内
                    # 使用De Casteljau算法计算曲面点
                    point = triangular_bezier_point_decasteljau(self.control_points, u, v)
                    
                    # 应用旋转
                    if self.rotation_x != 0 or self.rotation_y != 0 or self.rotation_z != 0:
                        center = self._get_surface_center()
                        point = rotate_3d_point(point, self.rotation_x, self.rotation_y,
                                              self.rotation_z, center)
                    
                    row.append(point)
            if row:
                self.surface_points.append(row)
    
    def _get_surface_center(self):
        """获取曲面中心点"""
        x_sum = y_sum = z_sum = 0
        count = 0
        for layer in self.control_points:
            for point in layer:
                x_sum += point.x
                y_sum += point.y
                z_sum += point.z
                count += 1
        return Point3D(x_sum / count, y_sum / count, z_sum / count)
    
    def apply_transform(self, painter):
        """重写：3D曲面不使用Shape的2D变换"""
        return False
    
    def draw(self, painter):
        """绘制三边Bézier曲面"""
        if not self.surface_points:
            return
        
        # 绘制坐标轴（在曲面之前绘制，作为背景参考）
        if self.show_axes:
            self._draw_axes(painter)
        
        if self.display_mode == "wireframe":
            self._draw_wireframe(painter)
        elif self.display_mode == "filled":
            self._draw_filled_surface(painter)
        
        # 绘制控制点（仅在选中时显示）
        if self.selected:
            self._draw_control_points(painter)
        
        if self.selected:
            self.draw_selection_handles(painter)
    
    def _draw_axes(self, painter):
        """绘制3D坐标轴（带立体感和箭头）"""
        center_3d = self._get_surface_center()
        center_2d = self._get_2d_center()
        
        # 轴线长度随缩放变化
        axis_length = self.axes_length * self.scale
        
        # X轴（红色）- 向右
        x_end = Point3D(center_3d.x + axis_length, center_3d.y, center_3d.z)
        # Y轴（绿色）- 向下
        y_end = Point3D(center_3d.x, center_3d.y + axis_length, center_3d.z)
        # Z轴（蓝色）- 向外（屏幕外）
        z_end = Point3D(center_3d.x, center_3d.y, center_3d.z + axis_length)
        
        # 负方向端点（用于绘制完整坐标轴）
        x_neg = Point3D(center_3d.x - axis_length * 0.3, center_3d.y, center_3d.z)
        y_neg = Point3D(center_3d.x, center_3d.y - axis_length * 0.3, center_3d.z)
        z_neg = Point3D(center_3d.x, center_3d.y, center_3d.z - axis_length * 0.3)
        
        # 应用旋转变换
        if self.rotation_x != 0 or self.rotation_y != 0 or self.rotation_z != 0:
            x_end = rotate_3d_point(x_end, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
            y_end = rotate_3d_point(y_end, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
            z_end = rotate_3d_point(z_end, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
            x_neg = rotate_3d_point(x_neg, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
            y_neg = rotate_3d_point(y_neg, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
            z_neg = rotate_3d_point(z_neg, self.rotation_x, self.rotation_y, self.rotation_z, center_3d)
        
        # 投影到2D
        origin_2d = project_3d_to_2d(center_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
        x_2d = project_3d_to_2d(x_end, self.projection_type, scale=self.scale, center_2d=center_2d)
        y_2d = project_3d_to_2d(y_end, self.projection_type, scale=self.scale, center_2d=center_2d)
        z_2d = project_3d_to_2d(z_end, self.projection_type, scale=self.scale, center_2d=center_2d)
        x_neg_2d = project_3d_to_2d(x_neg, self.projection_type, scale=self.scale, center_2d=center_2d)
        y_neg_2d = project_3d_to_2d(y_neg, self.projection_type, scale=self.scale, center_2d=center_2d)
        z_neg_2d = project_3d_to_2d(z_neg, self.projection_type, scale=self.scale, center_2d=center_2d)
        
        ox, oy = origin_2d[0], origin_2d[1]
        
        # 辅助函数：绘制带箭头的轴线
        def draw_axis_with_arrow(start, end, color, label, is_neg_start=None):
            dx = end[0] - ox
            dy = end[1] - oy
            length = (dx*dx + dy*dy) ** 0.5
            if length < 1:
                return
            
            ux, uy = dx / length, dy / length
            
            # 绘制阴影
            shadow_pen = QPen(QColor(50, 50, 50, 80))
            shadow_pen.setWidth(4)
            painter.setPen(shadow_pen)
            painter.drawLine(QPointF(ox + 2, oy + 2), QPointF(end[0] + 2, end[1] + 2))
            
            # 绘制负方向
            if is_neg_start:
                neg_pen = QPen(color)
                neg_pen.setWidth(2)
                neg_pen.setStyle(Qt.PenStyle.DashLine)
                painter.setPen(neg_pen)
                painter.drawLine(QPointF(is_neg_start[0], is_neg_start[1]), QPointF(ox, oy))
            
            # 绘制主轴线
            pen = QPen(color)
            pen.setWidth(3)
            painter.setPen(pen)
            painter.drawLine(QPointF(ox, oy), QPointF(end[0], end[1]))
            
            # 绘制箭头
            arrow_size = min(15, length * 0.15)
            angle1 = math.atan2(uy, ux) + math.radians(150)
            angle2 = math.atan2(uy, ux) - math.radians(150)
            
            arrow1_x = end[0] + arrow_size * math.cos(angle1)
            arrow1_y = end[1] + arrow_size * math.sin(angle1)
            arrow2_x = end[0] + arrow_size * math.cos(angle2)
            arrow2_y = end[1] + arrow_size * math.sin(angle2)
            
            arrow_path = QPainterPath()
            arrow_path.moveTo(end[0], end[1])
            arrow_path.lineTo(arrow1_x, arrow1_y)
            arrow_path.lineTo(arrow2_x, arrow2_y)
            arrow_path.closeSubpath()
            
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawPath(arrow_path)
            
            # 绘制标签
            font = painter.font()
            font.setBold(True)
            font.setPointSize(10)
            painter.setFont(font)
            
            label_x = end[0] + ux * 12
            label_y = end[1] + uy * 12
            
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor(255, 255, 255, 200)))
            painter.drawEllipse(QPointF(label_x, label_y), 10, 10)
            
            painter.setPen(QPen(color))
            painter.drawText(QPointF(label_x - 4, label_y + 4), label)
        
        # 按深度排序绘制
        axes = [
            (z_2d, QColor(0, 100, 255), "Z", z_neg_2d, z_end.z),
            (y_2d, QColor(0, 200, 0), "Y", y_neg_2d, y_end.z),
            (x_2d, QColor(255, 50, 50), "X", x_neg_2d, x_end.z),
        ]
        axes.sort(key=lambda a: a[4])
        
        for end_2d, color, label, neg_2d, _ in axes:
            draw_axis_with_arrow((ox, oy), (end_2d[0], end_2d[1]), color, label, (neg_2d[0], neg_2d[1]))
    
    def _get_2d_center(self):
        """获取曲面在2D屏幕上的中心位置（不带缩放）"""
        center_3d = self._get_surface_center()
        # 应用旋转
        if self.rotation_x != 0 or self.rotation_y != 0 or self.rotation_z != 0:
            center_3d = rotate_3d_point(center_3d, self.rotation_x, self.rotation_y,
                                        self.rotation_z, center_3d)
        # 投影到2D（不带缩放）
        center_2d = project_3d_to_2d(center_3d, self.projection_type, scale=1.0)
        return (center_2d[0], center_2d[1])
    
    def _draw_wireframe(self, painter):
        """绘制网格线"""
        pen = QPen(self.line_color)
        pen.setWidth(self.line_width)
        painter.setPen(pen)
        
        # 获取曲面中心用于有效性检查和缩放
        center = self._get_surface_center()
        center_2d = self._get_2d_center()  # 获取2D中心用于缩放
        max_dist = 500  # 允许的最大距离
        
        def is_valid_point(p3d):
            """检查点是否有效（不太远离曲面中心）"""
            if p3d is None:
                return False
            # 检查点是否太远离曲面中心（可能是无效的(0,0,0)点）
            dist = ((p3d.x - center.x)**2 + (p3d.y - center.y)**2 + (p3d.z - center.z)**2)**0.5
            return dist < max_dist
        
        # 绘制平行于三角形三边的线
        # 这里简化为绘制采样网格
        for i in range(len(self.surface_points) - 1):
            for j in range(len(self.surface_points[i])):
                if j < len(self.surface_points[i + 1]):
                    p1_3d = self.surface_points[i][j]
                    p2_3d = self.surface_points[i + 1][j]
                    
                    # 跳过无效点
                    if not is_valid_point(p1_3d) or not is_valid_point(p2_3d):
                        continue
                    
                    p1_2d = project_3d_to_2d(p1_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                    p2_2d = project_3d_to_2d(p2_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                    
                    painter.drawLine(QPointF(p1_2d[0], p1_2d[1]),
                                   QPointF(p2_2d[0], p2_2d[1]))
        
        for i in range(len(self.surface_points)):
            for j in range(len(self.surface_points[i]) - 1):
                p1_3d = self.surface_points[i][j]
                p2_3d = self.surface_points[i][j + 1]
                
                # 跳过无效点
                if not is_valid_point(p1_3d) or not is_valid_point(p2_3d):
                    continue
                
                p1_2d = project_3d_to_2d(p1_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                p2_2d = project_3d_to_2d(p2_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                
                painter.drawLine(QPointF(p1_2d[0], p1_2d[1]),
                               QPointF(p2_2d[0], p2_2d[1]))
        
        # 绘制第三个方向的斜线（闭合三角形网格）
        for i in range(len(self.surface_points) - 1):
            for j in range(len(self.surface_points[i]) - 1):
                if j < len(self.surface_points[i + 1]):
                    p1_3d = self.surface_points[i][j + 1]
                    p2_3d = self.surface_points[i + 1][j]
                    
                    # 跳过无效点
                    if not is_valid_point(p1_3d) or not is_valid_point(p2_3d):
                        continue
                    
                    p1_2d = project_3d_to_2d(p1_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                    p2_2d = project_3d_to_2d(p2_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                    
                    painter.drawLine(QPointF(p1_2d[0], p1_2d[1]),
                                   QPointF(p2_2d[0], p2_2d[1]))
    
    def _draw_filled_surface(self, painter):
        """绘制填充曲面（使用Z-Buffer，带缓存优化）"""
        # 获取2D中心用于缩放
        center_2d = self._get_2d_center()
        
        # 计算曲面在2D空间的边界
        all_points_2d = []
        for row in self.surface_points:
            for point in row:
                p_2d = project_3d_to_2d(point, self.projection_type, scale=self.scale, center_2d=center_2d)
                all_points_2d.append(p_2d)
        
        if not all_points_2d:
            return
        
        # 计算边界框（带margin）
        xs = [p[0] for p in all_points_2d]
        ys = [p[1] for p in all_points_2d]
        min_x = int(min(xs)) - 5
        max_x = int(max(xs)) + 5
        min_y = int(min(ys)) - 5
        max_y = int(max(ys)) + 5
        
        # 计算局部缓冲区大小
        buf_width = max_x - min_x + 1
        buf_height = max_y - min_y + 1
        
        if buf_width <= 0 or buf_height <= 0:
            return
        
        # 检查缓存是否有效
        if self._cache_valid and self._cached_fill_image is not None:
            # 绘制缓存图像到正确位置
            if hasattr(self, '_cache_offset'):
                painter.drawImage(int(self._cache_offset[0]), int(self._cache_offset[1]), self._cached_fill_image)
            return
        
        # 初始化局部Z-Buffer（只覆盖曲面区域）
        self.zbuffer = ZBuffer(buf_width, buf_height)
        self.zbuffer.reset()
        
        # 将三角形参数域离散化为小三角形
        # 三边曲面的surface_points结构：[[p0], [p1, p2], [p3, p4, p5], ...]
        # 层i有i+1个点
        for i in range(len(self.surface_points) - 1):
            curr_layer = self.surface_points[i]
            next_layer = self.surface_points[i + 1]
            
            for j in range(len(curr_layer)):
                # 第一种三角形：curr[j] -> curr[j+1] -> next[j] (如果存在)
                if j + 1 < len(curr_layer) and j < len(next_layer):
                    p1_3d = curr_layer[j]
                    p2_3d = curr_layer[j + 1]
                    p3_3d = next_layer[j]
                    
                    p1 = project_3d_to_2d(p1_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                    p2 = project_3d_to_2d(p2_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                    p3 = project_3d_to_2d(p3_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                    
                    # 转换到局部坐标
                    p1_local = (p1[0] - min_x, p1[1] - min_y)
                    p2_local = (p2[0] - min_x, p2[1] - min_y)
                    p3_local = (p3[0] - min_x, p3[1] - min_y)
                    
                    t = i / max(1, len(self.surface_points) - 1)
                    c = self._get_color_by_parameter(t)
                    
                    rasterize_triangle(
                        self.zbuffer,
                        p1_local,
                        p2_local,
                        p3_local,
                        c, c, c,
                        p1[2], p2[2], p3[2]
                    )
                
                # 第二种三角形：curr[j+1] -> next[j] -> next[j+1] (如果存在)
                if j + 1 < len(curr_layer) and j + 1 < len(next_layer):
                    p1_3d = curr_layer[j + 1]
                    p2_3d = next_layer[j]
                    p3_3d = next_layer[j + 1]
                    
                    p1 = project_3d_to_2d(p1_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                    p2 = project_3d_to_2d(p2_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                    p3 = project_3d_to_2d(p3_3d, self.projection_type, scale=self.scale, center_2d=center_2d)
                    
                    # 转换到局部坐标
                    p1_local = (p1[0] - min_x, p1[1] - min_y)
                    p2_local = (p2[0] - min_x, p2[1] - min_y)
                    p3_local = (p3[0] - min_x, p3[1] - min_y)
                    
                    t = (i + 0.5) / max(1, len(self.surface_points) - 1)
                    c = self._get_color_by_parameter(t)
                    
                    rasterize_triangle(
                        self.zbuffer,
                        p1_local,
                        p2_local,
                        p3_local,
                        c, c, c,
                        p1[2], p2[2], p3[2]
                    )
        
        # 将Z-Buffer的结果绘制到画布并缓存
        self._cached_fill_image = self.zbuffer.get_image()
        self._cache_offset = (min_x, min_y)  # 记录绘制偏移
        self._cache_valid = True
        painter.drawImage(min_x, min_y, self._cached_fill_image)
    
    def _get_color_by_parameter(self, t):
        """根据参数t生成渐变颜色"""
        # 使用用户指定的起始和结束颜色进行插值
        t = max(0.0, min(1.0, t))
        r = int(self.surface_gradient_start.red() * (1 - t) + self.surface_gradient_end.red() * t)
        g = int(self.surface_gradient_start.green() * (1 - t) + self.surface_gradient_end.green() * t)
        b = int(self.surface_gradient_start.blue() * (1 - t) + self.surface_gradient_end.blue() * t)
        return QColor(r, g, b)
    
    def _draw_control_points(self, painter):
        """绘制控制点"""
        pen = QPen(QColor("#00ff00"))
        pen.setWidth(1)
        pen.setDashPattern([3, 3])
        painter.setPen(pen)
        
        center = self._get_surface_center()
        center_2d = self._get_2d_center()  # 获取2D中心用于缩放
        
        # 绘制控制点连线
        for layer_idx in range(len(self.control_points) - 1):
            for point_idx in range(len(self.control_points[layer_idx])):
                p1 = self.control_points[layer_idx][point_idx]
                if point_idx < len(self.control_points[layer_idx + 1]):
                    p2 = self.control_points[layer_idx + 1][point_idx]
                    
                    p1_rot = rotate_3d_point(p1, self.rotation_x, self.rotation_y,
                                            self.rotation_z, center)
                    p2_rot = rotate_3d_point(p2, self.rotation_x, self.rotation_y,
                                            self.rotation_z, center)
                    
                    p1_2d = project_3d_to_2d(p1_rot, self.projection_type, scale=self.scale, center_2d=center_2d)
                    p2_2d = project_3d_to_2d(p2_rot, self.projection_type, scale=self.scale, center_2d=center_2d)
                    
                    painter.drawLine(QPointF(p1_2d[0], p1_2d[1]),
                                   QPointF(p2_2d[0], p2_2d[1]))
        
        # 绘制控制点
        layer_idx = 0
        for layer in self.control_points:
            point_idx = 0
            for p in layer:
                p_rot = rotate_3d_point(p, self.rotation_x, self.rotation_y,
                                       self.rotation_z, center)
                p_2d = project_3d_to_2d(p_rot, self.projection_type, scale=self.scale, center_2d=center_2d)
                
                if (layer_idx, point_idx) == self.dragging_point_index:
                    painter.setBrush(QBrush(QColor("#ffff00")))
                else:
                    painter.setBrush(QBrush(QColor("#00ff00")))
                
                painter.setPen(QPen(QColor("#ffffff"), 2))
                painter.drawEllipse(QPointF(p_2d[0], p_2d[1]), 5, 5)
                point_idx += 1
            layer_idx += 1
    
    def hit_control_point(self, pos, threshold=10):
        """检测鼠标是否点击了控制点，返回(layer_idx, point_idx)或(-1, -1)"""
        center = self._get_surface_center()
        center_2d = self._get_2d_center()  # 获取2D中心用于缩放
        
        layer_idx = 0
        for layer in self.control_points:
            point_idx = 0
            for p in layer:
                p_rot = rotate_3d_point(p, self.rotation_x, self.rotation_y,
                                       self.rotation_z, center)
                p_2d = project_3d_to_2d(p_rot, self.projection_type, scale=self.scale, center_2d=center_2d)
                
                dx = pos.x() - p_2d[0]
                dy = pos.y() - p_2d[1]
                distance = (dx*dx + dy*dy) ** 0.5
                
                if distance <= threshold:
                    return (layer_idx, point_idx)
                
                point_idx += 1
            layer_idx += 1
        
        return (-1, -1)
    
    def update_control_point(self, layer_idx, point_idx, new_point):
        """更新控制点位置"""
        if 0 <= layer_idx < len(self.control_points):
            if 0 <= point_idx < len(self.control_points[layer_idx]):
                self.control_points[layer_idx][point_idx] = new_point
                self._generate_surface()
    
    def rotate(self, angle_x=0, angle_y=0, angle_z=0):
        """旋转曲面"""
        self.rotation_x += angle_x
        self.rotation_y += angle_y
        self.rotation_z += angle_z
        self._generate_surface()
    
    def draw_selection_handles(self, painter):
        """绘制选择标记"""
        pen = QPen(QColor("#00ff00"))
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(QBrush())
        bounds = self.get_bounds()
        painter.drawRect(bounds)
    
    def get_bounds(self):
        """获取边界矩形"""
        if not self.surface_points:
            return QRectF(0, 0, 0, 0)
        
        center_2d = self._get_2d_center()  # 获取2D中心用于缩放
        xs = []
        ys = []
        
        for row in self.surface_points:
            for point in row:
                p_2d = project_3d_to_2d(point, self.projection_type, scale=self.scale, center_2d=center_2d)
                xs.append(p_2d[0])
                ys.append(p_2d[1])
        
        min_x = min(xs)
        max_x = max(xs)
        min_y = min(ys)
        max_y = max(ys)
        
        margin = 10
        return QRectF(min_x - margin, min_y - margin,
                     max_x - min_x + 2 * margin, max_y - min_y + 2 * margin)
    
    def is_hit(self, point):
        """检查点是否在曲面上"""
        # 使用扩大的边界来提高选中容易度
        bounds = self.get_bounds()
        # 额外扩大边界，使缩放后的曲面更容易选中
        expanded_margin = max(20, 10 * self.scale)
        expanded_bounds = bounds.adjusted(-expanded_margin, -expanded_margin, 
                                          expanded_margin, expanded_margin)
        return expanded_bounds.contains(point)
    
    def move(self, dx, dy):
        """移动曲面"""
        for layer in self.control_points:
            for p in layer:
                p.x += dx
                p.y += dy
        self._generate_surface()
    
    def update_points(self, new_point):
        """更新点（在绘制过程中）"""
        pass
    
    def scale_shape(self, scale_factor):
        """缩放曲面"""
        center = self._get_surface_center()
        for layer in self.control_points:
            for p in layer:
                p.x = center.x + (p.x - center.x) * scale_factor
                p.y = center.y + (p.y - center.y) * scale_factor
                p.z = center.z + (p.z - center.z) * scale_factor
        self._generate_surface()
    
    def to_dict(self):
        """转换为字典（用于序列化）"""
        points_data = []
        for layer in self.control_points:
            layer_data = [p.to_tuple() for p in layer]
            points_data.append(layer_data)
        
        return {
            "type": "triangular_bezier_surface",
            "control_points": points_data,
            "display_mode": self.display_mode,
            "rotation_x": self.rotation_x,
            "rotation_y": self.rotation_y,
            "rotation_z": self.rotation_z,
            "projection_type": self.projection_type,
            "scale": self.scale,
            "sample_rate": self.sample_rate,
            "surface_gradient_start": self.surface_gradient_start.name(),
            "surface_gradient_end": self.surface_gradient_end.name(),
            "properties": {
                "line_color": self.line_color.name(),
                "line_width": self.line_width,
                "fill_color": self.fill_color.name() if hasattr(self, 'fill_color') else "#ffffff"
            }
        }
    
    @classmethod
    def from_dict(cls, data):
        """从字典创建曲面（用于反序列化）"""
        points_data = data["control_points"]
        control_points = []
        for layer_data in points_data:
            layer = [Point3D.from_tuple(p) for p in layer_data]
            control_points.append(layer)
        
        surface = cls(control_points)
        surface.display_mode = data.get("display_mode", "wireframe")
        surface.rotation_x = data.get("rotation_x", 0)
        surface.rotation_y = data.get("rotation_y", 0)
        surface.rotation_z = data.get("rotation_z", 0)
        surface.projection_type = data.get("projection_type", "orthographic")
        surface.scale = data.get("scale", 1.0)
        surface.sample_rate = data.get("sample_rate", 20)
        
        # 恢复属性
        if "properties" in data:
            props = data["properties"]
            surface.line_color = QColor(props.get("line_color", "#000000"))
            surface.line_width = props.get("line_width", 2)
            if "fill_color" in props:
                surface.fill_color = QColor(props["fill_color"])
        
        # 恢复渐变颜色
        if "surface_gradient_start" in data:
            surface.surface_gradient_start = QColor(data["surface_gradient_start"])
        if "surface_gradient_end" in data:
            surface.surface_gradient_end = QColor(data["surface_gradient_end"])
        
        surface._generate_surface()
        return surface
