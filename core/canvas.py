"""
画布类实现
负责图形的绘制、交互和管理
"""

from PyQt6.QtWidgets import QWidget, QMenu, QColorDialog, QInputDialog, QFontDialog, QTextEdit
from PyQt6.QtCore import Qt, QPointF, pyqtSignal, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QTextCursor
from core.shapes import (Line, Rectangle, Circle, Ellipse, Curve, Polygon, Text, BezierCurve, 
                         Triangle, Pentagon, Hexagon, Star, RoundedRectangle, create_shape_from_dict)
# 新增：参数曲线和曲面
from core.parametric_curves import ParametricBezierCurve, BSplineCurve
try:
    from core.parametric_surfaces_new import BicubicBezierSurface, TriangularBezierSurface, Point3D
    from core.parametric_surfaces import BezierSurface  # 保持兼容性
    USE_NEW_SURFACES = True
except ImportError:
    from core.parametric_surfaces import BezierSurface, Point3D
    USE_NEW_SURFACES = False
    BicubicBezierSurface = None  # 设置为None以避免未定义错误
    TriangularBezierSurface = None
from core.raster import Framebuffer, LineRenderer, LineAlgorithm, LineStyle, SSAAFramebuffer, create_framebuffer
from core.raster.circle_renderer import draw_circle_midpoint, draw_ellipse_midpoint
from core.raster.scanline import fill_polygon_scanline
from core.raster.curve_sampling import sample_polyline, sample_bezier4
from core.raster.transform import transform_points, get_center_from_bounds
from core.raster.gradient import GradientFiller, fill_with_gradient


class Canvas(QWidget):
    """画布类"""
    
    # 信号定义
    shape_selected = pyqtSignal(object)  # 图形被选中
    shape_deselected = pyqtSignal()      # 取消选择
    canvas_clicked = pyqtSignal(QPointF) # 画布被点击
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # 画布属性
        self.setMinimumSize(800, 600)
        self.setStyleSheet("background-color: white;")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        
        # 图形管理
        self.shapes_list = []           # 所有图形的列表
        self.current_shape = None       # 当前正在绘制的图形
        self.selected_shape = None      # 当前选中的图形
        
        # 绘制状态
        self.current_mode = "select"    # 当前模式：select, draw_line, draw_rectangle, draw_circle, draw_polygon
        self.drawing = False            # 是否正在绘制
        self.dragging = False           # 是否正在拖动
        self.resizing = False           # 是否正在缩放
        self.resize_handle = None       # 记录正在拖动的缩放控制点
        
        # 多边形绘制状态
        self.polygon_points = []        # 多边形的点列表
        self.drawing_polygon = False    # 是否正在绘制多边形
        
        # 拖动相关
        self.last_mouse_pos = QPointF() # 上次鼠标位置
        self.drag_start_pos = QPointF() # 拖动开始位置（画布坐标）
        self.drag_start_screen_pos = QPointF() # 拖动开始位置（屏幕坐标）
        self.last_drag_screen_pos = QPointF() # 上次拖动位置（屏幕坐标，用于非Curve图形）
        self.drag_start_shape_raw_points = []  # Curve拖动开始时的raw_points副本
        self.drag_start_shape_points = []      # Curve拖动开始时的points副本
        self.panning = False  # 是否正在拖动画布
        self.pan_start_pos = QPointF()  # 画布拖动开始位置（屏幕坐标）
        
        # 当前绘制属性
        self.current_line_color = QColor("#000000")
        self.current_fill_color = QColor("#ffffff")
        self.current_line_width = 2
        self.current_line_style = "solid"
        self.current_fill_enabled = False
        self.current_smoothness = 0.5  # 曲线平滑度
        
        # 文本属性
        self.current_font_family = "Microsoft YaHei"
        self.current_font_size = 16
        self.current_text_color = QColor("#000000")
        
        # 文本编辑器
        self.text_editor = None  # 当前的文本编辑器
        self.text_edit_position = None  # 文本编辑位置
        
        # 画笔类型
        self.current_brush_type = "pencil"  # pencil, pen, brush
        
        # 图层管理
        self.layer_manager = None
        
        # 主窗口引用（用于撤销功能）
        self.main_window = None
        
        # 网格设置
        self.grid_enabled = False       # 是否显示网格
        self.grid_size = 20             # 网格大小（像素）
        self.grid_color = QColor("#e0e0e0")  # 网格颜色
        
        # 视觉变换设置
        self.zoom_factor = 1.0          # 缩放因子
        self.min_zoom = 0.1             # 最小缩放
        self.max_zoom = 5.0             # 最大缩放
        self.zoom_step = 0.1            # 缩放步长
        self.pan_offset = QPointF(0, 0) # 平移偏移量
        
        # 启用鼠标跟踪
        self.setMouseTracking(True)
        
        # ==================== 光栅化相关 ====================
        # SSAA 反走样设置
        self.enable_ssaa = False  # 是否启用超采样反走样
        self.ssaa_scale = 2  # SSAA 倍数（2x 或 4x）
        
        # 使用QImage作为帧缓冲，维护两个framebuffer以支持混合渲染
        # 普通framebuffer（用于非SSAA图形）
        self.framebuffer_normal = Framebuffer(self.width(), self.height(), QColor(255, 255, 255, 0))
        # SSAA framebuffer（用于SSAA图形）
        self.framebuffer_ssaa = SSAAFramebuffer(self.width(), self.height(), QColor(255, 255, 255, 0), scale=self.ssaa_scale)
        # 默认使用普通framebuffer（为了兼容性）
        self.framebuffer = self.framebuffer_normal
        
        # 线段渲染器（为每个framebuffer创建）
        self.line_renderer_normal = LineRenderer(self.framebuffer_normal)
        self.line_renderer_ssaa = LineRenderer(self.framebuffer_ssaa)
        # 默认使用普通渲染器
        self.line_renderer = self.line_renderer_normal
        # 当前线段算法与线型（可由UI切换）
        self.line_algorithm = LineAlgorithm.BRESENHAM
        self.line_style_enum = LineStyle.SOLID
        # 是否启用光栅化（可在UI切换）；关闭时使用原QPainter路径绘制
        self.use_rasterization = True
        
        # 双重缓冲优化（减少闪烁）
        self.background_cache = None  # 背景图形缓存
        self.cache_valid = False  # 缓存是否有效
        
        # 参数曲线设置
        self.bezier_target_points = 4  # Bézier曲线目标控制点数量（默认4个点=3次曲线）
        self.bspline_degree = 3  # B样条曲线次数（默认3次）
    
    def set_layer_manager(self, layer_manager):
        """设置图层管理器"""
        self.layer_manager = layer_manager
    
    def set_main_window(self, main_window):
        """设置主窗口引用（用于撤销功能）"""
        self.main_window = main_window
    
    def set_drawing_mode(self, mode):
        """设置绘制模式"""
        self.current_mode = mode
        self.finish_current_drawing()
    
    def set_bezier_points(self, num_points):
        """设置Bézier曲线目标控制点数量"""
        self.bezier_target_points = num_points
    
    def set_bspline_degree(self, degree):
        """设置B样条曲线次数"""
        self.bspline_degree = degree
        
    def set_drawing_properties(self, line_color=None, fill_color=None, 
                             line_width=None, line_style=None, fill_enabled=None):
        """设置绘制属性"""
        if line_color is not None:
            self.current_line_color = QColor(line_color)
        if fill_color is not None:
            self.current_fill_color = QColor(fill_color)
        if line_width is not None:
            self.current_line_width = line_width
        if line_style is not None:
            self.current_line_style = line_style
        if fill_enabled is not None:
            self.current_fill_enabled = fill_enabled
            
    def set_smoothness(self, smoothness):
        """设置曲线平滑度"""
        self.current_smoothness = smoothness
        # 如果当前正在绘制曲线，更新其平滑度
        if (self.current_shape and hasattr(self.current_shape, 'smoothness') and 
            self.current_mode == "draw_curve"):
            self.current_shape.smoothness = smoothness
            self.update()
            
    def get_current_properties(self):
        """获取当前绘制属性"""
        return {
            "line_color": self.current_line_color.name(),
            "fill_color": self.current_fill_color.name(),
            "line_width": self.current_line_width,
            "line_style": self.current_line_style,
            "fill_enabled": self.current_fill_enabled,
            # 高级属性默认值
            "shadow_enabled": False,
            "shadow_color": "#808080",
            "shadow_offset_x": 3,
            "shadow_offset_y": 3,
            "shadow_blur": 5,
            "gradient_enabled": False,
            "gradient_type": "线性渐变",
            "gradient_start_color": "#ffffff",
            "gradient_end_color": "#000000"
        }
        
    def apply_properties_to_shape(self, shape):
        """将当前属性应用到图形"""
        shape.set_properties(self.get_current_properties())
        # 设置图形的图层ID为当前活动图层
        if self.layer_manager:
            shape.layer_id = self.layer_manager.get_active_layer_id()
        # 记录创建时的光栅化状态（支持混合渲染）
        shape.use_rasterization = getattr(self, 'use_rasterization', True)
        # 记录创建时的SSAA状态（每个图形记住创建时的反走样设置）
        shape.use_ssaa = getattr(self, 'enable_ssaa', False)
        
    def paintEvent(self, event):
        """绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 应用视觉变换
        painter.save()
        painter.translate(self.pan_offset)
        painter.scale(self.zoom_factor, self.zoom_factor)
        
        # 混合渲染模式：支持光栅化和非光栅化图形共存
        # 1. 首先渲染所有需要光栅化的图形（按SSAA状态分组）
        rasterized_shapes = [s for s in self.shapes_list if getattr(s, 'use_rasterization', False)]
        if rasterized_shapes:
            # 分离SSAA和非SSAA图形
            normal_shapes = [s for s in rasterized_shapes if not getattr(s, 'use_ssaa', False)]
            ssaa_shapes = [s for s in rasterized_shapes if getattr(s, 'use_ssaa', False)]
            
            # 渲染非SSAA图形
            if normal_shapes:
                self._rasterize_shapes_to_framebuffer(normal_shapes, use_ssaa=False)
                self.framebuffer_normal.draw_image(painter)
            
            # 渲染SSAA图形
            if ssaa_shapes:
                self._rasterize_shapes_to_framebuffer(ssaa_shapes, use_ssaa=True)
                self.framebuffer_ssaa.draw_image_downsampled(painter)
        
        # 2. 然后渲染所有非光栅化的图形（使用传统QPainter）
        # 绘制网格（如果启用）
        if self.grid_enabled:
            self.draw_grid(painter)
        
        for shape in self.shapes_list:
            # 跳过光栅化图形（已经渲染过了）
            if getattr(shape, 'use_rasterization', False):
                continue
            
            shape_visible = getattr(shape, 'visible', True)
            layer_visible = True
            if self.layer_manager and hasattr(shape, 'layer_id'):
                layer_visible = self.layer_manager.get_layer_visibility(shape.layer_id)
            if shape_visible and layer_visible:
                shape.draw(painter)
        
        # 3. 绘制正在绘制的图形（使用当前光栅化和SSAA状态）
        if self.current_shape:
            if getattr(self, 'use_rasterization', True):
                # 正在绘制的图形如果需要光栅化，使用当前SSAA设置
                use_ssaa = getattr(self, 'enable_ssaa', False)
                self._rasterize_shapes_to_framebuffer([self.current_shape], use_ssaa=use_ssaa)
                if use_ssaa:
                    self.framebuffer_ssaa.draw_image_downsampled(painter)
                else:
                    self.framebuffer_normal.draw_image(painter)
            else:
                self.current_shape.draw(painter)
            
        # 绘制多边形的临时线条
        if self.drawing_polygon and len(self.polygon_points) > 0:
            pen = QPen(self.current_line_color)
            pen.setWidth(self.current_line_width)
            painter.setPen(pen)
            
            # 绘制已有的线段
            for i in range(len(self.polygon_points) - 1):
                painter.drawLine(self.polygon_points[i], self.polygon_points[i + 1])
                
            # 绘制到鼠标位置的临时线条
            if len(self.polygon_points) > 0:
                painter.drawLine(self.polygon_points[-1], self.last_mouse_pos)
        
        # 恢复painter状态
        painter.restore()
        
        # 显示画布尺寸和缩放信息（在屏幕坐标系中绘制，不受变换影响）
        canvas_size = self.size()
        size_text = f"{canvas_size.width()} x {canvas_size.height()}"
        zoom_text = f"缩放: {self.zoom_factor:.1f}x"
        
        # 设置字体和颜色
        font = QFont("Arial", 10)
        painter.setFont(font)
        painter.setPen(QPen(QColor(100, 100, 100)))
        
        # 计算文本尺寸
        metrics = painter.fontMetrics()
        size_rect = metrics.boundingRect(size_text)
        zoom_rect = metrics.boundingRect(zoom_text)
        
        # 在右下角显示画布尺寸
        margin = 10
        size_pos = QPointF(canvas_size.width() - size_rect.width() - margin,
                          canvas_size.height() - margin)
        painter.drawText(size_pos, size_text)
        
        # 在画布尺寸上方显示缩放倍数
        zoom_pos = QPointF(canvas_size.width() - zoom_rect.width() - margin,
                          canvas_size.height() - margin - size_rect.height() - 5)
        painter.drawText(zoom_pos, zoom_text)
                
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        screen_pos = QPointF(event.position())
        canvas_pos = self.screen_to_canvas(screen_pos)
        
        # 如果正在编辑文本，点击编辑器外部时完成编辑
        if self.text_editor and not self.text_editor.geometry().contains(event.pos()):
            self.finish_text_editing()
            return
        
        self.last_mouse_pos = canvas_pos
        self.drag_start_pos = canvas_pos
        self.drag_start_screen_pos = screen_pos  # 保存屏幕坐标
        
        # 中键或空格键+左键用于拖动画布
        if event.button() == Qt.MouseButton.MiddleButton or \
           (event.button() == Qt.MouseButton.LeftButton and 
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self.panning = True
            self.pan_start_pos = screen_pos
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return
        
        if event.button() == Qt.MouseButton.LeftButton:
            if self.current_mode == "select":
                self.handle_select_mode(canvas_pos)
            elif self.current_mode == "draw_polygon":
                self.handle_polygon_drawing(canvas_pos)
            elif self.current_mode == "draw_bezier":
                # 贝塞尔曲线通过点击添加控制点
                if not self.drawing:
                    self.start_drawing(canvas_pos)
                else:
                    self.handle_bezier_drawing(canvas_pos)
            # 新增：参数曲线通过点击添加控制点
            elif self.current_mode in ["draw_parametric_bezier", "draw_decasteljau_bezier", "draw_bspline"]:
                if not self.drawing:
                    self.start_drawing(canvas_pos)
                else:
                    # 添加控制点
                    if isinstance(self.current_shape, ParametricBezierCurve):
                        self.current_shape.add_control_point(canvas_pos)
                        # 检查是否达到目标点数
                        current_points = len(self.current_shape.control_points)
                        if current_points >= self.bezier_target_points:
                            # 达到目标点数，自动完成
                            self.finish_drawing()
                        else:
                            # 显示还需要多少个点
                            remaining = self.bezier_target_points - current_points
                            if self.main_window:
                                degree = self.bezier_target_points - 1
                                self.main_window.statusbar.showMessage(
                                    f"Bézier曲线 ({degree}次)：已添加{current_points}个点，还需{remaining}个点", 2000)
                        self.update()
                    elif isinstance(self.current_shape, BSplineCurve):
                        self.current_shape.add_control_point(canvas_pos)
                        # B样条曲线：需要至少 degree+1 个点才能绘制
                        min_points = self.bspline_degree + 1
                        current_points = len(self.current_shape.control_points)
                        if self.main_window:
                            if current_points < min_points:
                                remaining = min_points - current_points
                                self.main_window.statusbar.showMessage(
                                    f"B样条曲线 ({self.bspline_degree}次)：已添加{current_points}个点，至少需要{min_points}个点（还需{remaining}个）", 2000)
                            else:
                                self.main_window.statusbar.showMessage(
                                    f"B样条曲线 ({self.bspline_degree}次)：已添加{current_points}个点，按回车完成", 2000)
                        self.update()
            else:
                self.start_drawing(canvas_pos)
                
        elif event.button() == Qt.MouseButton.RightButton:
            if self.current_mode == "draw_polygon" and self.drawing_polygon:
                self.finish_polygon()
            elif self.current_mode == "draw_bezier" and self.drawing:
                # 右键完成贝塞尔曲线绘制（至少需要4个点）
                if self.current_shape and len(self.current_shape.points) >= 4:
                    self.finish_drawing()
            else:
                self.handle_right_click(canvas_pos, event)
                
        self.canvas_clicked.emit(canvas_pos)
        
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        screen_pos = QPointF(event.position())
        canvas_pos = self.screen_to_canvas(screen_pos)
        self.last_mouse_pos = canvas_pos
        
        # 处理画布拖动
        if self.panning:
            delta = screen_pos - self.pan_start_pos
            self.pan_offset += delta
            self.pan_start_pos = screen_pos
            self.update()
            return
        
        if self.drawing and self.current_shape:
            # 吸附到网格（如果启用）
            canvas_pos = self.snap_to_grid_point(canvas_pos)
            
            # 更新正在绘制的图形
            if self.current_mode == "draw_curve":
                # 曲线需要连续添加点
                if hasattr(self.current_shape, 'add_point'):
                    # 使用智能采样策略
                    if self._should_add_curve_point(canvas_pos):
                        self.current_shape.add_point(canvas_pos)
            elif self.current_mode == "draw_bezier":
                # Windows画图工具风格：拖动时更新控制点
                if isinstance(self.current_shape, BezierCurve) and len(self.current_shape.points) == 4:
                    if hasattr(self.current_shape, 'bezier_state'):
                        if self.current_shape.bezier_state == "adjust_control1":
                            # 调整第一个控制点
                            self.current_shape.points[1] = canvas_pos
                        elif self.current_shape.bezier_state == "adjust_control2":
                            # 调整第二个控制点
                            self.current_shape.points[2] = canvas_pos
                elif len(self.current_shape.points) == 1:
                    # 第二个点（终点）跟随鼠标
                    pass
            elif self.current_mode in ["draw_parametric_bezier", "draw_decasteljau_bezier", "draw_bspline"]:
                # 参数曲线：不在鼠标移动时添加点，只在点击时添加
                # 这样避免产生密集的控制点
                pass
            else:
                # 其他图形使用update_points方法
                self.current_shape.update_points(canvas_pos)
            self.update()
        elif self.resizing and self.selected_shape and self.resize_handle:
            # 检查图形所在图层是否被锁定
            if self.layer_manager and hasattr(self.selected_shape, 'layer_id'):
                if self.layer_manager.is_layer_locked(self.selected_shape.layer_id):
                    # 图层被锁定，不允许缩放
                    return
            
            # 缩放选中的图形
            self.resize_shape(canvas_pos)
            self.update()
        elif self.dragging and self.selected_shape:
            # 新增：处理参数曲线/曲面控制点拖拽
            if isinstance(self.selected_shape, (ParametricBezierCurve, BSplineCurve)):
                if self.selected_shape.dragging_point_index >= 0:
                    self.selected_shape.update_control_point(
                        self.selected_shape.dragging_point_index, canvas_pos)
                    self.update()
                    return
            # 检查新的曲面类型
            elif BicubicBezierSurface and isinstance(self.selected_shape, (BicubicBezierSurface, TriangularBezierSurface)):
                if self.selected_shape.dragging_point_index != (-1, -1):
                    i, j = self.selected_shape.dragging_point_index
                    
                    # 计算鼠标移动增量
                    if hasattr(self, 'last_drag_pos'):
                        dx = canvas_pos.x() - self.last_drag_pos.x()
                        dy = canvas_pos.y() - self.last_drag_pos.y()
                    else:
                        dx, dy = 0, 0
                    self.last_drag_pos = canvas_pos
                    
                    # 将屏幕增量通过逆旋转变换转换到控制点坐标系
                    import math
                    # 主要考虑Z轴旋转（屏幕平面内的旋转）
                    angle_z = math.radians(-self.selected_shape.rotation_z)  # 逆旋转
                    cos_z = math.cos(angle_z)
                    sin_z = math.sin(angle_z)
                    dx_local = dx * cos_z - dy * sin_z
                    dy_local = dx * sin_z + dy * cos_z
                    
                    # 考虑缩放因子：屏幕增量需要除以scale才能得到正确的控制点增量
                    scale_factor = getattr(self.selected_shape, 'scale', 1.0)
                    if scale_factor != 0:
                        dx_local /= scale_factor
                        dy_local /= scale_factor
                    
                    if isinstance(self.selected_shape, BicubicBezierSurface):
                        old_point = self.selected_shape.control_grid[i][j]
                        # 使用逆旋转后的增量更新
                        new_point = Point3D(old_point.x + dx_local, old_point.y + dy_local, old_point.z)
                        self.selected_shape.update_control_point(i, j, new_point)
                    else:  # TriangularBezierSurface
                        old_point = self.selected_shape.control_points[i][j]
                        new_point = Point3D(old_point.x + dx_local, old_point.y + dy_local, old_point.z)
                        self.selected_shape.update_control_point(i, j, new_point)
                    self.update()
                    return
            elif isinstance(self.selected_shape, BezierSurface):
                if self.selected_shape.dragging_point_index != (-1, -1):
                    i, j = self.selected_shape.dragging_point_index
                    old_point = self.selected_shape.control_grid[i][j]
                    new_point = Point3D(canvas_pos.x(), canvas_pos.y(), old_point.z)
                    self.selected_shape.update_control_point(i, j, new_point)
                    self.update()
                    return
            
            # 检查图形位置是否被锁定
            if hasattr(self.selected_shape, 'position_locked') and self.selected_shape.position_locked:
                return
            
            # 检查图形所在图层是否被锁定
            if self.layer_manager and hasattr(self.selected_shape, 'layer_id'):
                if self.layer_manager.is_layer_locked(self.selected_shape.layer_id):
                    # 图层被锁定，不允许移动
                    return
            
            # 计算屏幕坐标的总偏移量
            total_screen_delta_x = screen_pos.x() - self.drag_start_screen_pos.x()
            total_screen_delta_y = screen_pos.y() - self.drag_start_screen_pos.y()
            
            # 转换为画布坐标的总偏移量
            total_canvas_delta_x = total_screen_delta_x / self.zoom_factor
            total_canvas_delta_y = total_screen_delta_y / self.zoom_factor
            
            # 对于Curve类型（画笔绘制的曲线），使用特殊的拖动处理来避免精度损失
            if isinstance(self.selected_shape, Curve) and self.drag_start_shape_raw_points:
                # 恢复到拖动开始时的位置，然后应用总偏移量
                for i in range(len(self.selected_shape.raw_points)):
                    self.selected_shape.raw_points[i] = QPointF(
                        self.drag_start_shape_raw_points[i].x() + total_canvas_delta_x,
                        self.drag_start_shape_raw_points[i].y() + total_canvas_delta_y
                    )
                for i in range(len(self.selected_shape.points)):
                    self.selected_shape.points[i] = QPointF(
                        self.drag_start_shape_points[i].x() + total_canvas_delta_x,
                        self.drag_start_shape_points[i].y() + total_canvas_delta_y
                    )
            else:
                # 其他图形：计算增量并移动
                screen_delta_x = screen_pos.x() - self.last_drag_screen_pos.x()
                screen_delta_y = screen_pos.y() - self.last_drag_screen_pos.y()
                canvas_delta_x = screen_delta_x / self.zoom_factor
                canvas_delta_y = screen_delta_y / self.zoom_factor
                self.selected_shape.move(canvas_delta_x, canvas_delta_y)
                self.last_drag_screen_pos = screen_pos
            
            self.update()
        elif self.drawing_polygon:
            # 多边形绘制时的鼠标跟踪
            self.update()
            
        # 更新鼠标光标
        self.update_cursor(screen_pos)
    
    def get_shapes_by_layer(self, layer_id):
        """获取指定图层的所有图形"""
        return [shape for shape in self.shapes_list if hasattr(shape, 'layer_id') and shape.layer_id == layer_id]
    
    def merge_layers_shapes(self, source_layer_ids, target_layer_id):
        """将多个图层的图形合并到目标图层"""
        for shape in self.shapes_list:
            if hasattr(shape, 'layer_id') and shape.layer_id in source_layer_ids:
                shape.layer_id = target_layer_id
        self.update()
            
    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        # 处理画布拖动结束
        if (event.button() == Qt.MouseButton.MiddleButton or 
            event.button() == Qt.MouseButton.LeftButton) and self.panning:
            self.panning = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
            return
        
        if event.button() == Qt.MouseButton.LeftButton:
            # 对于贝塞尔曲线、参数曲线和多边形，不在鼠标释放时完成绘制
            # 这些图形需要多次点击才能完成
            if self.drawing and self.current_shape:
                if self.current_mode not in ["draw_bezier", "draw_polygon", "draw_parametric_bezier", "draw_decasteljau_bezier", "draw_bspline"]:
                    self.finish_drawing()
            elif self.dragging:
                # 新增：重置参数曲线/曲面的拖拽状态
                if self.selected_shape:
                    if isinstance(self.selected_shape, (ParametricBezierCurve, BSplineCurve)):
                        self.selected_shape.dragging_point_index = -1
                    elif BicubicBezierSurface and isinstance(self.selected_shape, (BicubicBezierSurface, TriangularBezierSurface)):
                        self.selected_shape.dragging_point_index = (-1, -1)
                        if hasattr(self, 'last_drag_pos'):
                            delattr(self, 'last_drag_pos')  # 清除拖动位置记录
                    elif isinstance(self.selected_shape, BezierSurface):
                        self.selected_shape.dragging_point_index = (-1, -1)
                self.dragging = False
            elif self.resizing:
                self.resizing = False
                self.resize_handle = None
                
    def handle_select_mode(self, pos):
        """处理选择模式"""
        # 如果有选中的图形，先检查是否点击了缩放控制点
        if self.selected_shape:
            # 新增：检查参数曲线/曲面的控制点
            if isinstance(self.selected_shape, (ParametricBezierCurve, BSplineCurve)):
                point_idx = self.selected_shape.hit_control_point(pos)
                if point_idx >= 0:
                    self.selected_shape.dragging_point_index = point_idx
                    self.dragging = True
                    return
            # 检查新的曲面类型
            elif BicubicBezierSurface and isinstance(self.selected_shape, (BicubicBezierSurface, TriangularBezierSurface)):
                point_idx = self.selected_shape.hit_control_point(pos)
                if point_idx != (-1, -1):
                    self.selected_shape.dragging_point_index = point_idx
                    self.last_drag_pos = pos  # 初始化拖动位置
                    self.dragging = True
                    return
            elif isinstance(self.selected_shape, BezierSurface):
                point_idx = self.selected_shape.hit_control_point(pos)
                if point_idx != (-1, -1):
                    self.selected_shape.dragging_point_index = point_idx
                    self.dragging = True
                    return
            
            handle = self.get_resize_handle_at_pos(pos)
            if handle:
                self.resizing = True
                self.resize_handle = handle
                return
                
        # 查找被点击的图形（从上到下）
        clicked_shape = None
        for shape in reversed(self.shapes_list):
            # 应用逆变换来正确检测旋转/缩放后的图形
            transformed_pos = shape.inverse_transform_point(pos) if hasattr(shape, 'inverse_transform_point') else pos
            if shape.is_hit(transformed_pos):
                clicked_shape = shape
                break
                
        if clicked_shape:
            # 选中图形
            self.select_shape(clicked_shape)
            self.dragging = True
            # 如果是Curve类型，保存初始点位置（用于精确拖动）
            if isinstance(clicked_shape, Curve):
                self.drag_start_shape_raw_points = [QPointF(p) for p in clicked_shape.raw_points]
                self.drag_start_shape_points = [QPointF(p) for p in clicked_shape.points]
            # 初始化拖动参考位置（用于非Curve图形）
            self.last_drag_screen_pos = self.drag_start_screen_pos
        else:
            # 取消选择
            self.deselect_shape()
            
    def get_resize_handle_at_pos(self, pos):
        """获取位置处的缩放控制点"""
        if not self.selected_shape:
            return None
            
        bounds = self.selected_shape.get_bounds()
        handle_size = 8
        
        # 定义8个控制点位置
        handles = {
            'top_left': QPointF(bounds.left(), bounds.top()),
            'top_center': QPointF(bounds.center().x(), bounds.top()),
            'top_right': QPointF(bounds.right(), bounds.top()),
            'middle_left': QPointF(bounds.left(), bounds.center().y()),
            'middle_right': QPointF(bounds.right(), bounds.center().y()),
            'bottom_left': QPointF(bounds.left(), bounds.bottom()),
            'bottom_center': QPointF(bounds.center().x(), bounds.bottom()),
            'bottom_right': QPointF(bounds.right(), bounds.bottom())
        }
        
        # 检查鼠标是否在某个控制点附近
        for handle_name, handle_pos in handles.items():
            if abs(pos.x() - handle_pos.x()) <= handle_size/2 and abs(pos.y() - handle_pos.y()) <= handle_size/2:
                return handle_name
                
        return None
        
    def resize_shape(self, pos):
        """缩放图形"""
        if not self.selected_shape or not self.resize_handle:
            return
            
        bounds = self.selected_shape.get_bounds()
        
        # 根据控制点类型进行不同的缩放操作
        if hasattr(self.selected_shape, 'start_point') and hasattr(self.selected_shape, 'end_point'):
            # 直线的缩放
            if self.resize_handle in ['top_left', 'bottom_left']:
                self.selected_shape.start_point = pos
            elif self.resize_handle in ['top_right', 'bottom_right']:
                self.selected_shape.end_point = pos
                
        elif hasattr(self.selected_shape, 'top_left') and hasattr(self.selected_shape, 'bottom_right'):
            # 矩形的缩放
            if self.resize_handle == 'top_left':
                self.selected_shape.top_left = pos
            elif self.resize_handle == 'bottom_right':
                self.selected_shape.bottom_right = pos
            elif self.resize_handle == 'top_right':
                self.selected_shape.top_left = QPointF(self.selected_shape.top_left.x(), pos.y())
                self.selected_shape.bottom_right = QPointF(pos.x(), self.selected_shape.bottom_right.y())
            elif self.resize_handle == 'bottom_left':
                self.selected_shape.top_left = QPointF(pos.x(), self.selected_shape.top_left.y())
                self.selected_shape.bottom_right = QPointF(self.selected_shape.bottom_right.x(), pos.y())
                
        elif hasattr(self.selected_shape, 'center') and hasattr(self.selected_shape, 'radius'):
            # 圆形的缩放
            center = self.selected_shape.center
            new_radius = ((pos.x() - center.x()) ** 2 + (pos.y() - center.y()) ** 2) ** 0.5
            self.selected_shape.radius = max(5, new_radius)  # 最小半径为5
            
    def _should_add_curve_point(self, pos):
        """智能判断是否应该添加曲线点"""
        if not hasattr(self.current_shape, 'raw_points') or len(self.current_shape.raw_points) == 0:
            return True
            
        raw_points = self.current_shape.raw_points
        
        # 距离检测：最小距离阈值
        min_distance = 5.0
        last_point = raw_points[-1]
        distance = ((pos.x() - last_point.x()) ** 2 + (pos.y() - last_point.y()) ** 2) ** 0.5
        
        if distance < min_distance:
            return False
            
        # 如果只有一个点，直接添加
        if len(raw_points) < 2:
            return True
            
        # 角度检测：避免添加共线的点
        if len(raw_points) >= 2:
            p1 = raw_points[-2]
            p2 = raw_points[-1]
            p3 = pos
            
            # 计算角度变化
            import math
            
            # 向量 p1->p2 和 p2->p3
            v1 = (p2.x() - p1.x(), p2.y() - p1.y())
            v2 = (p3.x() - p2.x(), p3.y() - p2.y())
            
            # 计算向量长度
            len1 = (v1[0] ** 2 + v1[1] ** 2) ** 0.5
            len2 = (v2[0] ** 2 + v2[1] ** 2) ** 0.5
            
            if len1 > 0 and len2 > 0:
                # 计算夹角余弦值
                cos_angle = (v1[0] * v2[0] + v1[1] * v2[1]) / (len1 * len2)
                cos_angle = max(-1, min(1, cos_angle))  # 限制在[-1, 1]范围内
                
                # 如果角度变化太小（接近直线），且距离不够远，则跳过
                angle_threshold = math.cos(math.radians(10))  # 10度阈值
                if cos_angle > angle_threshold and distance < min_distance * 2:
                    return False
        
        # 速度检测：如果移动太快，增加采样密度
        if hasattr(self, 'last_curve_time'):
            import time
            current_time = time.time()
            time_diff = current_time - self.last_curve_time
            
            if time_diff > 0:
                speed = distance / time_diff
                # 高速移动时降低距离阈值
                if speed > 500:  # 像素/秒
                    min_distance = max(2.0, min_distance * 0.5)
                    
        # 更新时间戳
        import time
        self.last_curve_time = time.time()
        
        return distance >= min_distance

    def update_cursor(self, screen_pos):
        """更新鼠标光标"""
        # 如果正在拖动画布，不改变光标
        if self.panning:
            return
            
        # 检查是否按住Shift键（准备拖动画布）
        from PyQt6.QtWidgets import QApplication
        modifiers = QApplication.keyboardModifiers()
        if modifiers & Qt.KeyboardModifier.ShiftModifier:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            return
        
        if self.current_mode == "select" and self.selected_shape:
            canvas_pos = self.screen_to_canvas(screen_pos)
            handle = self.get_resize_handle_at_pos(canvas_pos)
            if handle:
                # 根据控制点设置不同的光标
                if handle in ['top_left', 'bottom_right']:
                    self.setCursor(Qt.CursorShape.SizeFDiagCursor)
                elif handle in ['top_right', 'bottom_left']:
                    self.setCursor(Qt.CursorShape.SizeBDiagCursor)
                elif handle in ['top_center', 'bottom_center']:
                    self.setCursor(Qt.CursorShape.SizeVerCursor)
                elif handle in ['middle_left', 'middle_right']:
                    self.setCursor(Qt.CursorShape.SizeHorCursor)
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
             
    def handle_polygon_drawing(self, pos):
        """处理多边形绘制"""
        # 检查当前活动图层是否被锁定
        if self.layer_manager:
            active_layer_id = self.layer_manager.get_active_layer_id()
            if active_layer_id and self.layer_manager.is_layer_locked(active_layer_id):
                # 图层被锁定，不允许绘制
                print(f"图层 {active_layer_id} 已锁定，无法绘制多边形")
                return
        
        if not self.drawing_polygon:
            # 开始绘制多边形
            self.drawing_polygon = True
            self.polygon_points = [pos]
        else:
            # 添加新点
            self.polygon_points.append(pos)
            
        self.update()
        
    def handle_bezier_drawing(self, pos):
        """处理贝塞尔曲线绘制 - Windows画图工具风格"""
        # 吸附到网格
        pos = self.snap_to_grid_point(pos)
        
        # 检查当前活动图层是否被锁定
        if self.layer_manager:
            active_layer_id = self.layer_manager.get_active_layer_id()
            if active_layer_id and self.layer_manager.is_layer_locked(active_layer_id):
                return
        
        if not self.current_shape or not isinstance(self.current_shape, BezierCurve):
            return
        
        # Windows画图工具风格：
        # 第1次点击已经设置了起点
        # 第2次点击：设置终点，同时初始化两个控制点在中点
        if len(self.current_shape.points) == 1:
            start = self.current_shape.points[0]
            end = pos
            # 控制点初始都在直线的中点
            mid = QPointF((start.x() + end.x()) / 2, (start.y() + end.y()) / 2)
            self.current_shape.points = [start, mid, mid, end]
            self.current_shape.bezier_state = "adjust_control1"  # 进入调整控制点1的状态
            self.update()
        
        # 第3次点击：确认控制点1的位置
        elif len(self.current_shape.points) == 4 and hasattr(self.current_shape, 'bezier_state'):
            if self.current_shape.bezier_state == "adjust_control1":
                self.current_shape.bezier_state = "adjust_control2"  # 进入调整控制点2的状态
                self.update()
            # 第4次点击：确认控制点2的位置，完成绘制
            elif self.current_shape.bezier_state == "adjust_control2":
                self.finish_drawing()
    
    def snap_to_grid_point(self, pos):
        """将点吸附到网格"""
        if hasattr(self, 'snap_to_grid') and self.snap_to_grid and self.grid_enabled:
            x = round(pos.x() / self.grid_size) * self.grid_size
            y = round(pos.y() / self.grid_size) * self.grid_size
            return QPointF(x, y)
        return pos
        
    def start_drawing(self, pos):
        """开始绘制图形"""
        # 吸附到网格
        pos = self.snap_to_grid_point(pos)
        
        # 检查当前活动图层是否被锁定
        if self.layer_manager:
            active_layer_id = self.layer_manager.get_active_layer_id()
            if active_layer_id and self.layer_manager.is_layer_locked(active_layer_id):
                # 图层被锁定，不允许绘制
                print(f"图层 {active_layer_id} 已锁定，无法绘制图形")
                return
        
        self.drawing = True
        
        if self.current_mode == "draw_line":
            self.current_shape = Line(pos.x(), pos.y(), pos.x(), pos.y())
        elif self.current_mode == "draw_rectangle":
            self.current_shape = Rectangle(pos.x(), pos.y(), pos.x(), pos.y())
        elif self.current_mode == "draw_circle":
            self.current_shape = Circle(pos.x(), pos.y(), 0)
        elif self.current_mode == "draw_ellipse":
            self.current_shape = Ellipse(pos.x(), pos.y(), pos.x(), pos.y())
        elif self.current_mode == "draw_curve":
            self.current_shape = Curve([pos], self.current_brush_type)
            # 设置平滑度
            if hasattr(self.current_shape, 'smoothness'):
                self.current_shape.smoothness = self.current_smoothness
        elif self.current_mode == "draw_text":
            # 文本工具：在画布上创建文本编辑器
            self.create_text_editor(pos)
            return
        elif self.current_mode == "draw_bezier":
            # 贝塞尔曲线：需要4个点（起点、控制点1、控制点2、终点）
            self.current_shape = BezierCurve([pos])
            self.drawing = True  # 设置绘制状态
        elif self.current_mode == "draw_triangle":
            self.current_shape = Triangle(pos.x(), pos.y(), pos.x(), pos.y())
        elif self.current_mode == "draw_pentagon":
            self.current_shape = Pentagon(pos.x(), pos.y(), pos.x(), pos.y())
        elif self.current_mode == "draw_hexagon":
            self.current_shape = Hexagon(pos.x(), pos.y(), pos.x(), pos.y())
        elif self.current_mode == "draw_star":
            self.current_shape = Star(pos.x(), pos.y(), pos.x(), pos.y())
        elif self.current_mode == "draw_rounded_rectangle":
            self.current_shape = RoundedRectangle(pos.x(), pos.y(), pos.x(), pos.y())
        # 新增：参数曲线模式
        elif self.current_mode == "draw_parametric_bezier":
            # 参数化Bézier曲线（使用Bernstein基函数）
            self.current_shape = ParametricBezierCurve([], algorithm="bernstein")
            self.drawing = True
        elif self.current_mode == "draw_decasteljau_bezier":
            # 参数化Bézier曲线（使用de Casteljau算法）
            self.current_shape = ParametricBezierCurve([], algorithm="de_casteljau")
            self.drawing = True
        elif self.current_mode == "draw_bspline":
            # B样条曲线（使用用户设置的次数）
            self.current_shape = BSplineCurve([], degree=self.bspline_degree)
            self.drawing = True
        elif self.current_mode == "draw_bicubic_surface":
            # 双三次Bézier曲面：点击创建4x4控制点网格
            import math
            center_x = pos.x()
            center_y = pos.y()
            
            grid = []
            for i in range(4):
                row = []
                for j in range(4):
                    x = center_x + (i - 1.5) * 60
                    y = center_y + (j - 1.5) * 60
                    z = 20 * math.sin(i * 0.5) * math.cos(j * 0.5)
                    row.append(Point3D(x, y, z))
                grid.append(row)
            
            if USE_NEW_SURFACES:
                self.current_shape = BicubicBezierSurface(grid)
            else:
                self.current_shape = BezierSurface(grid)
            
            # 立即完成并添加到shapes_list
            if self.current_shape:
                self.apply_properties_to_shape(self.current_shape)
                self.shapes_list.append(self.current_shape)
                print(f"[Canvas] 双三次曲面已添加，当前图形总数: {len(self.shapes_list)}")
                if self.main_window and hasattr(self.main_window, 'save_state'):
                    self.main_window.save_state()
                self.current_shape = None
            self.drawing = False
            self.update()
            return  # 立即返回，不执行后面的代码
            
        elif self.current_mode == "draw_triangular_surface":
            # 三边Bézier曲面：点击创建三角形控制点
            import math
            center_x = pos.x()
            center_y = pos.y()
            
            if USE_NEW_SURFACES:
                # 创建三角形控制点（金字塔形）
                size = 100
                p0 = Point3D(center_x, center_y - size * 0.866, 0)
                p1 = Point3D(center_x - size, center_y + size * 0.866, 0)
                p2 = Point3D(center_x + size, center_y + size * 0.866, 0)
                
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
                
                self.current_shape = TriangularBezierSurface(points)
            else:
                # 如果没有新模块，创建双三次曲面作为替代
                grid = []
                for i in range(4):
                    row = []
                    for j in range(4):
                        x = center_x + (i - 1.5) * 60
                        y = center_y + (j - 1.5) * 60
                        z = 20 * math.sin(i * 0.5) * math.cos(j * 0.5)
                        row.append(Point3D(x, y, z))
                    grid.append(row)
                self.current_shape = BezierSurface(grid)
            
            # 立即完成并添加到shapes_list
            if self.current_shape:
                self.apply_properties_to_shape(self.current_shape)
                self.shapes_list.append(self.current_shape)
                print(f"[Canvas] 三边曲面已添加，当前图形总数: {len(self.shapes_list)}")
                if self.main_window and hasattr(self.main_window, 'save_state'):
                    self.main_window.save_state()
                self.current_shape = None
            self.drawing = False
            self.update()
            return  # 立即返回，不执行后面的代码
            
        elif self.current_mode == "draw_bezier_surface":
            # 保留旧的Bézier曲面模式以向后兼容
            import math
            center_x = pos.x()
            center_y = pos.y()
            
            grid = []
            for i in range(4):
                row = []
                for j in range(4):
                    x = center_x + (i - 1.5) * 60
                    y = center_y + (j - 1.5) * 60
                    z = 20 * math.sin(i * 0.5) * math.cos(j * 0.5)
                    row.append(Point3D(x, y, z))
                grid.append(row)
            
            if USE_NEW_SURFACES:
                self.current_shape = BicubicBezierSurface(grid)
            else:
                self.current_shape = BezierSurface(grid)
            self.drawing = False  # 曲面创建后立即完成
            
        if self.current_shape:
            self.apply_properties_to_shape(self.current_shape)
            self.update()  # 触发重绘以显示新图形
            
    def finish_drawing(self):
        """完成图形绘制"""
        if self.current_shape:
            # 清除贝塞尔曲线的绘制状态
            if isinstance(self.current_shape, BezierCurve) and hasattr(self.current_shape, 'bezier_state'):
                self.current_shape.bezier_state = None
            
            # 标记参数曲线为已完成（隐藏控制点）
            if isinstance(self.current_shape, (ParametricBezierCurve, BSplineCurve)):
                self.current_shape.finished = True
            
            self.shapes_list.append(self.current_shape)
            print(f"[Canvas] 图形已添加，当前图形总数: {len(self.shapes_list)}")
            self.current_shape = None
            
            # 通知主窗口保存状态（用于撤销）
            if self.main_window and hasattr(self.main_window, 'save_state'):
                print(f"[Canvas] 调用主窗口的save_state")
                self.main_window.save_state()
            else:
                print(f"[Canvas] 警告：主窗口引用未设置或没有save_state方法")
            
        self.drawing = False
        self.update()
        
    def finish_polygon(self):
        """完成多边形绘制"""
        if len(self.polygon_points) >= 3:
            polygon = Polygon(self.polygon_points)
            self.apply_properties_to_shape(polygon)
            self.shapes_list.append(polygon)
            
        self.drawing_polygon = False
        self.polygon_points = []
        self.update()
        
    def finish_current_drawing(self):
        """结束当前绘制"""
        if self.drawing_polygon:
            self.finish_polygon()
        elif self.drawing:
            self.finish_drawing()
            
    def create_text_editor(self, pos):
        """在指定位置创建文本编辑器"""
        # 如果已有文本编辑器，先完成之前的编辑
        if self.text_editor:
            self.finish_text_editing()
        
        # 将画布坐标转换为屏幕坐标
        screen_pos = self.canvas_to_screen(pos)
        
        # 创建文本编辑器
        self.text_editor = QTextEdit(self)
        self.text_edit_position = pos
        
        # 设置字体
        font = QFont(self.current_font_family, self.current_font_size)
        self.text_editor.setFont(font)
        
        # 设置文本颜色
        self.text_editor.setStyleSheet(f"""
            QTextEdit {{
                background-color: white;
                border: 2px dashed #3b82f6;
                border-radius: 2px;
                padding: 4px;
                color: {self.current_text_color.name()};
            }}
        """)
        
        # 设置初始大小和位置
        initial_width = 200
        initial_height = 100
        self.text_editor.setGeometry(
            int(screen_pos.x()),
            int(screen_pos.y()),
            initial_width,
            initial_height
        )
        
        # 显示并获取焦点
        self.text_editor.show()
        self.text_editor.setFocus()
        
    def finish_text_editing(self):
        """完成文本编辑"""
        if not self.text_editor:
            return
        
        # 获取文本内容
        text_content = self.text_editor.toPlainText().strip()
        
        if text_content:
            # 创建Text对象
            text_shape = Text(
                self.text_edit_position.x(),
                self.text_edit_position.y(),
                text_content,
                self.current_font_family,
                self.current_font_size
            )
            text_shape.text_color = self.current_text_color
            
            # 添加到图形列表
            self.shapes_list.append(text_shape)
            
            # 通知主窗口保存状态
            if self.main_window and hasattr(self.main_window, 'save_state'):
                self.main_window.save_state()
        
        # 删除文本编辑器
        self.text_editor.deleteLater()
        self.text_editor = None
        self.text_edit_position = None
        
        # 更新画布
        self.update()
            
    def select_shape(self, shape):
        """选中图形"""
        # 取消之前的选择
        if self.selected_shape:
            self.selected_shape.selected = False
            
        # 选中新图形
        self.selected_shape = shape
        shape.selected = True
        self.shape_selected.emit(shape)
        self.update()
        
    def deselect_shape(self):
        """取消选择图形"""
        if self.selected_shape:
            self.selected_shape.selected = False
            self.selected_shape = None
            self.shape_deselected.emit()
            self.update()
            
    def delete_selected_shape(self):
        """删除选中的图形"""
        if self.selected_shape and self.selected_shape in self.shapes_list:
            # 检查图形所在图层是否被锁定
            if self.layer_manager and hasattr(self.selected_shape, 'layer_id'):
                if self.layer_manager.is_layer_locked(self.selected_shape.layer_id):
                    # 图层被锁定，不允许删除
                    print(f"图层 {self.selected_shape.layer_id} 已锁定，无法删除图形")
                    return
            
            # 通知主窗口保存状态（用于撤销重做）
            if self.main_window and hasattr(self.main_window, 'save_state'):
                self.main_window.save_state()
                
            self.shapes_list.remove(self.selected_shape)
            self.selected_shape = None
            self.shape_deselected.emit()
            self.update()
            
    def clear_canvas(self):
        """清空画布"""
        self.shapes_list.clear()
        self.current_shape = None
        self.selected_shape = None
        self.finish_current_drawing()
        self.shape_deselected.emit()
        self.update()
        
    def get_shapes_data(self):
        """获取所有图形的数据"""
        return [shape.to_dict() for shape in self.shapes_list]
        
    def load_shapes_data(self, shapes_data):
        """加载图形数据"""
        self.clear_canvas()
        
        for shape_data in shapes_data:
            try:
                shape = create_shape_from_dict(shape_data)
                self.shapes_list.append(shape)
            except Exception as e:
                print(f"加载图形失败: {e}")
                
        self.update()
        
    def keyPressEvent(self, event):
        """键盘按下事件"""
        if event.key() == Qt.Key.Key_Delete:
            self.delete_selected_shape()
        elif event.key() == Qt.Key.Key_Escape:
            self.finish_current_drawing()
            self.deselect_shape()
        else:
            super().keyPressEvent(event)
    
    def wheelEvent(self, event):
        """鼠标滚轮事件"""
        # 检查是否按下了Ctrl键
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            # 获取鼠标位置
            mouse_pos = QPointF(event.position())
            
            # 计算缩放因子
            if event.angleDelta().y() > 0:
                # 向上滚动，放大
                scale_factor = 1 + self.zoom_step
            else:
                # 向下滚动，缩小
                scale_factor = 1 - self.zoom_step
            
            # 检查缩放限制
            new_zoom = self.zoom_factor * scale_factor
            if new_zoom < self.min_zoom or new_zoom > self.max_zoom:
                return
            
            # 执行视觉缩放
            self.zoom_at_point(mouse_pos, scale_factor)
            
            # 阻止事件传播
            event.accept()
        else:
            # 如果没有按Ctrl键，传递给父类处理
            super().wheelEvent(event)
    
    def zoom_at_point(self, point, scale_factor):
        """在指定点进行视觉缩放"""
        # 保存旧的缩放因子
        old_zoom = self.zoom_factor
        
        # 更新缩放因子
        self.zoom_factor *= scale_factor
        
        # 限制缩放范围
        self.zoom_factor = max(self.min_zoom, min(self.max_zoom, self.zoom_factor))
        
        # 如果缩放因子没有实际改变，直接返回
        if abs(self.zoom_factor - old_zoom) < 0.001:
            return
        
        # 计算实际的缩放比例
        actual_scale = self.zoom_factor / old_zoom
        
        # 调整平移偏移量，使缩放围绕鼠标位置进行
        # 计算缩放前鼠标位置对应的画布坐标
        canvas_point = (point - self.pan_offset) / old_zoom
        
        # 计算新的平移偏移量，使鼠标位置在缩放后保持不变
        self.pan_offset = point - canvas_point * self.zoom_factor
        
        # 更新显示
        self.update()
    
    def reset_zoom(self):
        """重置缩放到100%"""
        if abs(self.zoom_factor - 1.0) < 0.001:
            return
        
        # 重置缩放和平移
        self.zoom_factor = 1.0
        self.pan_offset = QPointF(0, 0)
        
        # 更新显示
        self.update()
    
    def get_zoom_factor(self):
        """获取当前缩放因子"""
        return self.zoom_factor
    
    def show_rotate_dialog(self):
        """显示旋转对话框"""
        if not self.selected_shape:
            return
        
        # 导入对话框类
        from gui.transform_dialogs import RotateDialog
        
        # 检查是否是3D曲面（使用rotation_z）
        is_3d_surface = hasattr(self.selected_shape, 'rotation_z')
        
        # 获取当前旋转角度
        if is_3d_surface:
            current_rotation = getattr(self.selected_shape, 'rotation_z', 0.0)
        else:
            current_rotation = getattr(self.selected_shape, 'rotation', 0.0)
        
        # 显示对话框
        dialog = RotateDialog(current_rotation, self)
        if dialog.exec():
            # 应用新的旋转角度
            new_rotation = dialog.get_rotation()
            
            if is_3d_surface:
                # 3D曲面：设置rotation_z并重新生成曲面
                self.selected_shape.rotation_z = new_rotation
                if hasattr(self.selected_shape, '_generate_surface'):
                    self.selected_shape._generate_surface()
            elif hasattr(self.selected_shape, 'rotation'):
                self.selected_shape.rotation = new_rotation
            
            self.update()
            
            # 通知主窗口保存状态（用于撤销）
            if self.main_window and hasattr(self.main_window, 'save_state'):
                self.main_window.save_state()
    
    def show_scale_dialog(self):
        """显示缩放对话框"""
        if not self.selected_shape:
            return
        
        # 导入对话框类
        from gui.transform_dialogs import ScaleDialog
        
        # 检查是否是3D曲面（使用单一scale属性）
        is_3d_surface = hasattr(self.selected_shape, 'rotation_z') and hasattr(self.selected_shape, 'scale')
        
        # 获取当前缩放值
        if is_3d_surface:
            # 3D曲面使用统一缩放
            current_scale = getattr(self.selected_shape, 'scale', 1.0)
            current_scale_x = current_scale
            current_scale_y = current_scale
        else:
            current_scale_x = getattr(self.selected_shape, 'scale_x', 1.0)
            current_scale_y = getattr(self.selected_shape, 'scale_y', 1.0)
        
        # 显示对话框
        dialog = ScaleDialog(current_scale_x, current_scale_y, self)
        if dialog.exec():
            # 应用新的缩放值
            scale_x, scale_y = dialog.get_scale()
            
            if is_3d_surface:
                # 3D曲面：使用统一缩放（取平均值或X值）
                self.selected_shape.scale = scale_x
                if hasattr(self.selected_shape, '_generate_surface'):
                    self.selected_shape._generate_surface()
            else:
                if hasattr(self.selected_shape, 'scale_x'):
                    self.selected_shape.scale_x = scale_x
                if hasattr(self.selected_shape, 'scale_y'):
                    self.selected_shape.scale_y = scale_y
            
            self.update()
            
            # 通知主窗口保存状态（用于撤销）
            if self.main_window and hasattr(self.main_window, 'save_state'):
                self.main_window.save_state()
    
    def show_surface_fill_dialog(self, surface):
        """显示曲面填充设置对话框"""
        from gui.transform_dialogs import SurfaceFillDialog
        
        dialog = SurfaceFillDialog(surface, self)
        if dialog.exec():
            # 确认应用设置
            settings = dialog.get_settings()
            surface.display_mode = settings['display_mode']
            surface.surface_gradient_start = settings['gradient_start']
            surface.surface_gradient_end = settings['gradient_end']
            surface._cache_valid = False  # 使渲染缓存失效
            self.update()
            
            # 保存状态
            if self.main_window and hasattr(self.main_window, 'save_state'):
                self.main_window.save_state()
    
    def set_ssaa_enabled(self, enabled: bool):
        """设置 SSAA 反走样开关。
        
        参数:
            enabled: True 启用 SSAA，False 禁用
            
        注意：此开关仅影响新绘制的图形，已有图形保持原状
        """
        if self.enable_ssaa == enabled:
            return
        
        self.enable_ssaa = enabled
        self.cache_valid = False
        
        # 触发重绘（已有图形不受影响，新绘制的图形使用新设置）
        self.update()

    # ==================== 光栅化核心 ====================
    def _ensure_framebuffer_size(self):
        """保证帧缓冲尺寸与画布一致。"""
        w, h = self.width(), self.height()
        
        # 检查普通framebuffer
        fbw, fbh = self.framebuffer_normal.size()
        if fbw != w or fbh != h:
            self.framebuffer_normal.resize(w, h, QColor(255, 255, 255, 0))
            self.line_renderer_normal = LineRenderer(self.framebuffer_normal)
            self.cache_valid = False
        
        # 检查SSAA framebuffer
        target_w, target_h = self.framebuffer_ssaa.get_target_size()
        if target_w != w or target_h != h:
            self.framebuffer_ssaa.resize(w, h, QColor(255, 255, 255, 0))
            self.line_renderer_ssaa = LineRenderer(self.framebuffer_ssaa)
            self.cache_valid = False
    
    def resizeEvent(self, event):
        """画布尺寸变化时重建帧缓冲。"""
        super().resizeEvent(event)
        if hasattr(self, 'framebuffer'):
            self._ensure_framebuffer_size()
        self.update()

    def _apply_fill_color_with_opacity(self, shape):
        """应用填充颜色和透明度"""
        fill_color = QColor(shape.fill_color)
        opacity = getattr(shape, 'fill_opacity', 1.0)
        fill_color.setAlphaF(opacity)
        return fill_color
    
    def _should_use_gradient(self, shape):
        """检查是否应该使用渐变填充"""
        return getattr(shape, 'gradient_enabled', False) and getattr(shape, 'fill_enabled', False)
    
    def _get_shadow_offset(self, shape, scale=1):
        """获取阴影偏移量（应用SSAA缩放）"""
        if not getattr(shape, 'shadow_enabled', False):
            return None
        offset_x = int(getattr(shape, 'shadow_offset_x', 3) * scale)
        offset_y = int(getattr(shape, 'shadow_offset_y', 3) * scale)
        shadow_color = QColor(getattr(shape, 'shadow_color', QColor(128, 128, 128)))
        blur = int(getattr(shape, 'shadow_blur', 5) * scale)
        return (offset_x, offset_y, shadow_color, blur)
    
    def _fill_polygon_with_properties(self, shape, scaled_pts, scale, framebuffer):
        """使用图形属性填充多边形（支持透明度、渐变）
        
        参数:
            shape: 图形对象
            scaled_pts: 缩放后的多边形顶点
            scale: SSAA缩放因子
            framebuffer: 目标framebuffer
        """
        if not getattr(shape, 'fill_enabled', False):
            return
        
        # 检查是否使用渐变
        if self._should_use_gradient(shape):
            # 计算边界
            xs = [p.x() for p in scaled_pts]
            ys = [p.y() for p in scaled_pts]
            bounds = (min(xs), min(ys), max(xs), max(ys))
            
            # 创建渐变填充器
            start_color = QColor(getattr(shape, 'gradient_start_color', QColor(255, 255, 255)))
            end_color = QColor(getattr(shape, 'gradient_end_color', QColor(0, 0, 0)))
            gradient_type = getattr(shape, 'gradient_type', '线性渐变')
            
            # 应用透明度到渐变颜色
            opacity = getattr(shape, 'fill_opacity', 1.0)
            start_color.setAlphaF(start_color.alphaF() * opacity)
            end_color.setAlphaF(end_color.alphaF() * opacity)
            
            gradient = GradientFiller(gradient_type, start_color, end_color, bounds)
            fill_with_gradient(framebuffer, scaled_pts, gradient)
        else:
            # 使用纯色填充
            fill_color = self._apply_fill_color_with_opacity(shape)
            fill_polygon_scanline(framebuffer, scaled_pts, fill_color)
    
    def _get_shape_polygon_points(self, shape):
        """获取预定义形状的多边形顶点坐标。
        
        参数:
            shape: Triangle、Pentagon、Hexagon或Star对象
            
        返回:
            QPointF列表，表示多边形的顶点
        """
        import math
        
        if isinstance(shape, Triangle):
            # 三角形：顶部中点、左下、右下
            x1, y1 = shape.start_point.x(), shape.start_point.y()
            x2, y2 = shape.end_point.x(), shape.end_point.y()
            cx = (x1 + x2) / 2
            top = QPointF(cx, min(y1, y2))
            left = QPointF(min(x1, x2), max(y1, y2))
            right = QPointF(max(x1, x2), max(y1, y2))
            return [top, left, right]
            
        elif isinstance(shape, (Pentagon, Hexagon, Star)):
            # 五边形、六边形、五角星：计算正多边形顶点
            x1, y1 = shape.start_point.x(), shape.start_point.y()
            x2, y2 = shape.end_point.x(), shape.end_point.y()
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2
            rx = abs(x2 - x1) / 2
            ry = abs(y2 - y1) / 2
            
            if isinstance(shape, Pentagon):
                n = 5
            elif isinstance(shape, Hexagon):
                n = 6
            elif isinstance(shape, Star):
                n = 10  # 五角星需要10个顶点（5个外顶点+5个内顶点）
            
            points = []
            for i in range(n):
                angle = i * 2 * math.pi / n - math.pi / 2
                if isinstance(shape, Star) and i % 2 == 1:
                    # 五角星的内顶点半径缩小
                    r_factor = 0.4
                else:
                    r_factor = 1.0
                x = cx + rx * r_factor * math.cos(angle)
                y = cy + ry * r_factor * math.sin(angle)
                points.append(QPointF(x, y))
            
            return points
        
        return []
    
    def _rasterize_shapes_to_framebuffer(self, shapes, use_ssaa=False):
        """将指定的图形列表光栅化到帧缓冲。

        参数:
            shapes: 要光栅化的图形列表
            use_ssaa: 是否使用SSAA framebuffer
            
        注意：本阶段先实现基础算法：
        - 直线：使用 LineRenderer (Bresenham/DDA)
        - 圆/椭圆：中点法（支持填充）
        - 其他形状暂时保留原 QPainter 走 fallback（后续逐步替换）
        """
        self._ensure_framebuffer_size()
        
        # 选择对应的framebuffer和line_renderer
        if use_ssaa:
            framebuffer = self.framebuffer_ssaa
            line_renderer = self.line_renderer_ssaa
        else:
            framebuffer = self.framebuffer_normal
            line_renderer = self.line_renderer_normal
        
        # 清空为透明，网格由上层单独绘制或未来加入背景渲染
        framebuffer.clear(QColor(255, 255, 255, 0))

        # 获取SSAA缩放因子
        scale = getattr(framebuffer, 'scale', 1)

        # 将指定的形状渲染到帧缓冲
        for shape in shapes:
            if not getattr(shape, 'visible', True):
                continue
            if self.layer_manager and hasattr(shape, 'layer_id'):
                if not self.layer_manager.get_layer_visibility(shape.layer_id):
                    continue

            # 颜色与线宽
            color = shape.line_color if hasattr(shape, 'line_color') else QColor(0, 0, 0)
            width = int(getattr(shape, 'line_width', 1))
            style = getattr(shape, 'line_style', 'solid')
            style_enum = {
                'solid': LineStyle.SOLID,
                '实线': LineStyle.SOLID,
                'dash': LineStyle.DASH,
                '虚线': LineStyle.DASH,
                'dot': LineStyle.DOT,
                '点线': LineStyle.DOT,
                'dashdot': LineStyle.DASH_DOT,
                '点划线': LineStyle.DASH_DOT,
            }.get(style, LineStyle.SOLID)

            # 简单不考虑画布平移/缩放，因为paintEvent前已应用视觉变换。
            # 帧缓冲以画布坐标渲染（与交互一致）。

            try:
                if isinstance(shape, Line):
                    # 应用旋转/缩放：围绕形状中心
                    pts = [shape.start_point, shape.end_point]
                    if getattr(shape, 'rotation', 0) or getattr(shape, 'scale_x', 1) != 1 or getattr(shape, 'scale_y', 1) != 1:
                        center = get_center_from_bounds(shape.get_bounds())
                        pts = transform_points(pts, center, getattr(shape, 'rotation', 0), getattr(shape, 'scale_x', 1.0), getattr(shape, 'scale_y', 1.0))
                    # 应用SSAA缩放因子
                    x0 = int(round(pts[0].x() * scale))
                    y0 = int(round(pts[0].y() * scale))
                    x1 = int(round(pts[1].x() * scale))
                    y1 = int(round(pts[1].y() * scale))
                    line_renderer.draw_line(
                        x0, y0, x1, y1, color,
                        algorithm=self.line_algorithm,
                        style=style_enum,
                        width=int(width * scale),  # 线宽也要缩放
                    )
                elif isinstance(shape, Circle):
                    # 应用旋转/缩放到圆心和半径
                    center = shape.center
                    radius = shape.radius
                    
                    # 应用变换
                    scale_x = getattr(shape, 'scale_x', 1.0)
                    scale_y = getattr(shape, 'scale_y', 1.0)
                    rotation = getattr(shape, 'rotation', 0)
                    
                    # 如果有缩放或旋转，圆可能变成椭圆
                    if scale_x != 1.0 or scale_y != 1.0 or rotation != 0:
                        # 将圆转为椭圆处理
                        rx = int(round(radius * scale_x * scale))
                        ry = int(round(radius * scale_y * scale))
                        cx = int(round(center.x() * scale))
                        cy = int(round(center.y() * scale))
                        # 注意：旋转的椭圆光栅化比较复杂，暂时忽略旋转
                        if getattr(shape, 'fill_enabled', False):
                            fill_color = self._apply_fill_color_with_opacity(shape)
                            draw_ellipse_midpoint(framebuffer, cx, cy, rx, ry, fill_color, filled=True, width=int(width * scale))
                        draw_ellipse_midpoint(framebuffer, cx, cy, rx, ry, color, filled=False, width=int(width * scale))
                    else:
                        # 无变换，绘制圆
                        cx = int(round(center.x() * scale))
                        cy = int(round(center.y() * scale))
                        r = int(round(radius * scale))
                        if getattr(shape, 'fill_enabled', False):
                            fill_color = self._apply_fill_color_with_opacity(shape)
                            draw_circle_midpoint(framebuffer, cx, cy, r, fill_color, filled=True, width=int(width * scale))
                        draw_circle_midpoint(framebuffer, cx, cy, r, color, filled=False, width=int(width * scale))
                elif isinstance(shape, Ellipse):
                    # 应用旋转/缩放变换
                    scale_x = getattr(shape, 'scale_x', 1.0)
                    scale_y = getattr(shape, 'scale_y', 1.0)
                    rotation = getattr(shape, 'rotation', 0)
                    
                    # 由起止点转为中心和半轴
                    cx_base = (shape.start_point.x() + shape.end_point.x()) / 2
                    cy_base = (shape.start_point.y() + shape.end_point.y()) / 2
                    rx_base = abs(shape.end_point.x() - shape.start_point.x()) / 2
                    ry_base = abs(shape.end_point.y() - shape.start_point.y()) / 2
                    
                    # 应用缩放
                    rx = int(round(rx_base * scale_x * scale))
                    ry = int(round(ry_base * scale_y * scale))
                    cx = int(round(cx_base * scale))
                    cy = int(round(cy_base * scale))
                    
                    # 注意：旋转的椭圆光栅化比较复杂，暂时忽略旋转
                    if getattr(shape, 'fill_enabled', False):
                        fill_color = self._apply_fill_color_with_opacity(shape)
                        draw_ellipse_midpoint(framebuffer, cx, cy, rx, ry, fill_color, filled=True, width=int(width * scale))
                    draw_ellipse_midpoint(framebuffer, cx, cy, rx, ry, color, filled=False, width=int(width * scale))
                elif isinstance(shape, Polygon):
                    # 填充（扫描线）与边描绘
                    pts = shape.points
                    if getattr(shape, 'rotation', 0) or getattr(shape, 'scale_x', 1) != 1 or getattr(shape, 'scale_y', 1) != 1:
                        center = get_center_from_bounds(shape.get_bounds())
                        pts = transform_points(pts, center, getattr(shape, 'rotation', 0), getattr(shape, 'scale_x', 1.0), getattr(shape, 'scale_y', 1.0))
                    # 应用SSAA缩放因子到所有点
                    scaled_pts = [QPointF(p.x() * scale, p.y() * scale) for p in pts]
                    # 使用新的填充函数（支持透明度、渐变）
                    self._fill_polygon_with_properties(shape, scaled_pts, scale, framebuffer)
                    # 逐边走当前线算法描边
                    if len(scaled_pts) >= 2:
                        for i in range(len(scaled_pts)):
                            p0 = scaled_pts[i]
                            p1 = scaled_pts[(i + 1) % len(scaled_pts)]
                            x0 = int(round(p0.x()))
                            y0 = int(round(p0.y()))
                            x1 = int(round(p1.x()))
                            y1 = int(round(p1.y()))
                            line_renderer.draw_line(
                                x0, y0, x1, y1, color,
                                algorithm=self.line_algorithm,
                                style=style_enum,
                                width=int(width * scale),
                            )
                elif isinstance(shape, Rectangle):
                    # 转为四边形顶点
                    x = min(shape.start_point.x(), shape.end_point.x())
                    y = min(shape.start_point.y(), shape.end_point.y())
                    w = abs(shape.end_point.x() - shape.start_point.x())
                    h = abs(shape.end_point.y() - shape.start_point.y())
                    rect_pts = [
                        QPointF(x, y), QPointF(x + w, y),
                        QPointF(x + w, y + h), QPointF(x, y + h)
                    ]
                    
                    # 应用旋转/缩放变换
                    if getattr(shape, 'rotation', 0) or getattr(shape, 'scale_x', 1) != 1 or getattr(shape, 'scale_y', 1) != 1:
                        center = get_center_from_bounds(shape.get_bounds())
                        rect_pts = transform_points(rect_pts, center, getattr(shape, 'rotation', 0), getattr(shape, 'scale_x', 1.0), getattr(shape, 'scale_y', 1.0))
                    
                    # 应用SSAA缩放因子
                    scaled_pts = [QPointF(p.x() * scale, p.y() * scale) for p in rect_pts]
                    
                    # 使用新的填充函数（支持透明度、渐变）
                    self._fill_polygon_with_properties(shape, scaled_pts, scale, framebuffer)
                    # 边描绘
                    for i in range(4):
                        p0 = scaled_pts[i]
                        p1 = scaled_pts[(i + 1) % 4]
                        line_renderer.draw_line(
                            int(round(p0.x())), int(round(p0.y())),
                            int(round(p1.x())), int(round(p1.y())),
                            color,
                            algorithm=self.line_algorithm,
                            style=style_enum,
                            width=int(width * scale),
                        )
                elif isinstance(shape, Curve):
                    # 将简化后的路径点作为折线
                    curve_pts = [QPointF(p[0], p[1]) for p in sample_polyline(shape.points if shape.points else shape.raw_points)]
                    
                    # 应用旋转/缩放变换
                    if getattr(shape, 'rotation', 0) or getattr(shape, 'scale_x', 1) != 1 or getattr(shape, 'scale_y', 1) != 1:
                        center = get_center_from_bounds(shape.get_bounds())
                        curve_pts = transform_points(curve_pts, center, getattr(shape, 'rotation', 0), getattr(shape, 'scale_x', 1.0), getattr(shape, 'scale_y', 1.0))
                    
                    # 应用SSAA缩放因子并逐段绘制
                    for i in range(len(curve_pts) - 1):
                        x0 = int(curve_pts[i].x() * scale)
                        y0 = int(curve_pts[i].y() * scale)
                        x1 = int(curve_pts[i + 1].x() * scale)
                        y1 = int(curve_pts[i + 1].y() * scale)
                        line_renderer.draw_line(
                            x0, y0, x1, y1, color,
                            algorithm=self.line_algorithm,
                            style=style_enum,
                            width=int(width * scale),
                        )
                elif isinstance(shape, BezierCurve):
                    # 采样贝塞尔曲线
                    bezier_pts = [QPointF(p[0], p[1]) for p in sample_bezier4(shape.points, segments=64)]
                    
                    # 应用旋转/缩放变换
                    if getattr(shape, 'rotation', 0) or getattr(shape, 'scale_x', 1) != 1 or getattr(shape, 'scale_y', 1) != 1:
                        center = get_center_from_bounds(shape.get_bounds())
                        bezier_pts = transform_points(bezier_pts, center, getattr(shape, 'rotation', 0), getattr(shape, 'scale_x', 1.0), getattr(shape, 'scale_y', 1.0))
                    
                    # 应用SSAA缩放因子并逐段绘制
                    for i in range(len(bezier_pts) - 1):
                        x0 = int(bezier_pts[i].x() * scale)
                        y0 = int(bezier_pts[i].y() * scale)
                        x1 = int(bezier_pts[i + 1].x() * scale)
                        y1 = int(bezier_pts[i + 1].y() * scale)
                        line_renderer.draw_line(
                            x0, y0, x1, y1, color,
                            algorithm=self.line_algorithm,
                            style=style_enum,
                            width=int(width * scale),
                        )
                elif isinstance(shape, (Triangle, Pentagon, Hexagon, Star)):
                    # 将这些预定义形状转换为多边形进行光栅化
                    polygon_points = self._get_shape_polygon_points(shape)
                    if polygon_points:
                        # 应用旋转/缩放变换
                        if getattr(shape, 'rotation', 0) or getattr(shape, 'scale_x', 1) != 1 or getattr(shape, 'scale_y', 1) != 1:
                            center = get_center_from_bounds(shape.get_bounds())
                            polygon_points = transform_points(polygon_points, center, getattr(shape, 'rotation', 0), getattr(shape, 'scale_x', 1.0), getattr(shape, 'scale_y', 1.0))
                        
                        # 应用SSAA缩放因子
                        scaled_pts = [QPointF(p.x() * scale, p.y() * scale) for p in polygon_points]
                        # 使用新的填充函数（支持透明度、渐变）
                        self._fill_polygon_with_properties(shape, scaled_pts, scale, framebuffer)
                        # 边描绘
                        if len(scaled_pts) >= 2:
                            for i in range(len(scaled_pts)):
                                p0 = scaled_pts[i]
                                p1 = scaled_pts[(i + 1) % len(scaled_pts)]
                                x0 = int(round(p0.x()))
                                y0 = int(round(p0.y()))
                                x1 = int(round(p1.x()))
                                y1 = int(round(p1.y()))
                                line_renderer.draw_line(
                                    x0, y0, x1, y1, color,
                                    algorithm=self.line_algorithm,
                                    style=style_enum,
                                    width=int(width * scale),
                                )
                elif isinstance(shape, RoundedRectangle):
                    # 圆角矩形暂时用传统方式绘制（圆角需要特殊处理）
                    p = QPainter(framebuffer.image)
                    shape.draw(p)
                    p.end()
                else:
                    # 其他未实现的图形：使用QPainter直接画到framebuffer上
                    p = QPainter(framebuffer.image)
                    # 为了和帧缓冲坐标一致，这里不应用画布平移/缩放，仅按像素绘制
                    shape.draw(p)
                    p.end()
            except Exception as e:
                print(f"Rasterize error: {e}")
    
    def handle_right_click(self, pos, event):
        """处理右键点击事件"""
        # 查找点击位置的图形
        clicked_shape = None
        for shape in reversed(self.shapes_list):  # 从上层开始查找
            # 应用逆变换来正确检测旋转/缩放后的图形
            transformed_pos = shape.inverse_transform_point(pos) if hasattr(shape, 'inverse_transform_point') else pos
            if shape.is_hit(transformed_pos):
                clicked_shape = shape
                break
        
        # 如果点击了图形，选中它
        if clicked_shape:
            self.select_shape(clicked_shape)
        
        # 显示右键菜单
        self.show_context_menu(event.globalPosition().toPoint(), clicked_shape)
    
    def show_context_menu(self, global_pos, target_shape):
        """显示右键菜单"""
        menu = QMenu(self)
        
        if target_shape:
            # 图形相关操作
            delete_action = menu.addAction("删除图形")
            delete_action.triggered.connect(lambda: self.delete_shape(target_shape))
            
            menu.addSeparator()
            
            # 颜色子菜单
            color_menu = menu.addMenu("更改颜色")
            
            line_color_action = color_menu.addAction("线条颜色...")
            line_color_action.triggered.connect(lambda: self.change_shape_line_color(target_shape))
            
            fill_color_action = color_menu.addAction("填充颜色...")
            fill_color_action.triggered.connect(lambda: self.change_shape_fill_color(target_shape))
            
            menu.addSeparator()
            
            # 变换操作
            rotate_action = menu.addAction("旋转...")
            rotate_action.triggered.connect(self.show_rotate_dialog)
            
            scale_action = menu.addAction("缩放...")
            scale_action.triggered.connect(self.show_scale_dialog)
            
            # 检查是否是参数曲面，添加专属菜单
            is_parametric_surface = False
            try:
                from core.parametric_surfaces_new import BicubicBezierSurface, TriangularBezierSurface
                if isinstance(target_shape, (BicubicBezierSurface, TriangularBezierSurface)):
                    is_parametric_surface = True
            except ImportError:
                pass
            
            if is_parametric_surface:
                menu.addSeparator()
                
                # 坐标轴显示切换
                axes_action = menu.addAction("显示坐标轴" if not target_shape.show_axes else "隐藏坐标轴")
                axes_action.triggered.connect(lambda: self.toggle_surface_axes(target_shape))
                
                # 3D旋转控制（滑动条）
                rotation_action = menu.addAction("3D旋转控制...")
                rotation_action.triggered.connect(lambda: self.show_3d_rotation_dialog(target_shape))
                
                # 曲面填充
                surface_fill_action = menu.addAction("曲面填充...")
                surface_fill_action.triggered.connect(lambda: self.show_surface_fill_dialog(target_shape))
            
            menu.addSeparator()
        
        # 画布操作
        clear_action = menu.addAction("清空画布")
        clear_action.triggered.connect(self.clear_canvas)
        
        # 显示菜单
        menu.exec(global_pos)
    
    def delete_shape(self, shape):
        """删除指定图形"""
        if shape in self.shapes_list:
            self.shapes_list.remove(shape)
            if self.selected_shape == shape:
                self.deselect_shape()
            self.update()
    
    def change_shape_line_color(self, shape):
        """更改图形线条颜色"""
        color = QColorDialog.getColor(shape.line_color, self, "选择线条颜色")
        if color.isValid():
            shape.line_color = color
    
    def toggle_surface_axes(self, surface):
        """切换参数曲面的坐标轴显示"""
        surface.show_axes = not surface.show_axes
        self.update()
    
    def show_3d_rotation_dialog(self, surface):
        """显示3D旋转控制对话框（带滑动条）"""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QSlider, QPushButton, QGroupBox
        
        dialog = QDialog(self)
        dialog.setWindowTitle("3D旋转控制")
        dialog.setMinimumWidth(400)
        
        layout = QVBoxLayout(dialog)
        
        # 保存初始值以便取消时恢复
        initial_x = surface.rotation_x
        initial_y = surface.rotation_y
        initial_z = surface.rotation_z
        
        # 创建滑动条组
        def create_slider_group(label_text, initial_value, color):
            group = QGroupBox(label_text)
            group_layout = QHBoxLayout(group)
            
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(-180, 180)
            slider.setValue(int(initial_value))
            slider.setTickPosition(QSlider.TickPosition.TicksBelow)
            slider.setTickInterval(30)
            
            value_label = QLabel(f"{int(initial_value)}°")
            value_label.setMinimumWidth(50)
            value_label.setStyleSheet(f"color: {color}; font-weight: bold;")
            
            group_layout.addWidget(slider)
            group_layout.addWidget(value_label)
            
            return group, slider, value_label
        
        # X轴旋转（红色）
        x_group, x_slider, x_label = create_slider_group("绕 X 轴旋转（俯仰）", surface.rotation_x, "#ff3333")
        layout.addWidget(x_group)
        
        # Y轴旋转（绿色）
        y_group, y_slider, y_label = create_slider_group("绕 Y 轴旋转（偏航）", surface.rotation_y, "#00aa00")
        layout.addWidget(y_group)
        
        # Z轴旋转（蓝色）
        z_group, z_slider, z_label = create_slider_group("绕 Z 轴旋转（滚转）", surface.rotation_z, "#3333ff")
        layout.addWidget(z_group)
        
        # 实时更新函数
        def update_rotation():
            surface.rotation_x = x_slider.value()
            surface.rotation_y = y_slider.value()
            surface.rotation_z = z_slider.value()
            
            x_label.setText(f"{x_slider.value()}°")
            y_label.setText(f"{y_slider.value()}°")
            z_label.setText(f"{z_slider.value()}°")
            
            if hasattr(surface, '_generate_surface'):
                surface._generate_surface()
            self.update()
        
        x_slider.valueChanged.connect(update_rotation)
        y_slider.valueChanged.connect(update_rotation)
        z_slider.valueChanged.connect(update_rotation)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        
        reset_btn = QPushButton("重置为0")
        reset_btn.clicked.connect(lambda: (x_slider.setValue(0), y_slider.setValue(0), z_slider.setValue(0)))
        button_layout.addWidget(reset_btn)
        
        button_layout.addStretch()
        
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(dialog.accept)
        button_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("取消")
        def on_cancel():
            # 恢复初始值
            surface.rotation_x = initial_x
            surface.rotation_y = initial_y
            surface.rotation_z = initial_z
            if hasattr(surface, '_generate_surface'):
                surface._generate_surface()
            self.update()
            dialog.reject()
        cancel_btn.clicked.connect(on_cancel)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        
        # 显示对话框
        if dialog.exec() == QDialog.DialogCode.Accepted:
            # 保存状态到撤销栈
            if self.main_window and hasattr(self.main_window, 'save_state'):
                self.main_window.save_state()
    
    def draw_grid(self, painter):
        """绘制网格"""
        # 设置网格画笔
        grid_pen = QPen(self.grid_color)
        grid_pen.setWidth(1)
        grid_pen.setStyle(Qt.PenStyle.SolidLine)
        painter.setPen(grid_pen)
        
        # 获取画布尺寸
        width = self.width()
        height = self.height()
        
        # 绘制垂直线
        x = 0
        while x <= width:
            painter.drawLine(x, 0, x, height)
            x += self.grid_size
        
        # 绘制水平线
        y = 0
        while y <= height:
            painter.drawLine(0, y, width, y)
            y += self.grid_size
    
    def toggle_grid(self):
        """切换网格显示状态"""
        self.grid_enabled = not self.grid_enabled
        self.update()
        return self.grid_enabled
    
    def set_grid_enabled(self, enabled):
        """设置网格显示状态"""
        self.grid_enabled = enabled
        self.update()
    
    def set_grid_size(self, size):
        """设置网格大小"""
        self.grid_size = max(5, min(100, size))  # 限制在5-100像素之间
        if self.grid_enabled:
            self.update()
    
    def set_grid_color(self, color):
        """设置网格颜色"""
        self.grid_color = QColor(color)
        if self.grid_enabled:
            self.update()
            self.update()
    
    def screen_to_canvas(self, screen_point):
        """将屏幕坐标转换为画布坐标"""
        # 先减去平移偏移，再除以缩放因子
        canvas_x = (screen_point.x() - self.pan_offset.x()) / self.zoom_factor
        canvas_y = (screen_point.y() - self.pan_offset.y()) / self.zoom_factor
        return QPointF(canvas_x, canvas_y)
    
    def canvas_to_screen(self, canvas_point):
        """将画布坐标转换为屏幕坐标"""
        # 先乘以缩放因子，再加上平移偏移
        screen_x = canvas_point.x() * self.zoom_factor + self.pan_offset.x()
        screen_y = canvas_point.y() * self.zoom_factor + self.pan_offset.y()
        return QPointF(screen_x, screen_y)

    def change_shape_fill_color(self, shape):
        """更改图形填充颜色"""
        color = QColorDialog.getColor(shape.fill_color, self, "选择填充颜色")
        if color.isValid():
            shape.fill_color = color
            shape.fill_enabled = True  # 启用填充
            self.update()