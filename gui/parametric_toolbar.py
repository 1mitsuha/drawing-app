"""
参数曲线与曲面工具栏
用于第三次作业的新功能
"""

from PyQt6.QtWidgets import (QToolBar, QPushButton, QButtonGroup, QLabel, 
                             QComboBox, QSpinBox, QWidget, QHBoxLayout,
                             QGroupBox, QVBoxLayout, QSlider)
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QColor
from .icons import get_toolbar_icon


class ParametricToolBar(QToolBar):
    """参数曲线与曲面工具栏"""
    
    # 信号定义
    tool_changed = pyqtSignal(str)           # 工具改变
    algorithm_changed = pyqtSignal(str)      # 算法改变
    surface_mode_changed = pyqtSignal(str)   # 曲面显示模式改变
    surface_color_mode_changed = pyqtSignal(str)  # 曲面颜色模式改变
    rotation_changed = pyqtSignal(str, float)  # 旋转改变 (axis, angle)
    
    def __init__(self, parent=None):
        super().__init__("参数曲线与曲面", parent)
        self.setMovable(False)
        self.setup_tools()
        
    def setup_tools(self):
        """设置工具"""
        # 创建主容器
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # ========== 曲线工具组 ==========
        curve_group = QGroupBox("参数曲线")
        curve_layout = QHBoxLayout()
        
        # 工具按钮组
        self.tool_group = QButtonGroup(self)
        self.tool_group.setExclusive(True)
        
        # Bézier曲线 (de Casteljau)
        self.bezier_de_btn = QPushButton("Bézier\n(deCasteljau)")
        self.bezier_de_btn.setCheckable(True)
        self.bezier_de_btn.setToolTip("使用de Casteljau算法的Bézier曲线")
        self.bezier_de_btn.mode = "draw_parametric_bezier_de"
        self.tool_group.addButton(self.bezier_de_btn, 1)
        curve_layout.addWidget(self.bezier_de_btn)
        
        # Bézier曲线 (Bernstein)
        self.bezier_bern_btn = QPushButton("Bézier\n(Bernstein)")
        self.bezier_bern_btn.setCheckable(True)
        self.bezier_bern_btn.setToolTip("使用Bernstein基函数的Bézier曲线")
        self.bezier_bern_btn.mode = "draw_parametric_bezier_bern"
        self.tool_group.addButton(self.bezier_bern_btn, 2)
        curve_layout.addWidget(self.bezier_bern_btn)
        
        # B样条曲线
        self.bspline_btn = QPushButton("B样条\n(Cox-deBoor)")
        self.bspline_btn.setCheckable(True)
        self.bspline_btn.setToolTip("使用Cox-de Boor算法的B样条曲线")
        self.bspline_btn.mode = "draw_bspline"
        self.tool_group.addButton(self.bspline_btn, 3)
        curve_layout.addWidget(self.bspline_btn)
        
        curve_group.setLayout(curve_layout)
        layout.addWidget(curve_group)
        
        # ========== 曲面工具组 ==========
        surface_group = QGroupBox("参数曲面")
        surface_layout = QVBoxLayout()
        
        # 曲面工具按钮
        surface_btn_layout = QHBoxLayout()
        self.bezier_surface_btn = QPushButton("Bézier曲面\n(张量积)")
        self.bezier_surface_btn.setCheckable(True)
        self.bezier_surface_btn.setToolTip("双三次Bézier曲面（4x4控制点）")
        self.bezier_surface_btn.mode = "draw_bezier_surface"
        self.tool_group.addButton(self.bezier_surface_btn, 4)
        surface_btn_layout.addWidget(self.bezier_surface_btn)
        surface_layout.addLayout(surface_btn_layout)
        
        # 曲面显示模式
        display_layout = QHBoxLayout()
        display_layout.addWidget(QLabel("显示模式:"))
        self.display_mode_combo = QComboBox()
        self.display_mode_combo.addItems(["网格线", "填充", "网格+填充"])
        self.display_mode_combo.currentTextChanged.connect(self._on_display_mode_changed)
        display_layout.addWidget(self.display_mode_combo)
        surface_layout.addLayout(display_layout)
        
        # 颜色模式
        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("颜色模式:"))
        self.color_mode_combo = QComboBox()
        self.color_mode_combo.addItems(["纯色", "渐变", "高度渐变"])
        self.color_mode_combo.currentTextChanged.connect(self._on_color_mode_changed)
        color_layout.addWidget(self.color_mode_combo)
        surface_layout.addLayout(color_layout)
        
        surface_group.setLayout(surface_layout)
        layout.addWidget(surface_group)
        
        # ========== 变换控制组 ==========
        transform_group = QGroupBox("3D变换")
        transform_layout = QVBoxLayout()
        
        # X轴旋转
        x_rot_layout = QHBoxLayout()
        x_rot_layout.addWidget(QLabel("X轴旋转:"))
        self.x_rotation_slider = QSlider(Qt.Orientation.Horizontal)
        self.x_rotation_slider.setRange(-180, 180)
        self.x_rotation_slider.setValue(0)
        self.x_rotation_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.x_rotation_slider.setTickInterval(30)
        self.x_rotation_slider.valueChanged.connect(
            lambda v: self.rotation_changed.emit("x", v))
        x_rot_layout.addWidget(self.x_rotation_slider)
        self.x_rotation_label = QLabel("0°")
        self.x_rotation_slider.valueChanged.connect(
            lambda v: self.x_rotation_label.setText(f"{v}°"))
        x_rot_layout.addWidget(self.x_rotation_label)
        transform_layout.addLayout(x_rot_layout)
        
        # Y轴旋转
        y_rot_layout = QHBoxLayout()
        y_rot_layout.addWidget(QLabel("Y轴旋转:"))
        self.y_rotation_slider = QSlider(Qt.Orientation.Horizontal)
        self.y_rotation_slider.setRange(-180, 180)
        self.y_rotation_slider.setValue(0)
        self.y_rotation_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.y_rotation_slider.setTickInterval(30)
        self.y_rotation_slider.valueChanged.connect(
            lambda v: self.rotation_changed.emit("y", v))
        y_rot_layout.addWidget(self.y_rotation_slider)
        self.y_rotation_label = QLabel("0°")
        self.y_rotation_slider.valueChanged.connect(
            lambda v: self.y_rotation_label.setText(f"{v}°"))
        y_rot_layout.addWidget(self.y_rotation_label)
        transform_layout.addLayout(y_rot_layout)
        
        # Z轴旋转
        z_rot_layout = QHBoxLayout()
        z_rot_layout.addWidget(QLabel("Z轴旋转:"))
        self.z_rotation_slider = QSlider(Qt.Orientation.Horizontal)
        self.z_rotation_slider.setRange(-180, 180)
        self.z_rotation_slider.setValue(0)
        self.z_rotation_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.z_rotation_slider.setTickInterval(30)
        self.z_rotation_slider.valueChanged.connect(
            lambda v: self.rotation_changed.emit("z", v))
        z_rot_layout.addWidget(self.z_rotation_slider)
        self.z_rotation_label = QLabel("0°")
        self.z_rotation_slider.valueChanged.connect(
            lambda v: self.z_rotation_label.setText(f"{v}°"))
        z_rot_layout.addWidget(self.z_rotation_label)
        transform_layout.addLayout(z_rot_layout)
        
        # 重置按钮
        reset_btn = QPushButton("重置旋转")
        reset_btn.clicked.connect(self._reset_rotation)
        transform_layout.addWidget(reset_btn)
        
        transform_group.setLayout(transform_layout)
        layout.addWidget(transform_group)
        
        # 连接工具改变信号
        self.tool_group.buttonClicked.connect(self.on_tool_changed)
        
        # 添加到工具栏
        self.addWidget(container)
        
    def on_tool_changed(self, button):
        """工具改变事件"""
        mode = button.mode
        self.tool_changed.emit(mode)
    
    def _on_display_mode_changed(self, text):
        """显示模式改变"""
        mode_map = {
            "网格线": "wireframe",
            "填充": "filled",
            "网格+填充": "both"
        }
        self.surface_mode_changed.emit(mode_map.get(text, "wireframe"))
    
    def _on_color_mode_changed(self, text):
        """颜色模式改变"""
        mode_map = {
            "纯色": "solid",
            "渐变": "gradient",
            "高度渐变": "height"
        }
        self.surface_color_mode_changed.emit(mode_map.get(text, "gradient"))
    
    def _reset_rotation(self):
        """重置旋转"""
        self.x_rotation_slider.setValue(0)
        self.y_rotation_slider.setValue(0)
        self.z_rotation_slider.setValue(0)
    
    def get_current_mode(self):
        """获取当前选中的模式"""
        checked_button = self.tool_group.checkedButton()
        if checked_button:
            return checked_button.mode
        return None
