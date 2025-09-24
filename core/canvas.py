"""
画布类实现
负责图形的绘制、交互和管理
"""

from PyQt6.QtWidgets import QWidget, QMenu, QColorDialog
from PyQt6.QtCore import Qt, QPointF, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush
from core.shapes import Line, Rectangle, Circle, Polygon, create_shape_from_dict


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
        self.drag_start_pos = QPointF() # 拖动开始位置
        
        # 当前绘制属性
        self.current_line_color = QColor("#000000")
        self.current_fill_color = QColor("#ffffff")
        self.current_line_width = 2
        self.current_line_style = "solid"
        self.current_fill_enabled = False
        
        # 图层管理
        self.layer_manager = None
        
        # 启用鼠标跟踪
        self.setMouseTracking(True)
    
    def set_layer_manager(self, layer_manager):
        """设置图层管理器"""
        self.layer_manager = layer_manager
    
    def set_drawing_mode(self, mode):
        """设置绘制模式"""
        self.current_mode = mode
        self.finish_current_drawing()
        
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
        
    def paintEvent(self, event):
        """绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 绘制所有图形
        for shape in self.shapes_list:
            # 检查图形本身是否可见，以及其所在图层是否可见
            shape_visible = shape.visible
            layer_visible = True
            if self.layer_manager and hasattr(shape, 'layer_id'):
                layer_visible = self.layer_manager.get_layer_visibility(shape.layer_id)
            
            if shape_visible and layer_visible:
                shape.draw(painter)
                
        # 绘制当前正在绘制的图形
        if self.current_shape:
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
                
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        pos = QPointF(event.position())
        self.last_mouse_pos = pos
        self.drag_start_pos = pos
        
        if event.button() == Qt.MouseButton.LeftButton:
            if self.current_mode == "select":
                self.handle_select_mode(pos)
            elif self.current_mode == "draw_polygon":
                self.handle_polygon_drawing(pos)
            else:
                self.start_drawing(pos)
                
        elif event.button() == Qt.MouseButton.RightButton:
            if self.current_mode == "draw_polygon" and self.drawing_polygon:
                self.finish_polygon()
            else:
                self.handle_right_click(pos, event)
                
        self.canvas_clicked.emit(pos)
        
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        pos = QPointF(event.position())
        self.last_mouse_pos = pos
        
        if self.drawing and self.current_shape:
            # 更新正在绘制的图形
            self.current_shape.update_points(pos)
            self.update()
        elif self.resizing and self.selected_shape and self.resize_handle:
            # 缩放选中的图形
            self.resize_shape(pos)
            self.update()
        elif self.dragging and self.selected_shape:
            # 拖动选中的图形
            dx = pos.x() - self.drag_start_pos.x()
            dy = pos.y() - self.drag_start_pos.y()
            self.selected_shape.move(dx, dy)
            self.drag_start_pos = pos
            self.update()
        elif self.drawing_polygon:
            # 多边形绘制时的鼠标跟踪
            self.update()
            
        # 更新鼠标光标
        self.update_cursor(pos)
    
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
        if event.button() == Qt.MouseButton.LeftButton:
            if self.drawing and self.current_shape:
                self.finish_drawing()
            elif self.dragging:
                self.dragging = False
            elif self.resizing:
                self.resizing = False
                self.resize_handle = None
                
    def handle_select_mode(self, pos):
        """处理选择模式"""
        # 如果有选中的图形，先检查是否点击了缩放控制点
        if self.selected_shape:
            handle = self.get_resize_handle_at_pos(pos)
            if handle:
                self.resizing = True
                self.resize_handle = handle
                return
                
        # 查找被点击的图形（从上到下）
        clicked_shape = None
        for shape in reversed(self.shapes_list):
            if shape.is_hit(pos):
                clicked_shape = shape
                break
                
        if clicked_shape:
            # 选中图形
            self.select_shape(clicked_shape)
            self.dragging = True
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
            
    def update_cursor(self, pos):
        """更新鼠标光标"""
        if self.current_mode == "select" and self.selected_shape:
            handle = self.get_resize_handle_at_pos(pos)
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
        if not self.drawing_polygon:
            # 开始绘制多边形
            self.drawing_polygon = True
            self.polygon_points = [pos]
        else:
            # 添加新点
            self.polygon_points.append(pos)
            
        self.update()
        
    def start_drawing(self, pos):
        """开始绘制图形"""
        self.drawing = True
        
        if self.current_mode == "draw_line":
            self.current_shape = Line(pos.x(), pos.y(), pos.x(), pos.y())
        elif self.current_mode == "draw_rectangle":
            self.current_shape = Rectangle(pos.x(), pos.y(), pos.x(), pos.y())
        elif self.current_mode == "draw_circle":
            self.current_shape = Circle(pos.x(), pos.y(), 0)
            
        if self.current_shape:
            self.apply_properties_to_shape(self.current_shape)
            
    def finish_drawing(self):
        """完成图形绘制"""
        if self.current_shape:
            self.shapes_list.append(self.current_shape)
            self.current_shape = None
            
            # 通知主窗口保存状态（用于撤销重做）
            if hasattr(self.parent(), 'save_state'):
                self.parent().save_state()
            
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
            # 通知主窗口保存状态（用于撤销重做）
            if hasattr(self.parent(), 'save_state'):
                self.parent().save_state()
                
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
    
    def handle_right_click(self, pos, event):
        """处理右键点击事件"""
        # 查找点击位置的图形
        clicked_shape = None
        for shape in reversed(self.shapes_list):  # 从上层开始查找
            if shape.is_hit(pos):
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
            self.update()
    
    def change_shape_fill_color(self, shape):
        """更改图形填充颜色"""
        color = QColorDialog.getColor(shape.fill_color, self, "选择填充颜色")
        if color.isValid():
            shape.fill_color = color
            shape.fill_enabled = True  # 启用填充
            self.update()