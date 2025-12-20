"""
属性面板 - 用于详细设置图形属性
"""

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QSpinBox, QDoubleSpinBox, QColorDialog, QPushButton,
                             QComboBox, QCheckBox, QGroupBox, QSlider, QLineEdit,
                             QFormLayout, QTabWidget)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPalette


class ColorButton(QPushButton):
    """颜色选择按钮"""
    
    color_changed = pyqtSignal(QColor)
    
    def __init__(self, color=QColor(0, 0, 0)):
        super().__init__()
        self.current_color = color
        self.setFixedSize(40, 25)
        self.clicked.connect(self.choose_color)
        self.update_button_color()
        
    def choose_color(self):
        color = QColorDialog.getColor(self.current_color, self, "选择颜色")
        if color.isValid():
            self.current_color = color
            self.update_button_color()
            self.color_changed.emit(color)
            
    def update_button_color(self):
        # 使用更具体的选择器，避免影响其他按钮
        self.setStyleSheet(f"""
            ColorButton {{
                background-color: {self.current_color.name()};
                border: 1px solid #ccc;
                border-radius: 3px;
                color: transparent;  /* 隐藏文字 */
            }}
            ColorButton:hover {{
                border: 2px solid #999;
            }}
            ColorButton:pressed {{
                border: 2px solid #666;
            }}
        """)
        
    def set_color(self, color):
        self.current_color = color
        self.update_button_color()
        
    def get_color(self):
        return self.current_color


class PropertyPanel(QWidget):
    """属性面板"""
    
    # 信号
    property_changed = pyqtSignal(str, object)  # 属性名, 属性值
    
    def __init__(self):
        super().__init__()
        self.current_shape = None
        self.updating = False  # 防止循环更新
        
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # 标题
        title_label = QLabel("属性面板")
        title_label.setStyleSheet("font-weight: bold; padding: 5px;")
        layout.addWidget(title_label)
        
        # 创建选项卡
        self.tab_widget = QTabWidget()
        
        # 基本属性选项卡
        self.basic_tab = self.create_basic_tab()
        self.tab_widget.addTab(self.basic_tab, "基本")
        
        # 高级属性选项卡
        self.advanced_tab = self.create_advanced_tab()
        self.tab_widget.addTab(self.advanced_tab, "高级")
        
        # 变换选项卡
        self.transform_tab = self.create_transform_tab()
        self.tab_widget.addTab(self.transform_tab, "变换")
        
        layout.addWidget(self.tab_widget)
        layout.addStretch()
        
        self.setLayout(layout)
        
    def create_basic_tab(self):
        """创建基本属性选项卡"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # 线条属性组
        line_group = QGroupBox("线条属性")
        line_layout = QFormLayout()
        
        # 线条颜色
        self.line_color_button = ColorButton(QColor(0, 0, 0))
        self.line_color_button.color_changed.connect(
            lambda color: self.emit_property_change('line_color', color)
        )
        line_layout.addRow("线条颜色:", self.line_color_button)
        
        # 线条宽度
        self.line_width_spin = QSpinBox()
        self.line_width_spin.setRange(1, 50)
        self.line_width_spin.setValue(2)
        self.line_width_spin.valueChanged.connect(
            lambda value: self.emit_property_change('line_width', value)
        )
        line_layout.addRow("线条宽度:", self.line_width_spin)
        
        # 线条样式
        self.line_style_combo = QComboBox()
        self.line_style_combo.addItems(["实线", "虚线", "点线", "点划线"])
        self.line_style_combo.currentTextChanged.connect(
            lambda text: self.emit_property_change('line_style', text)
        )
        line_layout.addRow("线条样式:", self.line_style_combo)
        
        line_group.setLayout(line_layout)
        layout.addWidget(line_group)
        
        # 填充属性组
        fill_group = QGroupBox("填充属性")
        fill_layout = QFormLayout()
        
        # 启用填充
        self.fill_enabled_check = QCheckBox()
        self.fill_enabled_check.toggled.connect(
            lambda checked: self.emit_property_change('fill_enabled', checked)
        )
        self.fill_enabled_check.toggled.connect(self.update_fill_controls)
        fill_layout.addRow("启用填充:", self.fill_enabled_check)
        
        # 填充颜色
        self.fill_color_button = ColorButton(QColor(255, 255, 255))
        self.fill_color_button.color_changed.connect(
            lambda color: self.emit_property_change('fill_color', color)
        )
        fill_layout.addRow("填充颜色:", self.fill_color_button)
        
        # 填充透明度
        self.fill_opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.fill_opacity_slider.setRange(0, 100)
        self.fill_opacity_slider.setValue(100)
        self.fill_opacity_slider.valueChanged.connect(
            lambda value: self.emit_property_change('fill_opacity', value / 100.0)
        )
        
        self.fill_opacity_label = QLabel("100%")
        self.fill_opacity_slider.valueChanged.connect(
            lambda value: self.fill_opacity_label.setText(f"{value}%")
        )
        
        opacity_layout = QHBoxLayout()
        opacity_layout.addWidget(self.fill_opacity_slider)
        opacity_layout.addWidget(self.fill_opacity_label)
        
        fill_layout.addRow("填充透明度:", opacity_layout)
        
        fill_group.setLayout(fill_layout)
        layout.addWidget(fill_group)
        
        widget.setLayout(layout)
        return widget
        
    def create_advanced_tab(self):
        """创建高级属性选项卡"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # 阴影效果组
        shadow_group = QGroupBox("阴影效果")
        shadow_layout = QFormLayout()
        
        # 启用阴影
        self.shadow_enabled_check = QCheckBox()
        self.shadow_enabled_check.toggled.connect(
            lambda checked: self.emit_property_change('shadow_enabled', checked)
        )
        self.shadow_enabled_check.toggled.connect(self.update_shadow_controls)
        shadow_layout.addRow("启用阴影:", self.shadow_enabled_check)
        
        # 阴影颜色
        self.shadow_color_button = ColorButton(QColor(128, 128, 128))
        self.shadow_color_button.color_changed.connect(
            lambda color: self.emit_property_change('shadow_color', color)
        )
        shadow_layout.addRow("阴影颜色:", self.shadow_color_button)
        
        # 阴影偏移X
        self.shadow_offset_x_spin = QSpinBox()
        self.shadow_offset_x_spin.setRange(-50, 50)
        self.shadow_offset_x_spin.setValue(3)
        self.shadow_offset_x_spin.valueChanged.connect(
            lambda value: self.emit_property_change('shadow_offset_x', value)
        )
        shadow_layout.addRow("阴影偏移X:", self.shadow_offset_x_spin)
        
        # 阴影偏移Y
        self.shadow_offset_y_spin = QSpinBox()
        self.shadow_offset_y_spin.setRange(-50, 50)
        self.shadow_offset_y_spin.setValue(3)
        self.shadow_offset_y_spin.valueChanged.connect(
            lambda value: self.emit_property_change('shadow_offset_y', value)
        )
        shadow_layout.addRow("阴影偏移Y:", self.shadow_offset_y_spin)
        
        # 阴影模糊半径
        self.shadow_blur_spin = QSpinBox()
        self.shadow_blur_spin.setRange(0, 20)
        self.shadow_blur_spin.setValue(5)
        self.shadow_blur_spin.valueChanged.connect(
            lambda value: self.emit_property_change('shadow_blur', value)
        )
        shadow_layout.addRow("模糊半径:", self.shadow_blur_spin)
        
        shadow_group.setLayout(shadow_layout)
        layout.addWidget(shadow_group)
        
        # 渐变效果组
        gradient_group = QGroupBox("渐变效果")
        gradient_layout = QFormLayout()
        
        # 启用渐变
        self.gradient_enabled_check = QCheckBox()
        self.gradient_enabled_check.toggled.connect(
            lambda checked: self.emit_property_change('gradient_enabled', checked)
        )
        self.gradient_enabled_check.toggled.connect(self.update_gradient_controls)
        gradient_layout.addRow("启用渐变:", self.gradient_enabled_check)
        
        # 渐变类型
        self.gradient_type_combo = QComboBox()
        self.gradient_type_combo.addItems(["线性渐变", "径向渐变"])
        self.gradient_type_combo.currentTextChanged.connect(
            lambda text: self.emit_property_change('gradient_type', text)
        )
        gradient_layout.addRow("渐变类型:", self.gradient_type_combo)
        
        # 起始颜色
        self.gradient_start_button = ColorButton(QColor(255, 255, 255))
        self.gradient_start_button.color_changed.connect(
            lambda color: self.emit_property_change('gradient_start_color', color)
        )
        gradient_layout.addRow("起始颜色:", self.gradient_start_button)
        
        # 结束颜色
        self.gradient_end_button = ColorButton(QColor(0, 0, 0))
        self.gradient_end_button.color_changed.connect(
            lambda color: self.emit_property_change('gradient_end_color', color)
        )
        gradient_layout.addRow("结束颜色:", self.gradient_end_button)
        
        gradient_group.setLayout(gradient_layout)
        layout.addWidget(gradient_group)
        
        widget.setLayout(layout)
        return widget
        
    def create_transform_tab(self):
        """创建变换选项卡"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # 位置和大小组
        position_group = QGroupBox("位置和大小")
        position_layout = QFormLayout()
        
        # X坐标
        self.pos_x_spin = QDoubleSpinBox()
        self.pos_x_spin.setRange(-9999, 9999)
        self.pos_x_spin.setDecimals(1)
        self.pos_x_spin.valueChanged.connect(
            lambda value: self.emit_property_change('pos_x', value)
        )
        position_layout.addRow("X坐标:", self.pos_x_spin)
        
        # Y坐标
        self.pos_y_spin = QDoubleSpinBox()
        self.pos_y_spin.setRange(-9999, 9999)
        self.pos_y_spin.setDecimals(1)
        self.pos_y_spin.valueChanged.connect(
            lambda value: self.emit_property_change('pos_y', value)
        )
        position_layout.addRow("Y坐标:", self.pos_y_spin)
        
        # 宽度
        self.width_spin = QDoubleSpinBox()
        self.width_spin.setRange(1, 9999)
        self.width_spin.setDecimals(1)
        self.width_spin.valueChanged.connect(
            lambda value: self.emit_property_change('width', value)
        )
        position_layout.addRow("宽度:", self.width_spin)
        
        # 高度
        self.height_spin = QDoubleSpinBox()
        self.height_spin.setRange(1, 9999)
        self.height_spin.setDecimals(1)
        self.height_spin.valueChanged.connect(
            lambda value: self.emit_property_change('height', value)
        )
        position_layout.addRow("高度:", self.height_spin)
        
        position_group.setLayout(position_layout)
        layout.addWidget(position_group)
        
        # 旋转和缩放组
        transform_group = QGroupBox("旋转和缩放")
        transform_layout = QFormLayout()
        
        # 旋转角度
        self.rotation_spin = QDoubleSpinBox()
        self.rotation_spin.setRange(-360, 360)
        self.rotation_spin.setDecimals(1)
        self.rotation_spin.setSuffix("°")
        self.rotation_spin.valueChanged.connect(
            lambda value: self.emit_property_change('rotation', value)
        )
        transform_layout.addRow("旋转角度:", self.rotation_spin)
        
        # 缩放X
        self.scale_x_spin = QDoubleSpinBox()
        self.scale_x_spin.setRange(0.1, 10.0)
        self.scale_x_spin.setDecimals(2)
        self.scale_x_spin.setValue(1.0)
        self.scale_x_spin.valueChanged.connect(self.on_scale_x_changed)
        transform_layout.addRow("X缩放:", self.scale_x_spin)
        
        # 缩放Y
        self.scale_y_spin = QDoubleSpinBox()
        self.scale_y_spin.setRange(0.1, 10.0)
        self.scale_y_spin.setDecimals(2)
        self.scale_y_spin.setValue(1.0)
        self.scale_y_spin.valueChanged.connect(self.on_scale_y_changed)
        transform_layout.addRow("Y缩放:", self.scale_y_spin)
        
        # 锁定比例
        self.lock_aspect_check = QCheckBox()
        self.lock_aspect_check.toggled.connect(
            lambda checked: self.emit_property_change('lock_aspect', checked)
        )
        transform_layout.addRow("锁定比例:", self.lock_aspect_check)
        
        transform_group.setLayout(transform_layout)
        layout.addWidget(transform_group)
        
        widget.setLayout(layout)
        return widget
        
    def emit_property_change(self, property_name, value):
        """发射属性变化信号"""
        if not self.updating:
            self.property_changed.emit(property_name, value)
            
    def on_scale_x_changed(self, value):
        """X缩放改变时的处理"""
        if self.lock_aspect_check.isChecked() and not self.updating:
            # 锁定比例时，同步更新Y缩放
            self.updating = True
            self.scale_y_spin.setValue(value)
            # 同时发射两个信号以保持同步
            self.emit_property_change('scale_x', value)
            self.emit_property_change('scale_y', value)
            self.updating = False
        else:
            self.emit_property_change('scale_x', value)
        
    def on_scale_y_changed(self, value):
        """Y缩放改变时的处理"""
        if self.lock_aspect_check.isChecked() and not self.updating:
            # 锁定比例时，同步更新X缩放
            self.updating = True
            self.scale_x_spin.setValue(value)
            # 同时发射两个信号以保持同步
            self.emit_property_change('scale_x', value)
            self.emit_property_change('scale_y', value)
            self.updating = False
        else:
            self.emit_property_change('scale_y', value)
            
    def update_fill_controls(self, enabled):
        """更新填充控件状态"""
        self.fill_color_button.setEnabled(enabled)
        self.fill_opacity_slider.setEnabled(enabled)
        
    def update_shadow_controls(self, enabled):
        """更新阴影控件状态"""
        self.shadow_color_button.setEnabled(enabled)
        self.shadow_offset_x_spin.setEnabled(enabled)
        self.shadow_offset_y_spin.setEnabled(enabled)
        self.shadow_blur_spin.setEnabled(enabled)
        
    def update_gradient_controls(self, enabled):
        """更新渐变控件状态"""
        self.gradient_type_combo.setEnabled(enabled)
        self.gradient_start_button.setEnabled(enabled)
        self.gradient_end_button.setEnabled(enabled)
        
    def set_shape_properties(self, shape):
        """设置图形属性到面板"""
        if not shape:
            self.current_shape = None
            self.setEnabled(False)
            return
            
        self.updating = True
        self.current_shape = shape
        self.setEnabled(True)
        
        try:
            # 基本属性
            if hasattr(shape, 'line_color'):
                self.line_color_button.set_color(shape.line_color)
            if hasattr(shape, 'line_width'):
                self.line_width_spin.setValue(shape.line_width)
            if hasattr(shape, 'line_style'):
                style_map = {"实线": 0, "虚线": 1, "点线": 2, "点划线": 3}
                if shape.line_style in style_map:
                    self.line_style_combo.setCurrentIndex(style_map[shape.line_style])
                    
            if hasattr(shape, 'fill_enabled'):
                self.fill_enabled_check.setChecked(shape.fill_enabled)
                self.update_fill_controls(shape.fill_enabled)
            if hasattr(shape, 'fill_color'):
                self.fill_color_button.set_color(shape.fill_color)
                
            # 位置和大小（如果图形支持）
            if hasattr(shape, 'start_point') and hasattr(shape, 'end_point'):
                self.pos_x_spin.setValue(shape.start_point.x())
                self.pos_y_spin.setValue(shape.start_point.y())
                
                if shape.shape_type in ['rectangle', 'circle']:
                    width = abs(shape.end_point.x() - shape.start_point.x())
                    height = abs(shape.end_point.y() - shape.start_point.y())
                    self.width_spin.setValue(width)
                    self.height_spin.setValue(height)
            
            # 阴影属性
            if hasattr(shape, 'shadow_enabled'):
                self.shadow_enabled_check.setChecked(shape.shadow_enabled)
                self.update_shadow_controls(shape.shadow_enabled)
            if hasattr(shape, 'shadow_color'):
                self.shadow_color_button.set_color(QColor(shape.shadow_color))
            if hasattr(shape, 'shadow_offset_x'):
                self.shadow_offset_x_spin.setValue(shape.shadow_offset_x)
            if hasattr(shape, 'shadow_offset_y'):
                self.shadow_offset_y_spin.setValue(shape.shadow_offset_y)
            if hasattr(shape, 'shadow_blur'):
                self.shadow_blur_spin.setValue(shape.shadow_blur)
                
            # 渐变属性
            if hasattr(shape, 'gradient_enabled'):
                self.gradient_enabled_check.setChecked(shape.gradient_enabled)
                self.update_gradient_controls(shape.gradient_enabled)
            if hasattr(shape, 'gradient_type'):
                type_map = {"线性渐变": 0, "径向渐变": 1}
                if shape.gradient_type in type_map:
                    self.gradient_type_combo.setCurrentIndex(type_map[shape.gradient_type])
            if hasattr(shape, 'gradient_start_color'):
                self.gradient_start_button.set_color(QColor(shape.gradient_start_color))
            if hasattr(shape, 'gradient_end_color'):
                self.gradient_end_button.set_color(QColor(shape.gradient_end_color))
            
            # 变换属性（旋转和缩放）
            # 检查是否是3D曲面
            is_3d_surface = hasattr(shape, 'rotation_z') and hasattr(shape, 'scale')
            
            if is_3d_surface:
                # 3D曲面使用rotation_z和统一scale
                self.rotation_spin.setValue(getattr(shape, 'rotation_z', 0.0))
                scale_val = getattr(shape, 'scale', 1.0)
                self.scale_x_spin.setValue(scale_val)
                self.scale_y_spin.setValue(scale_val)
            else:
                # 普通2D图形
                if hasattr(shape, 'rotation'):
                    self.rotation_spin.setValue(shape.rotation)
                if hasattr(shape, 'scale_x'):
                    self.scale_x_spin.setValue(shape.scale_x)
                if hasattr(shape, 'scale_y'):
                    self.scale_y_spin.setValue(shape.scale_y)
                    
        finally:
            self.updating = False
            
    def clear_properties(self):
        """清空属性面板"""
        self.current_shape = None
        self.setEnabled(False)
        
    def get_current_properties(self):
        """获取当前属性设置"""
        return {
            'line_color': self.line_color_button.get_color(),
            'line_width': self.line_width_spin.value(),
            'line_style': self.line_style_combo.currentText(),
            'fill_enabled': self.fill_enabled_check.isChecked(),
            'fill_color': self.fill_color_button.get_color(),
            'fill_opacity': self.fill_opacity_slider.value() / 100.0,
            'shadow_enabled': self.shadow_enabled_check.isChecked(),
            'shadow_color': self.shadow_color_button.get_color(),
            'shadow_offset_x': self.shadow_offset_x_spin.value(),
            'shadow_offset_y': self.shadow_offset_y_spin.value(),
            'shadow_blur': self.shadow_blur_spin.value(),
            'gradient_enabled': self.gradient_enabled_check.isChecked(),
            'gradient_type': self.gradient_type_combo.currentText(),
            'gradient_start_color': self.gradient_start_button.get_color(),
            'gradient_end_color': self.gradient_end_button.get_color(),
        }