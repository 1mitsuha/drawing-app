"""
工具栏实现
包含绘图工具和属性设置
"""

from PyQt6.QtWidgets import (QToolBar, QPushButton, QButtonGroup, QLabel, 
                             QSpinBox, QComboBox, QCheckBox, QWidget, QHBoxLayout,
                             QDoubleSpinBox, QColorDialog)
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QIcon, QColor, QPixmap
from .icons import get_toolbar_icon
from .color_button import ColorButton


class DrawingToolBar(QToolBar):
    """绘图工具栏"""
    
    # 信号定义
    tool_changed = pyqtSignal(str)           # 工具改变
    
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
        self.select_btn.setIcon(get_toolbar_icon('select'))
        self.select_btn.setCheckable(True)
        self.select_btn.setChecked(True)
        self.select_btn.setToolTip("选择和移动图形")
        self.tool_group.addButton(self.select_btn, 0)
        self.addWidget(self.select_btn)
        
        self.addSeparator()
        
        # 绘图工具
        tools = [
            ("直线", "draw_line", "绘制直线", "line"),
            ("矩形", "draw_rectangle", "绘制矩形", "rectangle"),
            ("圆形", "draw_circle", "绘制圆形", "circle"),
            ("椭圆", "draw_ellipse", "绘制椭圆", "ellipse"),
            ("曲线", "draw_curve", "绘制曲线", "curve"),
            ("多边形", "draw_polygon", "绘制多边形", "polygon")
        ]
        
        for i, (name, mode, tooltip, icon_name) in enumerate(tools, 1):
            btn = QPushButton(name)
            btn.setIcon(get_toolbar_icon(icon_name))
            btn.setCheckable(True)
            btn.setToolTip(tooltip)
            btn.mode = mode
            self.tool_group.addButton(btn, i)
            self.addWidget(btn)
            
        # 连接信号
        self.tool_group.buttonClicked.connect(self.on_tool_changed)
        

        
    def on_tool_changed(self, button):
        """工具改变事件"""
        if button == self.select_btn:
            mode = "select"
        else:
            mode = button.mode
        self.tool_changed.emit(mode)
        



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
            ("新建", self.new_file.emit, "创建新文件", "new"),
            ("打开", self.open_file.emit, "打开文件", "open"),
            ("保存", self.save_file.emit, "保存文件", "save"),
            ("另存为", self.save_as_file.emit, "另存为文件", "save")
        ]
        
        for name, slot, tooltip, icon_name in actions:
            btn = QPushButton(name)
            btn.setIcon(get_toolbar_icon(icon_name))
            btn.setToolTip(tooltip)
            btn.clicked.connect(slot)
            self.addWidget(btn)
            
        self.addSeparator()
        
        # 清空画布
        clear_btn = QPushButton("清空")
        clear_btn.setIcon(get_toolbar_icon('clear'))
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
        self.undo_btn.setIcon(get_toolbar_icon('undo'))
        self.undo_btn.setToolTip("撤销上一步操作")
        self.undo_btn.clicked.connect(self.undo.emit)
        self.undo_btn.setEnabled(False)
        self.addWidget(self.undo_btn)
        
        self.redo_btn = QPushButton("重做")
        self.redo_btn.setIcon(get_toolbar_icon('redo'))
        self.redo_btn.setToolTip("重做上一步操作")
        self.redo_btn.clicked.connect(self.redo.emit)
        self.redo_btn.setEnabled(False)
        self.addWidget(self.redo_btn)
        
        self.addSeparator()
        
        # 删除
        delete_btn = QPushButton("删除")
        delete_btn.setIcon(get_toolbar_icon('delete'))
        delete_btn.setToolTip("删除选中的图形")
        delete_btn.clicked.connect(self.delete_selected.emit)
        self.addWidget(delete_btn)
        
    def set_undo_enabled(self, enabled):
        """设置撤销按钮状态"""
        self.undo_btn.setEnabled(enabled)
        
    def set_redo_enabled(self, enabled):
        """设置重做按钮状态"""
        self.redo_btn.setEnabled(enabled)


class PropertyToolBar(QToolBar):
    """属性设置工具栏"""
    
    # 信号定义
    line_color_changed = pyqtSignal(QColor)
    line_width_changed = pyqtSignal(int)
    line_style_changed = pyqtSignal(str)
    fill_enabled_changed = pyqtSignal(bool)
    fill_color_changed = pyqtSignal(QColor)
    smoothness_changed = pyqtSignal(float)
    grid_toggled = pyqtSignal(bool)
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("属性设置")
        self.setMovable(False)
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
        
        self.addSeparator()
        
        # 曲线平滑度设置
        self.addWidget(QLabel("平滑度:"))
        self.smoothness_spin = QDoubleSpinBox()
        self.smoothness_spin.setRange(0.1, 1.0)
        self.smoothness_spin.setSingleStep(0.1)
        self.smoothness_spin.setValue(0.5)
        self.smoothness_spin.setDecimals(1)
        self.smoothness_spin.setToolTip("曲线平滑度 (0.1-1.0)")
        self.smoothness_spin.valueChanged.connect(self.smoothness_changed.emit)
        self.addWidget(self.smoothness_spin)
        
        self.addSeparator()
        
        # 网格设置
        grid_widget = QWidget()
        grid_layout = QHBoxLayout(grid_widget)
        grid_layout.setContentsMargins(4, 0, 4, 0)
        
        grid_icon = QLabel()
        grid_icon.setPixmap(get_toolbar_icon('grid').pixmap(16, 16))
        grid_layout.addWidget(grid_icon)
        
        self.grid_checkbox = QCheckBox("网格")
        self.grid_checkbox.setToolTip("显示/隐藏网格")
        self.grid_checkbox.toggled.connect(self.grid_toggled.emit)
        grid_layout.addWidget(self.grid_checkbox)
        
        self.addWidget(grid_widget)
        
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
            'line_color': self.line_color_btn.color,
            'line_width': self.line_width_spin.value(),
            'line_style': self.line_style_combo.currentText(),
            'fill_enabled': self.fill_checkbox.isChecked(),
            'fill_color': self.fill_color_btn.color,
            'smoothness': self.smoothness_spin.value(),
            'grid_enabled': self.grid_checkbox.isChecked()
        }