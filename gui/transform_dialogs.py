"""
变换对话框模块
包含旋转和缩放对话框
"""

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                              QSlider, QDoubleSpinBox, QPushButton, QCheckBox)
from PyQt6.QtCore import Qt


class RotateDialog(QDialog):
    """旋转对话框"""
    
    def __init__(self, current_rotation=0.0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("旋转图形")
        self.setModal(True)
        self.setMinimumWidth(400)
        
        self.rotation_value = current_rotation
        
        # 创建UI
        layout = QVBoxLayout()
        
        # 标题
        title_label = QLabel("调整旋转角度：")
        title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title_label)
        
        # 滑块和数值显示
        slider_layout = QHBoxLayout()
        
        # 滑块（-180到180度）
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(-180)
        self.slider.setMaximum(180)
        self.slider.setValue(int(current_rotation))
        self.slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.slider.setTickInterval(30)
        self.slider.valueChanged.connect(self.on_slider_changed)
        
        # 数值输入框
        self.spin_box = QDoubleSpinBox()
        self.spin_box.setRange(-180.0, 180.0)
        self.spin_box.setDecimals(1)
        self.spin_box.setValue(current_rotation)
        self.spin_box.setSuffix("°")
        self.spin_box.setFixedWidth(100)
        self.spin_box.valueChanged.connect(self.on_spinbox_changed)
        
        slider_layout.addWidget(self.slider)
        slider_layout.addWidget(self.spin_box)
        layout.addLayout(slider_layout)
        
        # 刻度标签
        marks_layout = QHBoxLayout()
        marks_layout.addWidget(QLabel("-180°"))
        marks_layout.addStretch()
        marks_layout.addWidget(QLabel("0°"))
        marks_layout.addStretch()
        marks_layout.addWidget(QLabel("180°"))
        layout.addLayout(marks_layout)
        
        # 快捷按钮
        quick_layout = QHBoxLayout()
        quick_label = QLabel("快捷旋转：")
        quick_layout.addWidget(quick_label)
        
        for angle in [-90, -45, 0, 45, 90]:
            btn = QPushButton(f"{angle}°")
            btn.clicked.connect(lambda checked, a=angle: self.set_angle(a))
            btn.setFixedWidth(60)
            quick_layout.addWidget(btn)
        
        layout.addLayout(quick_layout)
        
        # 按钮
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.ok_button = QPushButton("确定")
        self.ok_button.clicked.connect(self.accept)
        self.ok_button.setFixedWidth(80)
        
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.reject)
        self.cancel_button.setFixedWidth(80)
        
        button_layout.addWidget(self.ok_button)
        button_layout.addWidget(self.cancel_button)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def on_slider_changed(self, value):
        """滑块值改变"""
        self.spin_box.blockSignals(True)
        self.spin_box.setValue(float(value))
        self.spin_box.blockSignals(False)
        self.rotation_value = float(value)
    
    def on_spinbox_changed(self, value):
        """数值框值改变"""
        self.slider.blockSignals(True)
        self.slider.setValue(int(value))
        self.slider.blockSignals(False)
        self.rotation_value = value
    
    def set_angle(self, angle):
        """设置角度"""
        self.spin_box.setValue(float(angle))
    
    def get_rotation(self):
        """获取旋转角度"""
        return self.rotation_value


class ScaleDialog(QDialog):
    """缩放对话框"""
    
    def __init__(self, current_scale_x=1.0, current_scale_y=1.0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("缩放图形")
        self.setModal(True)
        self.setMinimumWidth(450)
        
        self.scale_x_value = current_scale_x
        self.scale_y_value = current_scale_y
        self.lock_aspect = True
        
        # 创建UI
        layout = QVBoxLayout()
        
        # 标题
        title_label = QLabel("调整缩放比例：")
        title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title_label)
        
        # 锁定比例复选框
        self.lock_check = QCheckBox("锁定比例")
        self.lock_check.setChecked(True)
        self.lock_check.toggled.connect(self.on_lock_toggled)
        layout.addWidget(self.lock_check)
        
        # X缩放
        x_label = QLabel("X轴缩放：")
        layout.addWidget(x_label)
        
        x_slider_layout = QHBoxLayout()
        
        self.x_slider = QSlider(Qt.Orientation.Horizontal)
        self.x_slider.setMinimum(10)  # 0.1倍
        self.x_slider.setMaximum(1000)  # 10倍
        self.x_slider.setValue(int(current_scale_x * 100))
        self.x_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.x_slider.setTickInterval(100)
        self.x_slider.valueChanged.connect(self.on_x_slider_changed)
        
        self.x_spin = QDoubleSpinBox()
        self.x_spin.setRange(0.1, 10.0)
        self.x_spin.setDecimals(2)
        self.x_spin.setValue(current_scale_x)
        self.x_spin.setSuffix("x")
        self.x_spin.setFixedWidth(100)
        self.x_spin.valueChanged.connect(self.on_x_spinbox_changed)
        
        x_slider_layout.addWidget(self.x_slider)
        x_slider_layout.addWidget(self.x_spin)
        layout.addLayout(x_slider_layout)
        
        # X刻度标签
        x_marks_layout = QHBoxLayout()
        x_marks_layout.addWidget(QLabel("0.1x"))
        x_marks_layout.addStretch()
        x_marks_layout.addWidget(QLabel("1.0x"))
        x_marks_layout.addStretch()
        x_marks_layout.addWidget(QLabel("10.0x"))
        layout.addLayout(x_marks_layout)
        
        # Y缩放
        y_label = QLabel("Y轴缩放：")
        layout.addWidget(y_label)
        
        y_slider_layout = QHBoxLayout()
        
        self.y_slider = QSlider(Qt.Orientation.Horizontal)
        self.y_slider.setMinimum(10)  # 0.1倍
        self.y_slider.setMaximum(1000)  # 10倍
        self.y_slider.setValue(int(current_scale_y * 100))
        self.y_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.y_slider.setTickInterval(100)
        self.y_slider.valueChanged.connect(self.on_y_slider_changed)
        
        self.y_spin = QDoubleSpinBox()
        self.y_spin.setRange(0.1, 10.0)
        self.y_spin.setDecimals(2)
        self.y_spin.setValue(current_scale_y)
        self.y_spin.setSuffix("x")
        self.y_spin.setFixedWidth(100)
        self.y_spin.valueChanged.connect(self.on_y_spinbox_changed)
        
        y_slider_layout.addWidget(self.y_slider)
        y_slider_layout.addWidget(self.y_spin)
        layout.addLayout(y_slider_layout)
        
        # Y刻度标签
        y_marks_layout = QHBoxLayout()
        y_marks_layout.addWidget(QLabel("0.1x"))
        y_marks_layout.addStretch()
        y_marks_layout.addWidget(QLabel("1.0x"))
        y_marks_layout.addStretch()
        y_marks_layout.addWidget(QLabel("10.0x"))
        layout.addLayout(y_marks_layout)
        
        # 快捷按钮
        quick_layout = QHBoxLayout()
        quick_label = QLabel("快捷缩放：")
        quick_layout.addWidget(quick_label)
        
        for scale in [0.5, 1.0, 1.5, 2.0]:
            btn = QPushButton(f"{scale}x")
            btn.clicked.connect(lambda checked, s=scale: self.set_scale(s))
            btn.setFixedWidth(60)
            quick_layout.addWidget(btn)
        
        quick_layout.addStretch()
        layout.addLayout(quick_layout)
        
        # 按钮
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.ok_button = QPushButton("确定")
        self.ok_button.clicked.connect(self.accept)
        self.ok_button.setFixedWidth(80)
        
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.reject)
        self.cancel_button.setFixedWidth(80)
        
        button_layout.addWidget(self.ok_button)
        button_layout.addWidget(self.cancel_button)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def on_lock_toggled(self, checked):
        """锁定比例切换"""
        self.lock_aspect = checked
        if checked:
            # 锁定时，同步Y到X的值
            self.scale_y_value = self.scale_x_value
            self.y_spin.blockSignals(True)
            self.y_slider.blockSignals(True)
            self.y_spin.setValue(self.scale_x_value)
            self.y_slider.setValue(int(self.scale_x_value * 100))
            self.y_spin.blockSignals(False)
            self.y_slider.blockSignals(False)
    
    def on_x_slider_changed(self, value):
        """X滑块值改变"""
        scale_value = value / 100.0
        self.x_spin.blockSignals(True)
        self.x_spin.setValue(scale_value)
        self.x_spin.blockSignals(False)
        self.scale_x_value = scale_value
        
        if self.lock_aspect:
            self.scale_y_value = scale_value
            self.y_spin.blockSignals(True)
            self.y_slider.blockSignals(True)
            self.y_spin.setValue(scale_value)
            self.y_slider.setValue(value)
            self.y_spin.blockSignals(False)
            self.y_slider.blockSignals(False)
    
    def on_x_spinbox_changed(self, value):
        """X数值框值改变"""
        self.x_slider.blockSignals(True)
        self.x_slider.setValue(int(value * 100))
        self.x_slider.blockSignals(False)
        self.scale_x_value = value
        
        if self.lock_aspect:
            self.scale_y_value = value
            self.y_spin.blockSignals(True)
            self.y_slider.blockSignals(True)
            self.y_spin.setValue(value)
            self.y_slider.setValue(int(value * 100))
            self.y_spin.blockSignals(False)
            self.y_slider.blockSignals(False)
    
    def on_y_slider_changed(self, value):
        """Y滑块值改变"""
        scale_value = value / 100.0
        self.y_spin.blockSignals(True)
        self.y_spin.setValue(scale_value)
        self.y_spin.blockSignals(False)
        self.scale_y_value = scale_value
        
        if self.lock_aspect:
            self.scale_x_value = scale_value
            self.x_spin.blockSignals(True)
            self.x_slider.blockSignals(True)
            self.x_spin.setValue(scale_value)
            self.x_slider.setValue(value)
            self.x_spin.blockSignals(False)
            self.x_slider.blockSignals(False)
    
    def on_y_spinbox_changed(self, value):
        """Y数值框值改变"""
        self.y_slider.blockSignals(True)
        self.y_slider.setValue(int(value * 100))
        self.y_slider.blockSignals(False)
        self.scale_y_value = value
        
        if self.lock_aspect:
            self.scale_x_value = value
            self.x_spin.blockSignals(True)
            self.x_slider.blockSignals(True)
            self.x_spin.setValue(value)
            self.x_slider.setValue(int(value * 100))
            self.x_spin.blockSignals(False)
            self.x_slider.blockSignals(False)
    
    def set_scale(self, scale):
        """设置缩放值"""
        self.x_spin.setValue(scale)
        if self.lock_aspect:
            self.y_spin.setValue(scale)
    
    def get_scale(self):
        """获取缩放值"""
        return (self.scale_x_value, self.scale_y_value)


class SurfaceFillDialog(QDialog):
    """曲面填充设置对话框"""
    
    def __init__(self, surface, parent=None):
        super().__init__(parent)
        self.setWindowTitle("曲面填充设置")
        self.setModal(True)
        self.setMinimumWidth(350)
        
        self.surface = surface
        self.original_mode = surface.display_mode
        self.original_start_color = surface.surface_gradient_start
        self.original_end_color = surface.surface_gradient_end
        
        from PyQt6.QtWidgets import QGroupBox, QColorDialog, QButtonGroup, QRadioButton
        from PyQt6.QtGui import QColor
        
        # 创建UI
        layout = QVBoxLayout()
        
        # 显示模式选择
        mode_group = QGroupBox("显示模式")
        mode_layout = QVBoxLayout()
        
        self.mode_button_group = QButtonGroup(self)
        self.wireframe_radio = QRadioButton("网格线模式")
        self.filled_radio = QRadioButton("填充模式")
        
        self.mode_button_group.addButton(self.wireframe_radio, 0)
        self.mode_button_group.addButton(self.filled_radio, 1)
        
        if surface.display_mode == "wireframe":
            self.wireframe_radio.setChecked(True)
        else:
            self.filled_radio.setChecked(True)
        
        mode_layout.addWidget(self.wireframe_radio)
        mode_layout.addWidget(self.filled_radio)
        mode_group.setLayout(mode_layout)
        layout.addWidget(mode_group)
        
        # 渐变颜色设置
        color_group = QGroupBox("渐变颜色")
        color_layout = QVBoxLayout()
        
        # 起始颜色
        start_color_layout = QHBoxLayout()
        start_color_layout.addWidget(QLabel("起始颜色:"))
        self.start_color_btn = QPushButton()
        self.start_color_btn.setFixedSize(60, 25)
        self._update_color_button(self.start_color_btn, surface.surface_gradient_start)
        self.start_color_btn.clicked.connect(self._choose_start_color)
        start_color_layout.addWidget(self.start_color_btn)
        start_color_layout.addStretch()
        color_layout.addLayout(start_color_layout)
        
        # 结束颜色
        end_color_layout = QHBoxLayout()
        end_color_layout.addWidget(QLabel("结束颜色:"))
        self.end_color_btn = QPushButton()
        self.end_color_btn.setFixedSize(60, 25)
        self._update_color_button(self.end_color_btn, surface.surface_gradient_end)
        self.end_color_btn.clicked.connect(self._choose_end_color)
        end_color_layout.addWidget(self.end_color_btn)
        end_color_layout.addStretch()
        color_layout.addLayout(end_color_layout)
        
        # 颜色预设
        preset_layout = QHBoxLayout()
        preset_layout.addWidget(QLabel("预设:"))
        
        preset_btn1 = QPushButton("蓝→红")
        preset_btn1.clicked.connect(lambda: self._apply_preset(QColor(0, 0, 255), QColor(255, 0, 0)))
        preset_layout.addWidget(preset_btn1)
        
        preset_btn2 = QPushButton("绿→黄")
        preset_btn2.clicked.connect(lambda: self._apply_preset(QColor(0, 255, 0), QColor(255, 255, 0)))
        preset_layout.addWidget(preset_btn2)
        
        preset_btn3 = QPushButton("紫→橙")
        preset_btn3.clicked.connect(lambda: self._apply_preset(QColor(128, 0, 255), QColor(255, 128, 0)))
        preset_layout.addWidget(preset_btn3)
        
        preset_layout.addStretch()
        color_layout.addLayout(preset_layout)
        
        color_group.setLayout(color_layout)
        layout.addWidget(color_group)
        
        # 实时预览复选框
        self.preview_check = QCheckBox("实时预览")
        self.preview_check.setChecked(True)
        self.preview_check.stateChanged.connect(self._on_preview_changed)
        layout.addWidget(self.preview_check)
        
        # 连接信号以实现实时预览
        self.wireframe_radio.toggled.connect(self._on_mode_changed)
        self.filled_radio.toggled.connect(self._on_mode_changed)
        
        # 按钮
        button_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self._on_cancel)
        
        button_layout.addStretch()
        button_layout.addWidget(ok_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # 保存颜色
        self.start_color = surface.surface_gradient_start
        self.end_color = surface.surface_gradient_end
    
    def _update_color_button(self, button, color):
        """更新颜色按钮的样式"""
        button.setStyleSheet(f"background-color: {color.name()}; border: 1px solid #666;")
    
    def _choose_start_color(self):
        """选择起始颜色"""
        from PyQt6.QtWidgets import QColorDialog
        color = QColorDialog.getColor(self.start_color, self, "选择起始颜色")
        if color.isValid():
            self.start_color = color
            self._update_color_button(self.start_color_btn, color)
            self._apply_preview()
    
    def _choose_end_color(self):
        """选择结束颜色"""
        from PyQt6.QtWidgets import QColorDialog
        color = QColorDialog.getColor(self.end_color, self, "选择结束颜色")
        if color.isValid():
            self.end_color = color
            self._update_color_button(self.end_color_btn, color)
            self._apply_preview()
    
    def _apply_preset(self, start, end):
        """应用预设颜色"""
        self.start_color = start
        self.end_color = end
        self._update_color_button(self.start_color_btn, start)
        self._update_color_button(self.end_color_btn, end)
        self._apply_preview()
    
    def _on_mode_changed(self, checked):
        """显示模式改变"""
        if checked:
            self._apply_preview()
    
    def _on_preview_changed(self, state):
        """预览复选框状态改变"""
        if state:
            self._apply_preview()
    
    def _apply_preview(self):
        """应用实时预览"""
        if self.preview_check.isChecked():
            # 更新曲面属性
            if self.wireframe_radio.isChecked():
                self.surface.display_mode = "wireframe"
            else:
                self.surface.display_mode = "filled"
            self.surface.surface_gradient_start = self.start_color
            self.surface.surface_gradient_end = self.end_color
            
            # 刷新画布
            if self.parent():
                self.parent().update()
    
    def _on_cancel(self):
        """取消操作，恢复原始状态"""
        self.surface.display_mode = self.original_mode
        self.surface.surface_gradient_start = self.original_start_color
        self.surface.surface_gradient_end = self.original_end_color
        if self.parent():
            self.parent().update()
        self.reject()
    
    def get_settings(self):
        """获取设置值"""
        mode = "wireframe" if self.wireframe_radio.isChecked() else "filled"
        return {
            'display_mode': mode,
            'gradient_start': self.start_color,
            'gradient_end': self.end_color
        }
