"""
工具栏实现
包含绘图工具和属性设置
"""

from PyQt6.QtWidgets import (QToolBar, QButtonGroup, QPushButton, QSpinBox, 
                            QColorDialog, QComboBox, QLabel, QCheckBox, QWidget, QHBoxLayout)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QColor, QPixmap, QPainter, QBrush


class ColorButton(QPushButton):
    """颜色选择按钮"""
    
    color_changed = pyqtSignal(QColor)
    
    def __init__(self, color=QColor("#000000"), parent=None):
        super().__init__(parent)
        self.current_color = color
        self.setFixedSize(30, 30)
        self.update_color_display()
        self.clicked.connect(self.choose_color)
        
    def update_color_display(self):
        """更新颜色显示"""
        pixmap = QPixmap(24, 24)
        pixmap.fill(self.current_color)
        self.setIcon(QIcon(pixmap))
        
    def choose_color(self):
        """选择颜色"""
        color = QColorDialog.getColor(self.current_color, self, "选择颜色")
        if color.isValid():
            self.current_color = color
            self.update_color_display()
            self.color_changed.emit(color)
            
    def set_color(self, color):
        """设置颜色"""
        self.current_color = color
        self.update_color_display()


class DrawingToolBar(QToolBar):
    """绘图工具栏"""
    
    # 信号定义
    tool_changed = pyqtSignal(str)           # 工具改变
    line_color_changed = pyqtSignal(QColor)  # 线条颜色改变
    fill_color_changed = pyqtSignal(QColor)  # 填充颜色改变
    line_width_changed = pyqtSignal(int)     # 线宽改变
    line_style_changed = pyqtSignal(str)     # 线条样式改变
    fill_enabled_changed = pyqtSignal(bool)  # 填充启用状态改变
    
    def __init__(self, parent=None):
        super().__init__("绘图工具", parent)
        self.setMovable(False)
        self.setup_tools()
        
    def setup_tools(self):
        """设置工具"""
        # 绘图工具组
        self.tool_group = QButtonGroup(self)
        self.tool_group.setExclusive(True)
        
        # 选择工具
        self.select_btn = QPushButton("选择")
        self.select_btn.setCheckable(True)
        self.select_btn.setChecked(True)
        self.select_btn.setToolTip("选择和移动图形")
        self.tool_group.addButton(self.select_btn, 0)
        self.addWidget(self.select_btn)
        
        self.addSeparator()
        
        # 绘图工具
        tools = [
            ("直线", "draw_line", "绘制直线"),
            ("矩形", "draw_rectangle", "绘制矩形"),
            ("圆形", "draw_circle", "绘制圆形"),
            ("多边形", "draw_polygon", "绘制多边形")
        ]
        
        for i, (name, mode, tooltip) in enumerate(tools, 1):
            btn = QPushButton(name)
            btn.setCheckable(True)
            btn.setToolTip(tooltip)
            btn.mode = mode
            self.tool_group.addButton(btn, i)
            self.addWidget(btn)
            
        # 连接信号
        self.tool_group.buttonClicked.connect(self.on_tool_changed)
        
        self.addSeparator()
        
        # 属性设置区域
        self.setup_properties()
        
    def setup_properties(self):
        """设置属性控件"""
        # 线条颜色
        self.addWidget(QLabel("线条:"))
        self.line_color_btn = ColorButton(QColor("#000000"))
        self.line_color_btn.color_changed.connect(self.line_color_changed.emit)
        self.addWidget(self.line_color_btn)
        
        # 线宽
        self.addWidget(QLabel("宽度:"))
        self.line_width_spin = QSpinBox()
        self.line_width_spin.setRange(1, 20)
        self.line_width_spin.setValue(2)
        self.line_width_spin.setToolTip("线条宽度")
        self.line_width_spin.valueChanged.connect(self.line_width_changed.emit)
        self.addWidget(self.line_width_spin)
        
        # 线条样式
        self.addWidget(QLabel("样式:"))
        self.line_style_combo = QComboBox()
        self.line_style_combo.addItems(["实线", "虚线", "点线", "点划线"])
        self.line_style_combo.setToolTip("线条样式")
        self.line_style_combo.currentTextChanged.connect(self.on_line_style_changed)
        self.addWidget(self.line_style_combo)
        
        self.addSeparator()
        
        # 填充设置
        self.fill_checkbox = QCheckBox("填充")
        self.fill_checkbox.setToolTip("启用填充")
        self.fill_checkbox.toggled.connect(self.fill_enabled_changed.emit)
        self.addWidget(self.fill_checkbox)
        
        self.fill_color_btn = ColorButton(QColor("#ffffff"))
        self.fill_color_btn.color_changed.connect(self.fill_color_changed.emit)
        self.fill_color_btn.setEnabled(False)
        self.addWidget(self.fill_color_btn)
        
        # 连接填充复选框和颜色按钮
        self.fill_checkbox.toggled.connect(self.fill_color_btn.setEnabled)
        
    def on_tool_changed(self, button):
        """工具改变事件"""
        if button == self.select_btn:
            mode = "select"
        else:
            mode = button.mode
        self.tool_changed.emit(mode)
        
    def on_line_style_changed(self, text):
        """线条样式改变事件"""
        style_map = {
            "实线": "solid",
            "虚线": "dash",
            "点线": "dot",
            "点划线": "dashdot"
        }
        style = style_map.get(text, "solid")
        self.line_style_changed.emit(style)
        
    def get_current_properties(self):
        """获取当前属性"""
        return {
            "line_color": self.line_color_btn.current_color.name(),
            "fill_color": self.fill_color_btn.current_color.name(),
            "line_width": self.line_width_spin.value(),
            "line_style": self.get_current_line_style(),
            "fill_enabled": self.fill_checkbox.isChecked()
        }
        
    def get_current_line_style(self):
        """获取当前线条样式"""
        style_map = {
            "实线": "solid",
            "虚线": "dash",
            "点线": "dot",
            "点划线": "dashdot"
        }
        return style_map.get(self.line_style_combo.currentText(), "solid")
        
    def set_properties(self, properties):
        """设置属性（阻塞信号以防止循环更新）"""
        # 阻塞所有相关控件的信号
        self.line_color_btn.blockSignals(True)
        self.fill_color_btn.blockSignals(True)
        self.line_width_spin.blockSignals(True)
        self.line_style_combo.blockSignals(True)
        self.fill_checkbox.blockSignals(True)
        
        try:
            if "line_color" in properties:
                self.line_color_btn.set_color(QColor(properties["line_color"]))
            if "fill_color" in properties:
                self.fill_color_btn.set_color(QColor(properties["fill_color"]))
            if "line_width" in properties:
                self.line_width_spin.setValue(properties["line_width"])
            if "line_style" in properties:
                self.set_line_style(properties["line_style"])
            if "fill_enabled" in properties:
                self.fill_checkbox.setChecked(properties["fill_enabled"])
        finally:
            # 恢复信号
            self.line_color_btn.blockSignals(False)
            self.fill_color_btn.blockSignals(False)
            self.line_width_spin.blockSignals(False)
            self.line_style_combo.blockSignals(False)
            self.fill_checkbox.blockSignals(False)
            
    def set_line_style(self, style):
        """设置线条样式"""
        style_map = {
            "solid": "实线",
            "dash": "虚线",
            "dot": "点线",
            "dashdot": "点划线"
        }
        text = style_map.get(style, "实线")
        index = self.line_style_combo.findText(text)
        if index >= 0:
            self.line_style_combo.setCurrentIndex(index)


class FileToolBar(QToolBar):
    """文件工具栏"""
    
    # 信号定义
    new_file = pyqtSignal()
    open_file = pyqtSignal()
    save_file = pyqtSignal()
    save_as_file = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__("文件", parent)
        self.setMovable(False)
        self.setup_tools()
        
    def setup_tools(self):
        """设置工具"""
        # 文件操作
        actions = [
            ("新建", self.new_file.emit, "创建新文件"),
            ("打开", self.open_file.emit, "打开文件"),
            ("保存", self.save_file.emit, "保存文件"),
            ("另存为", self.save_as_file.emit, "另存为文件")
        ]
        
        for name, slot, tooltip in actions:
            btn = QPushButton(name)
            btn.setToolTip(tooltip)
            btn.clicked.connect(slot)
            self.addWidget(btn)
            
        self.addSeparator()
        
        # 清空画布
        clear_btn = QPushButton("清空")
        clear_btn.setToolTip("清空画布")
        self.addWidget(clear_btn)
        
        # 存储清空按钮的引用，以便主窗口连接信号
        self.clear_btn = clear_btn


class EditToolBar(QToolBar):
    """编辑工具栏"""
    
    # 信号定义
    undo = pyqtSignal()
    redo = pyqtSignal()
    delete_selected = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__("编辑", parent)
        self.setMovable(False)
        self.setup_tools()
        
    def setup_tools(self):
        """设置工具"""
        # 撤销重做
        self.undo_btn = QPushButton("撤销")
        self.undo_btn.setToolTip("撤销上一步操作")
        self.undo_btn.clicked.connect(self.undo.emit)
        self.undo_btn.setEnabled(False)
        self.addWidget(self.undo_btn)
        
        self.redo_btn = QPushButton("重做")
        self.redo_btn.setToolTip("重做上一步操作")
        self.redo_btn.clicked.connect(self.redo.emit)
        self.redo_btn.setEnabled(False)
        self.addWidget(self.redo_btn)
        
        self.addSeparator()
        
        # 删除
        delete_btn = QPushButton("删除")
        delete_btn.setToolTip("删除选中的图形")
        delete_btn.clicked.connect(self.delete_selected.emit)
        self.addWidget(delete_btn)
        
    def set_undo_enabled(self, enabled):
        """设置撤销按钮状态"""
        self.undo_btn.setEnabled(enabled)
        
    def set_redo_enabled(self, enabled):
        """设置重做按钮状态"""
        self.redo_btn.setEnabled(enabled)