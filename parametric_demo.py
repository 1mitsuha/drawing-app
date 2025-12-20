"""
参数曲线与曲面演示程序
第三次作业：曲线与曲面生成算法的实现
"""

import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QDockWidget, QTextEdit, QLabel,
                             QPushButton, QGroupBox)
from PyQt6.QtCore import Qt, QPointF
from PyQt6.QtGui import QColor, QPainter, QPen

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.parametric_curves import ParametricBezierCurve, BSplineCurve
from core.parametric_surfaces import BezierSurface, Point3D
from gui.parametric_toolbar import ParametricToolBar


class ParametricCanvas(QWidget):
    """参数曲线与曲面画布"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(800, 600)
        self.setStyleSheet("background-color: white;")
        self.setMouseTracking(True)
        
        # 图形列表
        self.shapes = []
        self.current_shape = None
        self.current_mode = None
        
        # 拖拽状态
        self.dragging_point = False
        self.dragging_shape_index = -1
        self.dragging_control_point = (-1, -1)  # (shape_index, point_index) 或 (shape_index, (i, j))
        
        # 当前绘制属性
        self.current_line_color = QColor("#000000")
        self.current_fill_color = QColor("#4CAF50")
        self.current_line_width = 2
        
    def set_mode(self, mode):
        """设置绘制模式"""
        self.current_mode = mode
        self.current_shape = None
        
    def paintEvent(self, event):
        """绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 绘制所有图形
        for shape in self.shapes:
            shape.draw(painter)
        
        # 绘制当前正在创建的图形
        if self.current_shape:
            self.current_shape.draw(painter)
    
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() != Qt.MouseButton.LeftButton:
            return
        
        pos = event.position()
        
        # 检查是否点击了控制点
        for i, shape in enumerate(self.shapes):
            if isinstance(shape, ParametricBezierCurve) or isinstance(shape, BSplineCurve):
                point_index = shape.hit_control_point(pos)
                if point_index >= 0:
                    self.dragging_point = True
                    self.dragging_shape_index = i
                    self.dragging_control_point = (i, point_index)
                    shape.dragging_point_index = point_index
                    self.update()
                    return
            elif isinstance(shape, BezierSurface):
                point_index = shape.hit_control_point(pos)
                if point_index != (-1, -1):
                    self.dragging_point = True
                    self.dragging_shape_index = i
                    self.dragging_control_point = (i, point_index)
                    shape.dragging_point_index = point_index
                    self.update()
                    return
        
        # 如果是绘制模式，添加控制点
        if self.current_mode and self.current_mode.startswith("draw_"):
            if "bezier_de" in self.current_mode or "bezier_bern" in self.current_mode:
                # Bézier曲线绘制
                if self.current_shape is None:
                    algorithm = "de_casteljau" if "de" in self.current_mode else "bernstein"
                    self.current_shape = ParametricBezierCurve([], algorithm)
                    self.current_shape.line_color = self.current_line_color
                    self.current_shape.line_width = self.current_line_width
                
                self.current_shape.add_control_point(pos)
                self.update()
                
            elif "bspline" in self.current_mode:
                # B样条曲线绘制
                if self.current_shape is None:
                    self.current_shape = BSplineCurve([], degree=3)
                    self.current_shape.line_color = self.current_line_color
                    self.current_shape.line_width = self.current_line_width
                
                self.current_shape.add_control_point(pos)
                self.update()
                
            elif "bezier_surface" in self.current_mode:
                # Bézier曲面绘制（直接创建）
                if self.current_shape is None:
                    # 创建一个居中的曲面
                    center_x = pos.x()
                    center_y = pos.y()
                    
                    grid = []
                    for i in range(4):
                        row = []
                        for j in range(4):
                            import math
                            x = center_x + (i - 1.5) * 80
                            y = center_y + (j - 1.5) * 80
                            z = 30 * math.sin(i * 0.5) * math.cos(j * 0.5)
                            row.append(Point3D(x, y, z))
                        grid.append(row)
                    
                    self.current_shape = BezierSurface(grid)
                    self.current_shape.line_color = self.current_line_color
                    self.current_shape.fill_color = self.current_fill_color
                    self.current_shape.fill_enabled = True
                    self.shapes.append(self.current_shape)
                    self.current_shape = None
                    self.update()
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        pos = event.position()
        
        if self.dragging_point and self.dragging_shape_index >= 0:
            shape = self.shapes[self.dragging_shape_index]
            shape_idx, point_idx = self.dragging_control_point
            
            if isinstance(shape, ParametricBezierCurve) or isinstance(shape, BSplineCurve):
                shape.update_control_point(point_idx, pos)
            elif isinstance(shape, BezierSurface):
                i, j = point_idx
                # 更新曲面控制点（只更新x, y，保持z不变）
                old_point = shape.control_grid[i][j]
                new_point = Point3D(pos.x(), pos.y(), old_point.z)
                shape.update_control_point(i, j, new_point)
            
            self.update()
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if event.button() == Qt.MouseButton.LeftButton:
            if self.dragging_point:
                shape = self.shapes[self.dragging_shape_index]
                if isinstance(shape, ParametricBezierCurve) or isinstance(shape, BSplineCurve):
                    shape.dragging_point_index = -1
                elif isinstance(shape, BezierSurface):
                    shape.dragging_point_index = (-1, -1)
                
                self.dragging_point = False
                self.dragging_shape_index = -1
                self.dragging_control_point = (-1, -1)
                self.update()
    
    def keyPressEvent(self, event):
        """键盘按下事件"""
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            # 按回车完成当前图形
            if self.current_shape:
                self.shapes.append(self.current_shape)
                self.current_shape = None
                self.update()
        elif event.key() == Qt.Key.Key_Escape:
            # 按ESC取消当前图形
            self.current_shape = None
            self.update()
    
    def clear_canvas(self):
        """清空画布"""
        self.shapes = []
        self.current_shape = None
        self.update()
    
    def set_surface_display_mode(self, mode):
        """设置曲面显示模式"""
        for shape in self.shapes:
            if isinstance(shape, BezierSurface):
                shape.display_mode = mode
        self.update()
    
    def set_surface_color_mode(self, mode):
        """设置曲面颜色模式"""
        for shape in self.shapes:
            if isinstance(shape, BezierSurface):
                shape.color_mode = mode
        self.update()
    
    def rotate_surfaces(self, axis, angle):
        """旋转曲面"""
        for shape in self.shapes:
            if isinstance(shape, BezierSurface):
                if axis == "x":
                    shape.rotation_x = angle
                elif axis == "y":
                    shape.rotation_y = angle
                elif axis == "z":
                    shape.rotation_z = angle
                shape._generate_surface()
        self.update()


class ParametricDemoWindow(QMainWindow):
    """参数曲线与曲面演示窗口"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("参数曲线与曲面演示 - 第三次作业")
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建中心画布
        self.canvas = ParametricCanvas(self)
        self.setCentralWidget(self.canvas)
        
        # 创建工具栏
        self.setup_toolbar()
        
        # 创建说明面板
        self.setup_info_panel()
        
        # 创建状态栏
        self.statusBar().showMessage("就绪")
    
    def setup_toolbar(self):
        """设置工具栏"""
        self.parametric_toolbar = ParametricToolBar(self)
        self.addToolBar(Qt.ToolBarArea.LeftToolBarArea, self.parametric_toolbar)
        
        # 连接信号
        self.parametric_toolbar.tool_changed.connect(self.on_tool_changed)
        self.parametric_toolbar.surface_mode_changed.connect(
            self.canvas.set_surface_display_mode)
        self.parametric_toolbar.surface_color_mode_changed.connect(
            self.canvas.set_surface_color_mode)
        self.parametric_toolbar.rotation_changed.connect(
            self.canvas.rotate_surfaces)
    
    def setup_info_panel(self):
        """设置说明面板"""
        dock = QDockWidget("使用说明", self)
        dock.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea)
        
        # 创建说明文本
        info_widget = QWidget()
        info_layout = QVBoxLayout(info_widget)
        
        # 功能说明
        features_group = QGroupBox("功能特性")
        features_layout = QVBoxLayout()
        features_text = QTextEdit()
        features_text.setReadOnly(True)
        features_text.setMaximumHeight(250)
        features_text.setHtml("""
        <h3>已实现功能：</h3>
        <ul>
            <li><b>Bézier曲线</b> - de Casteljau算法</li>
            <li><b>Bézier曲线</b> - Bernstein基函数</li>
            <li><b>B样条曲线</b> - Cox-de Boor算法</li>
            <li><b>Bézier曲面</b> - 张量积原理（4×4控制点）</li>
            <li><b>控制点拖拽</b> - 实时变形</li>
            <li><b>3D旋转</b> - 绕X、Y、Z轴旋转</li>
            <li><b>多种显示模式</b> - 网格线/填充/混合</li>
            <li><b>颜色渐变</b> - 纯色/渐变/高度映射</li>
        </ul>
        """)
        features_layout.addWidget(features_text)
        features_group.setLayout(features_layout)
        info_layout.addWidget(features_group)
        
        # 操作说明
        usage_group = QGroupBox("操作说明")
        usage_layout = QVBoxLayout()
        usage_text = QTextEdit()
        usage_text.setReadOnly(True)
        usage_text.setMaximumHeight(300)
        usage_text.setHtml("""
        <h3>绘制曲线：</h3>
        <ol>
            <li>选择曲线类型（左侧工具栏）</li>
            <li>在画布上点击添加控制点</li>
            <li>按<b>回车键</b>完成绘制</li>
            <li>按<b>ESC键</b>取消绘制</li>
        </ol>
        
        <h3>绘制曲面：</h3>
        <ol>
            <li>选择"Bézier曲面"</li>
            <li>在画布上点击创建曲面</li>
            <li>使用滑块调整3D旋转</li>
        </ol>
        
        <h3>编辑控制点：</h3>
        <ul>
            <li><b>拖拽控制点</b> - 实时调整形状</li>
            <li>曲线：蓝色/粉色圆点</li>
            <li>曲面：红色圆点（网格节点）</li>
        </ul>
        
        <h3>快捷操作：</h3>
        <ul>
            <li><b>回车</b> - 完成绘制</li>
            <li><b>ESC</b> - 取消绘制</li>
        </ul>
        """)
        usage_layout.addWidget(usage_text)
        usage_group.setLayout(usage_layout)
        info_layout.addWidget(usage_group)
        
        # 清空按钮
        clear_btn = QPushButton("清空画布")
        clear_btn.clicked.connect(self.canvas.clear_canvas)
        info_layout.addWidget(clear_btn)
        
        info_layout.addStretch()
        
        dock.setWidget(info_widget)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
    
    def on_tool_changed(self, mode):
        """工具改变"""
        self.canvas.set_mode(mode)
        
        # 更新状态栏
        mode_names = {
            "draw_parametric_bezier_de": "Bézier曲线 (de Casteljau算法)",
            "draw_parametric_bezier_bern": "Bézier曲线 (Bernstein基函数)",
            "draw_bspline": "B样条曲线 (Cox-de Boor算法)",
            "draw_bezier_surface": "Bézier曲面 (张量积)"
        }
        
        name = mode_names.get(mode, mode)
        self.statusBar().showMessage(f"当前工具: {name}")


def main():
    """主函数"""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = ParametricDemoWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
