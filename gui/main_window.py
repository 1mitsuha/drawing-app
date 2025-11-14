"""
主窗口实现
整合所有组件，提供完整的用户界面
"""

import json
from PyQt6.QtWidgets import (QMainWindow, QVBoxLayout, QHBoxLayout, QGridLayout, QWidget, 
                            QStatusBar, QMenuBar, QFileDialog, QMessageBox,
                            QDockWidget, QTextEdit, QLabel, QSplitter, QToolBar,
                            QToolButton, QFrame, QMenu, QPushButton, QScrollArea,
                            QButtonGroup, QSpinBox, QComboBox, QCheckBox, QDoubleSpinBox,
                            QLayout, QSizePolicy)
from PyQt6.QtCore import Qt, QTimer, QRect, QSize, QPoint
from PyQt6.QtGui import QAction, QKeySequence, QColor, QImage, QPainter

from core.canvas import Canvas
from gui.layer_manager import LayerManager
from gui.property_panel import PropertyPanel as DetailedPropertyPanel
from gui.color_button import ColorButton
from gui.icons import get_toolbar_icon
from gui.styles import get_style
from core.raster import LineAlgorithm, SSAAFramebuffer


class FlowLayout(QLayout):
    """流式布局，支持自动换行"""
    
    def __init__(self, parent=None, margin=0, spacing=-1):
        super().__init__(parent)
        if parent is not None:
            self.setContentsMargins(margin, margin, margin, margin)
        self.setSpacing(spacing)
        self.item_list = []

    def __del__(self):
        item = self.takeAt(0)
        while item:
            item = self.takeAt(0)

    def addItem(self, item):
        self.item_list.append(item)

    def count(self):
        return len(self.item_list)

    def itemAt(self, index):
        if 0 <= index < len(self.item_list):
            return self.item_list[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self.item_list):
            return self.item_list.pop(index)
        return None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        height = self.do_layout(QRect(0, 0, width, 0), True)
        return height

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self.do_layout(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self.item_list:
            size = size.expandedTo(item.minimumSize())
        size += QSize(2 * self.contentsMargins().top(), 2 * self.contentsMargins().top())
        return size

    def do_layout(self, rect, test_only):
        x = rect.x()
        y = rect.y()
        line_height = 0
        spacing = self.spacing()

        for item in self.item_list:
            widget = item.widget()
            space_x = spacing + widget.style().layoutSpacing(
                QSizePolicy.ControlType.PushButton, QSizePolicy.ControlType.PushButton, Qt.Orientation.Horizontal)
            space_y = spacing + widget.style().layoutSpacing(
                QSizePolicy.ControlType.PushButton, QSizePolicy.ControlType.PushButton, Qt.Orientation.Vertical)
            
            next_x = x + item.sizeHint().width() + space_x
            if next_x - space_x > rect.right() and line_height > 0:
                x = rect.x()
                y = y + line_height + space_y
                next_x = x + item.sizeHint().width() + space_x
                line_height = 0

            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), item.sizeHint()))

            x = next_x
            line_height = max(line_height, item.sizeHint().height())

        return y + line_height - rect.y()


class PropertyPanel(QWidget):
    """属性面板"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        """设置界面"""
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)
        
        # 标题区域
        title_widget = QWidget()
        title_layout = QHBoxLayout(title_widget)
        title_layout.setContentsMargins(0, 0, 0, 0)
        
        title = QLabel("属性面板")
        title.setStyleSheet("""
            QLabel {
                font-weight: 600;
                font-size: 16px;
                color: #1e293b;
                padding: 8px 0;
            }
        """)
        title_layout.addWidget(title)
        title_layout.addStretch()
        
        layout.addWidget(title_widget)
        
        # 属性显示区域
        self.property_text = QTextEdit()
        self.property_text.setReadOnly(True)
        self.property_text.setMaximumHeight(220)
        self.property_text.setStyleSheet("""
            QTextEdit {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 12px;
                font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;
                font-size: 9pt;
                line-height: 1.4;
            }
            QTextEdit:focus {
                border-color: #3b82f6;
                outline: none;
            }
        """)
        layout.addWidget(self.property_text)
        
        # 分隔线
        separator = QWidget()
        separator.setFixedHeight(1)
        separator.setStyleSheet("background-color: #e2e8f0;")
        layout.addWidget(separator)
        
        # 说明文本
        help_title = QLabel("使用说明")
        help_title.setStyleSheet("""
            QLabel {
                font-weight: 600;
                font-size: 14px;
                color: #374151;
                margin: 8px 0 4px 0;
            }
        """)
        layout.addWidget(help_title)
        
        help_text = QLabel("""• 选择工具：点击图形进行选择和拖动
• 绘图工具：选择工具后在画布上绘制
• 多边形：左键添加点，右键完成绘制
• 删除：选中图形后按Delete键或点击删除按钮
• 网格：勾选网格复选框显示辅助网格
• 快捷键：Esc取消当前操作""")
        help_text.setWordWrap(True)
        help_text.setStyleSheet("""
            QLabel {
                padding: 12px;
                background-color: #f1f5f9;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                color: #475569;
                font-size: 9pt;
                line-height: 1.5;
            }
        """)
        layout.addWidget(help_text)
        
        layout.addStretch()
        
    def update_properties(self, shape):
        """更新属性显示"""
        if shape:
            props = shape.get_properties()
            
            # 获取图形类型的中文名称
            shape_names = {
                'Line': '直线',
                'Rectangle': '矩形',
                'Circle': '圆形',
                'Ellipse': '椭圆',
                'Curve': '曲线',
                'Polygon': '多边形'
            }
            shape_type = shape_names.get(shape.__class__.__name__, shape.__class__.__name__)
            
            # 格式化颜色显示
            line_color = props['line_color']
            fill_color = props['fill_color']
            
            # 构建HTML格式的属性文本 - 采用网格布局
            html_text = f"""
<div style="font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif; padding: 8px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 8px 12px; border-radius: 6px; margin-bottom: 12px; text-align: center;">
        <h3 style="margin: 0; font-size: 13px; font-weight: 600;">📐 {shape_type} 属性</h3>
    </div>
    
    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 12px;">
        <div style="background: #f8fafc; padding: 6px 8px; border-radius: 4px; border-left: 3px solid #3b82f6;">
            <div style="font-size: 10px; color: #64748b; font-weight: 500; margin-bottom: 2px;">线条颜色</div>
            <div style="display: flex; align-items: center; font-size: 11px; color: #334155;">
                <span style="display: inline-block; width: 14px; height: 14px; background-color: {line_color}; border: 1px solid #ccc; border-radius: 2px; margin-right: 4px;"></span>
                {line_color}
            </div>
        </div>
        
        <div style="background: #f8fafc; padding: 6px 8px; border-radius: 4px; border-left: 3px solid #10b981;">
            <div style="font-size: 10px; color: #64748b; font-weight: 500; margin-bottom: 2px;">填充颜色</div>
            <div style="display: flex; align-items: center; font-size: 11px; color: #334155;">
                <span style="display: inline-block; width: 14px; height: 14px; background-color: {fill_color}; border: 1px solid #ccc; border-radius: 2px; margin-right: 4px;"></span>
                {fill_color}
            </div>
        </div>
        
        <div style="background: #f8fafc; padding: 6px 8px; border-radius: 4px; border-left: 3px solid #f59e0b;">
            <div style="font-size: 10px; color: #64748b; font-weight: 500; margin-bottom: 2px;">线条宽度</div>
            <div style="font-size: 11px; color: #334155; font-weight: 600;">{props['line_width']} px</div>
        </div>
        
        <div style="background: #f8fafc; padding: 6px 8px; border-radius: 4px; border-left: 3px solid #8b5cf6;">
            <div style="font-size: 10px; color: #64748b; font-weight: 500; margin-bottom: 2px;">线条样式</div>
            <div style="font-size: 11px; color: #334155; font-weight: 600;">{props['line_style']}</div>
        </div>
        
        <div style="background: #f8fafc; padding: 6px 8px; border-radius: 4px; border-left: 3px solid #ef4444;">
            <div style="font-size: 10px; color: #64748b; font-weight: 500; margin-bottom: 2px;">填充启用</div>
            <div style="font-size: 11px; color: #334155; font-weight: 600;">{'✓ 是' if props['fill_enabled'] else '✗ 否'}</div>
        </div>
    </div>
"""
            
            # 添加特定属性
            if hasattr(shape, 'start_point') and hasattr(shape, 'end_point'):
                html_text += f"""
    <div style="background: #fff7ed; padding: 8px; border-radius: 4px; border-left: 3px solid #f97316;">
        <div style="font-size: 10px; color: #64748b; font-weight: 500; margin-bottom: 4px;">📍 位置信息</div>
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 6px;">
            <div style="font-size: 11px; color: #334155;">
                <span style="color: #64748b;">起点:</span> ({shape.start_point.x():.1f}, {shape.start_point.y():.1f})
            </div>
            <div style="font-size: 11px; color: #334155;">
                <span style="color: #64748b;">终点:</span> ({shape.end_point.x():.1f}, {shape.end_point.y():.1f})
            </div>
        </div>
    </div>
"""
            elif hasattr(shape, 'center') and hasattr(shape, 'radius'):
                html_text += f"""
    <div style="background: #fff7ed; padding: 8px; border-radius: 4px; border-left: 3px solid #f97316;">
        <div style="font-size: 10px; color: #64748b; font-weight: 500; margin-bottom: 4px;">📍 几何信息</div>
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 6px;">
            <div style="font-size: 11px; color: #334155;">
                <span style="color: #64748b;">中心:</span> ({shape.center.x():.1f}, {shape.center.y():.1f})
            </div>
            <div style="font-size: 11px; color: #334155;">
                <span style="color: #64748b;">半径:</span> {shape.radius:.1f} px
            </div>
        </div>
    </div>
"""
            elif hasattr(shape, 'points'):
                html_text += f"""
    <div style="background: #fff7ed; padding: 8px; border-radius: 4px; border-left: 3px solid #f97316;">
        <div style="font-size: 10px; color: #64748b; font-weight: 500; margin-bottom: 4px;">📍 几何信息</div>
        <div style="font-size: 11px; color: #334155;">
            <span style="color: #64748b;">顶点数:</span> {len(shape.points)}
        </div>
    </div>
"""
            
            html_text += """
</div>
"""
            
            self.property_text.setHtml(html_text)
        else:
            self.property_text.setHtml("""
<div style="font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif; text-align: center; color: #64748b; padding: 20px;">
    <p style="margin: 0; font-size: 14px;">🔍 未选中任何图形</p>
    <p style="margin: 8px 0 0 0; font-size: 12px;">点击画布上的图形查看其属性</p>
</div>
""")


class MainWindow(QMainWindow):
    """主窗口类"""
    
    def __init__(self):
        super().__init__()
        self.current_file = None
        self.setup_ui()
        self.setup_connections()
        self.setup_undo_redo()
        
        # 保存初始状态到撤销栈
        QTimer.singleShot(100, self.save_initial_state)
        
    def setup_dock_widgets(self):
        """设置停靠窗口"""
        # 图层管理器停靠窗口
        self.layer_dock = QDockWidget("图层管理", self)
        self.layer_manager = LayerManager()
        self.layer_dock.setWidget(self.layer_manager)
        self.layer_dock.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | 
                                       Qt.DockWidgetArea.RightDockWidgetArea)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.layer_dock)
        
        # 将图层管理器设置到画布
        self.canvas.set_layer_manager(self.layer_manager)
        # 将画布设置到图层管理器（用于删除图层时删除图形）
        self.layer_manager.set_canvas(self.canvas)
        
        # 详细属性面板停靠窗口
        self.detailed_property_dock = QDockWidget("详细属性", self)
        self.detailed_property_panel = DetailedPropertyPanel()
        self.detailed_property_dock.setWidget(self.detailed_property_panel)
        self.detailed_property_dock.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | 
                                                   Qt.DockWidgetArea.RightDockWidgetArea)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.detailed_property_dock)
        
        # 设置停靠窗口的初始状态
        self.tabifyDockWidget(self.layer_dock, self.detailed_property_dock)
        self.layer_dock.raise_()  # 默认显示图层管理器
        
    def setup_ui(self):
        """设置用户界面"""
        self.setWindowTitle("绘图系统 - 专业版")
        self.setGeometry(100, 100, 1400, 900)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建垂直分割器（菜单栏和画布区域）
        main_splitter = QSplitter(Qt.Orientation.Vertical)
        main_layout.addWidget(main_splitter)
        
        # 创建菜单按钮区域
        menu_widget = self.create_menu_widget()
        main_splitter.addWidget(menu_widget)
        
        # 创建水平分割器（画布和右侧面板）
        content_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.addWidget(content_splitter)
        
        # 创建画布（稍后设置图层管理器）
        self.canvas = Canvas()
        self.canvas.set_main_window(self)  # 设置主窗口引用，用于撤销功能
        content_splitter.addWidget(self.canvas)
        
        # 创建右侧面板容器
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建简单属性面板（保持兼容性）
        self.property_panel = PropertyPanel()
        right_layout.addWidget(self.property_panel)
        
        content_splitter.addWidget(right_panel)
        
        # 设置水平分割器比例
        content_splitter.setStretchFactor(0, 3)  # 画布占3/4
        content_splitter.setStretchFactor(1, 1)  # 右侧面板占1/4
        
        # 设置垂直分割器比例和大小
        main_splitter.setStretchFactor(0, 0)  # 菜单栏固定
        main_splitter.setStretchFactor(1, 1)  # 画布区域自适应
        main_splitter.setSizes([160, 700])  # 初始高度：菜单栏160px，画布区域700px
        
        # 创建停靠窗口
        self.setup_dock_widgets()
        
        # 创建菜单栏
        self.setup_menus()
        
        # 创建状态栏
        self.setup_statusbar()
        
        # 应用现代化样式
        self.setStyleSheet(get_style())
        
    def create_menu_widget(self):
        """创建菜单区域部件"""
        menu_widget = QWidget()
        menu_widget.setStyleSheet("""
            QWidget {
                background-color: #f8fafc;
                border-bottom: 2px solid #e2e8f0;
            }
        """)
        
        main_menu_layout = QVBoxLayout(menu_widget)
        main_menu_layout.setSpacing(8)
        main_menu_layout.setContentsMargins(8, 8, 8, 8)
        
        # 创建水平布局容器
        h_layout = QHBoxLayout()
        h_layout.setSpacing(8)
        
        # 文件操作组
        file_group = self.create_button_group("文件", [
            ("新建", "new", self.new_file),
            ("打开", "open", self.open_file),
            ("保存", "save", self.save_file),
            ("另存为", "save", self.save_as_file),
            ("画布设置", "grid", self.canvas_settings),
            ("清空", "clear", self.clear_canvas)
        ])
        h_layout.addWidget(file_group)
        
        # 编辑操作组
        edit_group = self.create_button_group("编辑", [
            ("撤销", "undo", self.undo),
            ("删除", "delete", self.delete_selected),
            ("恢复默认", "reset", self.reset_to_default)
        ])
        h_layout.addWidget(edit_group)
        
        # 特色功能组
        feature_group = self.create_button_group("特色功能", [
            ("复制", "copy", self.duplicate_shape),
            ("对齐", "align", self.show_align_menu),
            ("吸附网格", "snap", self.toggle_snap_to_grid),
            ("锁定", "lock", self.toggle_shape_lock),
            ("导出选区", "export", self.export_selection)
        ])
        h_layout.addWidget(feature_group)
        
        # 绘图工具组
        drawing_group = self.create_drawing_tools_group()
        h_layout.addWidget(drawing_group)
        
        # 属性设置组
        property_group = self.create_property_controls_group()
        h_layout.addWidget(property_group)

        # 光栅算法设置组
        raster_group = self.create_raster_controls_group()
        h_layout.addWidget(raster_group)
        
        h_layout.addStretch()
        
        main_menu_layout.addLayout(h_layout)
        
        return menu_widget
        
    def setup_menu_buttons(self, main_layout):
        """设置菜单按钮区域"""
        # 创建滚动区域容器
        scroll_area = QScrollArea()
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setWidgetResizable(True)
        scroll_area.setMinimumHeight(120)  # 增加最小高度以容纳更大的按钮
        scroll_area.setMaximumHeight(140)  # 增加最大高度
        
        # 创建菜单按钮容器
        menu_container = QWidget()
        menu_container.setStyleSheet("""
            QWidget {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
            }
        """)
        
        # 使用流式布局
        menu_layout = self.create_flow_layout()
        menu_container.setLayout(menu_layout)
        
        # 文件操作组
        file_group = self.create_button_group("文件操作", [
            ("新建", "new", self.new_file),
            ("打开", "open", self.open_file),
            ("保存", "save", self.save_file),
            ("另存为", "save", self.save_as_file),
            ("画布设置", "grid", self.canvas_settings),
            ("清空", "clear", self.clear_canvas)
        ])
        menu_layout.addWidget(file_group)
        
        # 编辑操作组
        edit_group = self.create_button_group("编辑操作", [
            ("撤销", "undo", self.undo),
            ("删除", "delete", self.delete_selected)
        ])
        menu_layout.addWidget(edit_group)
        
        # 绘图工具组
        drawing_group = self.create_drawing_tools_group()
        menu_layout.addWidget(drawing_group)
        
        # 属性设置组
        property_group = self.create_property_controls_group()
        menu_layout.addWidget(property_group)
        
        scroll_area.setWidget(menu_container)
        main_layout.addWidget(scroll_area)
        
    def create_flow_layout(self):
        """创建流式布局"""
        layout = FlowLayout()
        layout.setSpacing(10)  # 增加间距，使布局更舒适
        layout.setContentsMargins(12, 8, 12, 8)  # 增加边距
        return layout
        
    def create_button_group(self, title, buttons):
        """创建按钮组（使用网格布局）"""
        group = QWidget()
        group_layout = QVBoxLayout(group)
        group_layout.setSpacing(6)
        group_layout.setContentsMargins(8, 6, 8, 6)
        
        # 标题
        title_label = QLabel(title)
        title_label.setStyleSheet("""
            QLabel {
                font-weight: 600;
                font-size: 11px;
                color: #374151;
                margin-bottom: 3px;
            }
        """)
        group_layout.addWidget(title_label)
        
        # 使用网格布局排列按钮（每行3个）
        button_grid = QGridLayout()
        button_grid.setSpacing(4)
        button_grid.setContentsMargins(0, 0, 0, 0)
        
        cols = 3
        for i, (name, icon_name, slot) in enumerate(buttons):
            row = i // cols
            col = i % cols
            
            btn = QPushButton(name)
            btn.setIcon(get_toolbar_icon(icon_name))
            btn.setIconSize(QSize(16, 16))
            btn.setFixedSize(62, 36)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #ffffff;
                    border: 1px solid #d1d5db;
                    border-radius: 4px;
                    padding: 2px 3px;
                    font-size: 8px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #f3f4f6;
                    border-color: #9ca3af;
                }
                QPushButton:pressed {
                    background-color: #e5e7eb;
                }
            """)
            btn.clicked.connect(slot)
            button_grid.addWidget(btn, row, col)
            
        group_layout.addLayout(button_grid)
        
        group.setStyleSheet("""
            QWidget {
                background-color: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 6px;
                margin: 2px;
                padding: 2px;
            }
        """)
        
        return group
        
    def create_drawing_tools_group(self):
        """创建绘图工具组"""
        group = QWidget()
        group_layout = QVBoxLayout(group)
        group_layout.setSpacing(3)
        group_layout.setContentsMargins(6, 4, 6, 4)
        
        # 标题
        title_label = QLabel("绘图工具")
        title_label.setStyleSheet("""
            QLabel {
                font-weight: 600;
                font-size: 9px;
                color: #374151;
                margin-bottom: 1px;
            }
        """)
        group_layout.addWidget(title_label)
        
        # 使用网格布局排列按钮（支持响应式）
        tools_grid = QGridLayout()
        tools_grid.setSpacing(2)
        tools_grid.setContentsMargins(0, 0, 0, 0)
        
        # 创建工具按钮组（互斥）
        self.tool_button_group = QButtonGroup(self)
        self.tool_button_group.setExclusive(True)
        
        tools = [
            ("选择", "select", "select"),
            ("直线", "line", "draw_line"),
            ("矩形", "rectangle", "draw_rectangle"),
            ("圆角矩形", "rounded_rectangle", "draw_rounded_rectangle"),
            ("圆形", "circle", "draw_circle"),
            ("椭圆", "ellipse", "draw_ellipse"),
            ("三角形", "triangle", "draw_triangle"),
            ("五边形", "pentagon", "draw_pentagon"),
            ("六边形", "hexagon", "draw_hexagon"),
            ("五角星", "star", "draw_star"),
            ("画笔", "curve", "draw_curve"),
            ("贝塞尔", "bezier", "draw_bezier"),
            ("多边形", "polygon", "draw_polygon"),
            ("文本", "text", "draw_text")
        ]
        
        # 动态计算列数：根据按钮数量和大小，最少2行
        # 14个按钮：7列2行 或 8列2行 或 更多列1行
        cols = 7
        for i, (name, icon_name, mode) in enumerate(tools):
            row = i // cols
            col = i % cols
            
            btn = QPushButton(name)
            btn.setIcon(get_toolbar_icon(icon_name))
            btn.setIconSize(QSize(14, 14))
            btn.setCheckable(True)
            btn.setFixedSize(56, 32)
            btn.mode = mode
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #ffffff;
                    border: 1px solid #d1d5db;
                    border-radius: 4px;
                    padding: 2px 3px;
                    font-size: 8px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #f3f4f6;
                    border-color: #9ca3af;
                }
                QPushButton:checked {
                    background-color: #3b82f6;
                    color: white;
                    border-color: #2563eb;
                }
            """)
            
            if i == 0:  # 默认选中选择工具
                btn.setChecked(True)
                
            self.tool_button_group.addButton(btn, i)
            tools_grid.addWidget(btn, row, col)
            
        group_layout.addLayout(tools_grid)
        
        # 连接信号
        self.tool_button_group.buttonClicked.connect(self.on_drawing_tool_changed)
        
        group.setStyleSheet("""
            QWidget {
                background-color: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 6px;
                margin: 2px;
                padding: 2px;
            }
        """)
        
        return group
        
    def create_property_controls_group(self):
        """创建属性控制组"""
        group = QWidget()
        group_layout = QVBoxLayout(group)
        group_layout.setSpacing(4)  # 增加间距
        group_layout.setContentsMargins(8, 6, 8, 6)  # 增加边距
        
        # 标题
        title_label = QLabel("属性设置")
        title_label.setStyleSheet("""
            QLabel {
                font-weight: 600;
                font-size: 10px;
                color: #374151;
                margin-bottom: 3px;
            }
        """)
        group_layout.addWidget(title_label)
        
        # 使用多行布局以提供更多空间
        # 第一行：线条属性
        row1_layout = QHBoxLayout()
        row1_layout.setSpacing(6)
        
        # 添加标签
        line_color_label = QLabel("线:")
        line_color_label.setFixedWidth(28)
        line_color_label.setStyleSheet("font-size: 10px; font-weight: 500;")
        row1_layout.addWidget(line_color_label)
        
        # 线条颜色
        self.line_color_btn = ColorButton(QColor("#000000"))
        self.line_color_btn.setFixedSize(40, 32)
        self.line_color_btn.setToolTip("线条颜色")
        row1_layout.addWidget(self.line_color_btn)
        
        # 线宽标签
        line_width_label = QLabel("粗:")
        line_width_label.setFixedWidth(28)
        line_width_label.setStyleSheet("font-size: 10px; font-weight: 500;")
        row1_layout.addWidget(line_width_label)
        
        # 线宽
        self.line_width_spin = QSpinBox()
        self.line_width_spin.setRange(1, 20)
        self.line_width_spin.setValue(2)
        self.line_width_spin.setFixedSize(55, 32)
        self.line_width_spin.setStyleSheet("font-size: 10px;")
        self.line_width_spin.setToolTip("线条宽度")
        row1_layout.addWidget(self.line_width_spin)
        
        # 线条样式
        self.line_style_combo = QComboBox()
        self.line_style_combo.addItems(["实线", "虚线", "点线", "点划线"])
        self.line_style_combo.setFixedSize(70, 32)
        self.line_style_combo.setStyleSheet("font-size: 10px;")
        self.line_style_combo.setToolTip("线条样式")
        row1_layout.addWidget(self.line_style_combo)
        
        # 添加弹性空间
        row1_layout.addStretch()
        
        group_layout.addLayout(row1_layout)
        
        # 第二行：填充和平滑度
        row2_layout = QHBoxLayout()
        row2_layout.setSpacing(6)
        
        # 填充启用
        self.fill_checkbox = QCheckBox("填充")
        self.fill_checkbox.setFixedHeight(32)
        self.fill_checkbox.setStyleSheet("font-size: 10px;")
        row2_layout.addWidget(self.fill_checkbox)
        
        # 填充颜色（紧跟填充复选框）
        self.fill_color_btn = ColorButton(QColor("#ffffff"))
        self.fill_color_btn.setFixedSize(40, 32)
        self.fill_color_btn.setEnabled(False)
        self.fill_color_btn.setToolTip("填充颜色")
        row2_layout.addWidget(self.fill_color_btn)
        
        # 平滑度标签
        smoothness_label = QLabel("平滑度:")
        smoothness_label.setFixedWidth(50)
        smoothness_label.setStyleSheet("font-size: 10px; font-weight: 500;")
        row2_layout.addWidget(smoothness_label)
        
        # 平滑度
        self.smoothness_spin = QDoubleSpinBox()
        self.smoothness_spin.setRange(0.1, 1.0)
        self.smoothness_spin.setSingleStep(0.1)
        self.smoothness_spin.setValue(0.5)
        self.smoothness_spin.setDecimals(1)
        self.smoothness_spin.setFixedSize(60, 32)
        self.smoothness_spin.setStyleSheet("font-size: 10px;")
        self.smoothness_spin.setToolTip("平滑度(用于曲线)")
        row2_layout.addWidget(self.smoothness_spin)
        
        # 网格
        self.grid_checkbox = QCheckBox("网格")
        self.grid_checkbox.setFixedHeight(32)
        self.grid_checkbox.setStyleSheet("font-size: 10px;")
        row2_layout.addWidget(self.grid_checkbox)
        
        # 添加弹性空间
        row2_layout.addStretch()
        
        group_layout.addLayout(row2_layout)
        
        # 第三行：画笔和文本属性
        row3_layout = QHBoxLayout()
        row3_layout.setSpacing(6)
        
        # 画笔类型标签
        brush_label = QLabel("笔:")
        brush_label.setFixedWidth(28)
        brush_label.setStyleSheet("font-size: 10px; font-weight: 500;")
        row3_layout.addWidget(brush_label)
        
        # 画笔类型选择
        self.brush_type_combo = QComboBox()
        self.brush_type_combo.addItems(["铅笔", "钢笔", "毛笔"])
        self.brush_type_combo.setFixedSize(70, 32)
        self.brush_type_combo.setStyleSheet("font-size: 10px;")
        self.brush_type_combo.setToolTip("画笔类型（用于画笔工具）")
        row3_layout.addWidget(self.brush_type_combo)
        
        # 字体选择
        self.font_combo = QComboBox()
        self.font_combo.addItems(["微软雅黑", "宋体", "黑体", "楷体", "Arial"])
        self.font_combo.setFixedSize(90, 32)
        self.font_combo.setStyleSheet("font-size: 10px;")
        self.font_combo.setToolTip("字体")
        row3_layout.addWidget(self.font_combo)
        
        # 字体大小标签
        font_size_label = QLabel("号:")
        font_size_label.setFixedWidth(28)
        font_size_label.setStyleSheet("font-size: 10px; font-weight: 500;")
        row3_layout.addWidget(font_size_label)
        
        # 字体大小
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(8, 72)
        self.font_size_spin.setValue(16)
        self.font_size_spin.setFixedSize(50, 32)
        self.font_size_spin.setStyleSheet("font-size: 10px;")
        self.font_size_spin.setToolTip("字体大小")
        row3_layout.addWidget(self.font_size_spin)
        
        # 文本颜色
        self.text_color_btn = ColorButton(QColor("#000000"))
        self.text_color_btn.setFixedSize(40, 32)
        self.text_color_btn.setToolTip("文本颜色")
        row3_layout.addWidget(self.text_color_btn)
        
        # 添加弹性空间
        row3_layout.addStretch()
        
        group_layout.addLayout(row3_layout)
        
        # 连接信号
        self.line_color_btn.color_changed.connect(self.on_line_color_changed)
        self.line_width_spin.valueChanged.connect(self.on_line_width_changed)
        self.line_style_combo.currentTextChanged.connect(self.on_line_style_changed)
        self.fill_checkbox.toggled.connect(self.on_fill_enabled_changed)
        self.fill_checkbox.toggled.connect(self.fill_color_btn.setEnabled)
        self.fill_color_btn.color_changed.connect(self.on_fill_color_changed)
        self.smoothness_spin.valueChanged.connect(self.on_smoothness_changed)
        self.grid_checkbox.toggled.connect(self.on_grid_toggled)
        self.brush_type_combo.currentTextChanged.connect(self.on_brush_type_changed)
        self.font_combo.currentTextChanged.connect(self.on_font_family_changed)
        self.font_size_spin.valueChanged.connect(self.on_font_size_changed)
        self.text_color_btn.color_changed.connect(self.on_text_color_changed)
        
        group.setStyleSheet("""
            QWidget {
                background-color: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 6px;
                margin: 2px;
                padding: 2px;
            }
        """)
        
        return group

    def create_raster_controls_group(self):
        """创建光栅算法控制组（线算法与抗锯齿）。"""
        group = QWidget()
        group_layout = QVBoxLayout(group)
        group_layout.setSpacing(4)
        group_layout.setContentsMargins(8, 6, 8, 6)

        title_label = QLabel("光栅化")
        title_label.setStyleSheet("""
            QLabel {
                font-weight: 600;
                font-size: 10px;
                color: #374151;
                margin-bottom: 3px;
            }
        """)
        group_layout.addWidget(title_label)

        row_layout = QHBoxLayout()
        row_layout.setSpacing(6)

        # 线算法选择
        algo_label = QLabel("线算法:")
        algo_label.setFixedWidth(48)
        algo_label.setStyleSheet("font-size: 10px; font-weight: 500;")
        row_layout.addWidget(algo_label)

        self.algo_combo = QComboBox()
        self.algo_combo.addItems(["Bresenham", "DDA", "Wu-AA"])  # 与 LineAlgorithm 对应
        self.algo_combo.setFixedSize(100, 32)
        self.algo_combo.setStyleSheet("font-size: 10px;")
        self.algo_combo.currentIndexChanged.connect(self.on_algo_changed)
        row_layout.addWidget(self.algo_combo)

        # 开关：使用光栅化
        self.raster_enable_checkbox = QCheckBox("启用")
        self.raster_enable_checkbox.setChecked(True)
        self.raster_enable_checkbox.setStyleSheet("font-size: 10px;")
        self.raster_enable_checkbox.toggled.connect(self.on_raster_enable_toggled)
        row_layout.addWidget(self.raster_enable_checkbox)

        group_layout.addLayout(row_layout)
        
        # 第二行：SSAA 反走样开关
        row2_layout = QHBoxLayout()
        row2_layout.setSpacing(6)
        
        ssaa_label = QLabel("反走样:")
        ssaa_label.setFixedWidth(48)
        ssaa_label.setStyleSheet("font-size: 10px; font-weight: 500;")
        row2_layout.addWidget(ssaa_label)
        
        self.ssaa_checkbox = QCheckBox("SSAA 2x")
        self.ssaa_checkbox.setChecked(False)
        self.ssaa_checkbox.setStyleSheet("font-size: 10px;")
        self.ssaa_checkbox.setToolTip("超采样反走样：提升边缘平滑度\n仅影响新绘制的图形，已有图形保持原状")
        self.ssaa_checkbox.toggled.connect(self.on_ssaa_toggled)
        row2_layout.addWidget(self.ssaa_checkbox)
        
        row2_layout.addStretch()
        
        group_layout.addLayout(row2_layout)

        group.setStyleSheet("""
            QWidget {
                background-color: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 6px;
                margin: 2px;
                padding: 2px;
            }
        """)

        return group

    def on_algo_changed(self, idx: int):
        """线段算法切换"""
        if idx == 0:
            self.canvas.line_algorithm = LineAlgorithm.BRESENHAM
        elif idx == 1:
            self.canvas.line_algorithm = LineAlgorithm.DDA
        else:
            self.canvas.line_algorithm = LineAlgorithm.WU_AA
        self.canvas.update()

    def on_raster_enable_toggled(self, enabled: bool):
        """切换是否使用光栅化总开关。"""
        self.canvas.use_rasterization = enabled
        self.canvas.update()
    
    def on_ssaa_toggled(self, checked: bool):
        """SSAA 反走样开关切换"""
        self.canvas.set_ssaa_enabled(checked)
        status = "已启用" if checked else "已禁用"
        self.statusbar.showMessage(f"SSAA 反走样{status}（仅影响新绘制的图形，已有图形保持原状）", 4000)
        
    def on_drawing_tool_changed(self, button):
        """绘图工具改变事件"""
        mode = button.mode
        self.canvas.set_drawing_mode(mode)
        
    def on_line_color_changed(self, color):
        """线条颜色改变"""
        self.canvas.set_line_color(color)
        
    def on_line_width_changed(self, width):
        """线条宽度改变"""
        self.canvas.set_line_width(width)
        
    def on_line_style_changed(self, text):
        """线条样式改变"""
        style_map = {
            "实线": "solid",
            "虚线": "dash", 
            "点线": "dot",
            "点划线": "dashdot"
        }
        style = style_map.get(text, "solid")
        self.canvas.set_line_style(style)
        
    def on_fill_enabled_changed(self, enabled):
        """填充启用改变"""
        self.canvas.set_fill_enabled(enabled)
        
    def on_fill_color_changed(self, color):
        """填充颜色改变"""
        self.canvas.set_fill_color(color)
        
    def on_smoothness_changed(self, value):
        """平滑度改变"""
        self.canvas.set_smoothness(value)
        
    def on_grid_toggled(self, enabled):
        """网格切换"""
        self.canvas.set_grid_enabled(enabled)
        
    def delete_selected(self):
        """删除选中的图形"""
        if hasattr(self.canvas, 'delete_selected_shape'):
            self.canvas.delete_selected_shape()
    
    def reset_to_default(self):
        """恢复默认设置"""
        reply = QMessageBox.question(
            self, 
            "确认恢复", 
            "确定要恢复所有设置到默认值吗？\n\n这将重置：\n• 线条颜色\n• 填充颜色\n• 线条宽度\n• 线条样式\n• 字体设置\n• 画笔类型\n• 平滑度\n\n（画布上的图形不会被清除）",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # 恢复Canvas默认设置
            self.canvas.current_line_color = QColor("#000000")
            self.canvas.current_fill_color = QColor("#ffffff")
            self.canvas.current_line_width = 2
            self.canvas.current_line_style = "solid"
            self.canvas.current_fill_enabled = False
            self.canvas.current_smoothness = 0.5
            
            # 恢复文本默认设置
            self.canvas.current_font_family = "Microsoft YaHei"
            self.canvas.current_font_size = 16
            self.canvas.current_text_color = QColor("#000000")
            
            # 恢复画笔默认设置
            self.canvas.current_brush_type = "pencil"
            
            # 更新UI控件
            self.line_color_btn.set_color(QColor("#000000"))
            self.fill_color_btn.set_color(QColor("#ffffff"))
            self.line_width_spin.setValue(2)
            self.line_style_combo.setCurrentText("实线")
            self.fill_checkbox.setChecked(False)
            self.smoothness_spin.setValue(0.5)
            
            # 更新字体UI
            if hasattr(self, 'font_combo'):
                self.font_combo.setCurrentText("Microsoft YaHei")
            if hasattr(self, 'font_size_spin'):
                self.font_size_spin.setValue(16)
            if hasattr(self, 'text_color_btn'):
                self.text_color_btn.set_color(QColor("#000000"))
            
            # 更新画笔类型UI
            if hasattr(self, 'brush_type_combo'):
                self.brush_type_combo.setCurrentIndex(0)  # pencil
            
            self.statusbar.showMessage("已恢复默认设置", 3000)
    
    # ==================== 特色功能实现 ====================
    
    def duplicate_shape(self):
        """快速复制选中的图形 - Ctrl+D"""
        if not self.canvas.selected_shape:
            self.statusbar.showMessage("❌ 请先选择一个图形", 2000)
            return
        
        # 保存当前状态（用于撤销）
        self.save_state()
        
        # 获取选中图形的数据
        shape_data = self.canvas.selected_shape.to_dict()
        
        # 导入create_shape_from_dict
        from core.shapes import create_shape_from_dict
        
        # 创建新图形
        new_shape = create_shape_from_dict(shape_data)
        
        # 偏移位置（向右下移动20像素）
        if hasattr(new_shape, 'move'):
            new_shape.move(20, 20)
        
        # 添加到画布
        self.canvas.shapes_list.append(new_shape)
        
        # 选中新图形
        self.canvas.selected_shape.selected = False
        self.canvas.selected_shape = new_shape
        new_shape.selected = True
        
        self.canvas.update()
        self.statusbar.showMessage("✓ 图形已复制（偏移20px）", 2000)
    
    def show_align_menu(self):
        """显示对齐菜单"""
        if not self.canvas.selected_shape:
            self.statusbar.showMessage("❌ 请先选择一个图形", 2000)
            return
        
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: white;
                border: 1px solid #ccc;
                padding: 5px;
            }
            QMenu::item {
                padding: 8px 30px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #e3f2fd;
            }
        """)
        
        menu.addAction("⬅️ 左对齐", lambda: self.align_shape('left'))
        menu.addAction("➡️ 右对齐", lambda: self.align_shape('right'))
        menu.addAction("⬆️ 顶部对齐", lambda: self.align_shape('top'))
        menu.addAction("⬇️ 底部对齐", lambda: self.align_shape('bottom'))
        menu.addAction("🎯 水平居中", lambda: self.align_shape('center_h'))
        menu.addAction("🎯 垂直居中", lambda: self.align_shape('center_v'))
        
        # 在鼠标位置显示菜单
        menu.exec(self.mapToGlobal(self.rect().center()))
    
    def align_shape(self, align_type):
        """对齐图形到画布"""
        if not self.canvas.selected_shape:
            return
        
        self.save_state()
        
        shape = self.canvas.selected_shape
        bounds = shape.get_bounds()
        canvas_width = self.canvas.width()
        canvas_height = self.canvas.height()
        
        if align_type == 'left':
            dx = -bounds.x()
            shape.move(dx, 0)
            msg = "已左对齐"
        elif align_type == 'right':
            dx = canvas_width - bounds.right()
            shape.move(dx, 0)
            msg = "已右对齐"
        elif align_type == 'top':
            dy = -bounds.y()
            shape.move(0, dy)
            msg = "已顶部对齐"
        elif align_type == 'bottom':
            dy = canvas_height - bounds.bottom()
            shape.move(0, dy)
            msg = "已底部对齐"
        elif align_type == 'center_h':
            dx = (canvas_width - bounds.width()) / 2 - bounds.x()
            shape.move(dx, 0)
            msg = "已水平居中"
        elif align_type == 'center_v':
            dy = (canvas_height - bounds.height()) / 2 - bounds.y()
            shape.move(0, dy)
            msg = "已垂直居中"
        
        self.canvas.update()
        self.statusbar.showMessage(f"✓ {msg}", 2000)
    
    def toggle_snap_to_grid(self):
        """切换吸附到网格功能"""
        if not hasattr(self.canvas, 'snap_to_grid'):
            self.canvas.snap_to_grid = False
        
        self.canvas.snap_to_grid = not self.canvas.snap_to_grid
        
        if self.canvas.snap_to_grid:
            # 确保网格已启用
            if not self.canvas.grid_enabled:
                self.canvas.set_grid_enabled(True)
            self.statusbar.showMessage("✓ 吸附到网格：已开启（网格大小20px）", 3000)
        else:
            self.statusbar.showMessage("✓ 吸附到网格：已关闭", 3000)
    
    def toggle_shape_lock(self):
        """切换图形锁定状态"""
        if not self.canvas.selected_shape:
            self.statusbar.showMessage("❌ 请先选择一个图形", 2000)
            return
        
        shape = self.canvas.selected_shape
        
        # 添加锁定属性
        if not hasattr(shape, 'position_locked'):
            shape.position_locked = False
        
        shape.position_locked = not shape.position_locked
        
        if shape.position_locked:
            self.statusbar.showMessage("🔒 图形已锁定位置（仍可选中和删除）", 3000)
        else:
            self.statusbar.showMessage("🔓 图形位置已解锁", 3000)
        
        self.canvas.update()
    
    def export_selection(self):
        """导出选中的图形为PNG（支持光栅化）"""
        if not self.canvas.selected_shape:
            self.statusbar.showMessage("❌ 请先选择一个图形", 2000)
            return
        
        # 选择保存路径
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出选中图形", "", "PNG图片 (*.png)"
        )
        
        if not file_path:
            return
        
        if not file_path.lower().endswith('.png'):
            file_path += '.png'
        
        try:
            # 获取图形边界
            bounds = self.canvas.selected_shape.get_bounds()
            
            # 添加边距
            margin = 20
            bounds = bounds.adjusted(-margin, -margin, margin, margin)
            
            # 创建图像
            from PyQt6.QtGui import QImage, QPainter
            image = QImage(int(bounds.width()), int(bounds.height()), 
                          QImage.Format.Format_ARGB32)
            image.fill(Qt.GlobalColor.white)
            
            # 绘制
            painter = QPainter(image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            
            # 平移坐标系
            painter.translate(-bounds.x(), -bounds.y())
            
            # 检查图形是否需要光栅化
            if getattr(self.canvas.selected_shape, 'use_rasterization', False):
                # 光栅化路径：使用光栅化管线
                use_ssaa = getattr(self.canvas.selected_shape, 'use_ssaa', False)
                
                # 确保帧缓冲尺寸正确
                self.canvas._ensure_framebuffer_size()
                
                # 渲染到帧缓冲
                self.canvas._rasterize_shapes_to_framebuffer(
                    [self.canvas.selected_shape], 
                    use_ssaa=use_ssaa
                )
                
                # 从帧缓冲绘制到导出图像
                if use_ssaa:
                    self.canvas.framebuffer_ssaa.draw_image_downsampled(painter)
                else:
                    self.canvas.framebuffer_normal.draw_image(painter)
            else:
                # 传统路径：直接绘制
                self.canvas.selected_shape.draw(painter)
            
            painter.end()
            
            # 保存
            success = image.save(file_path, 'PNG')
            
            if success:
                self.statusbar.showMessage(f"✓ 已导出选中图形: {file_path}", 3000)
            else:
                raise Exception("保存失败")
                
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导出失败: {str(e)}")
        
    def setup_menus(self):
        """设置菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        new_action = QAction("新建", self)
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.triggered.connect(self.new_file)
        file_menu.addAction(new_action)
        
        open_action = QAction("打开", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self.open_file)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        save_action = QAction("保存", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self.save_file)
        file_menu.addAction(save_action)
        
        save_as_action = QAction("另存为", self)
        save_as_action.setShortcut(QKeySequence.StandardKey.SaveAs)
        save_as_action.triggered.connect(self.save_as_file)
        file_menu.addAction(save_as_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出", self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = menubar.addMenu("编辑")
        
        undo_action = QAction("撤销", self)
        undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        undo_action.triggered.connect(self.undo)
        edit_menu.addAction(undo_action)
        
        edit_menu.addSeparator()
        
        delete_action = QAction("删除", self)
        delete_action.setShortcut(QKeySequence.StandardKey.Delete)
        delete_action.triggered.connect(self.canvas.delete_selected_shape)
        edit_menu.addAction(delete_action)
        
        # 添加特色功能快捷键
        duplicate_action = QAction("复制图形", self)
        duplicate_action.setShortcut("Ctrl+D")
        duplicate_action.triggered.connect(self.duplicate_shape)
        edit_menu.addAction(duplicate_action)
        
        clear_action = QAction("清空画布", self)
        clear_action.triggered.connect(self.clear_canvas)
        edit_menu.addAction(clear_action)
        
        # 视图菜单
        view_menu = menubar.addMenu("视图")
        
        # 停靠窗口显示控制
        view_menu.addAction(self.layer_dock.toggleViewAction())
        view_menu.addAction(self.detailed_property_dock.toggleViewAction())
        
        view_menu.addSeparator()
        
        # 重置布局
        reset_layout_action = QAction("重置布局", self)
        reset_layout_action.triggered.connect(self.reset_layout)
        view_menu.addAction(reset_layout_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        
        about_action = QAction("关于", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
    def setup_statusbar(self):
        """设置状态栏"""
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        
        # 坐标显示
        self.coord_label = QLabel("坐标: (0, 0)")
        self.statusbar.addWidget(self.coord_label)
        
        # 模式显示
        self.mode_label = QLabel("模式: 选择")
        self.statusbar.addPermanentWidget(self.mode_label)
        
    def setup_connections(self):
        """设置信号连接"""
        # 画布信号
        self.canvas.shape_selected.connect(self.on_shape_selected)
        self.canvas.shape_deselected.connect(self.on_shape_deselected)
        self.canvas.canvas_clicked.connect(self.on_canvas_clicked)
        
        # 图层管理器信号
        self.layer_manager.layer_added.connect(self.on_layer_added)
        self.layer_manager.layer_removed.connect(self.on_layer_removed)
        self.layer_manager.layer_visibility_changed.connect(self.on_layer_visibility_changed)
        self.layer_manager.layer_lock_changed.connect(self.on_layer_lock_changed)
        self.layer_manager.active_layer_changed.connect(self.on_active_layer_changed)
        
        # 详细属性面板信号
        self.detailed_property_panel.property_changed.connect(self.on_detailed_property_changed)
        
    def setup_undo_redo(self):
        """设置撤销功能"""
        self.undo_stack = []
        self.max_undo_steps = 50
        
    def save_initial_state(self):
        """保存初始状态（程序启动时调用一次）"""
        state = self.canvas.get_shapes_data()
        self.undo_stack.append(state)
        self.statusbar.showMessage("就绪 - 可以开始绘图了", 2000)
    
    def save_state(self):
        """保存当前状态到撤销栈（每次操作后自动调用）"""
        try:
            # 获取当前状态
            current_state = self.canvas.get_shapes_data()
            
            # 转换为字符串进行比较（避免列表引用问题）
            import json
            current_state_str = json.dumps(current_state, sort_keys=True)
            
            # 检查是否与上一个状态相同（避免重复保存）
            if self.undo_stack:
                last_state_str = json.dumps(self.undo_stack[-1], sort_keys=True)
                if last_state_str == current_state_str:
                    return
            
            # 添加到撤销栈
            self.undo_stack.append(current_state)
            
            # 限制撤销栈大小
            if len(self.undo_stack) > self.max_undo_steps:
                self.undo_stack.pop(0)
            
            # 调试信息
            print(f"[撤销] 已保存状态，当前栈大小: {len(self.undo_stack)}, 图形数量: {len(current_state)}")
        except Exception as e:
            print(f"[撤销] 保存状态失败: {e}")
        
    def undo(self):
        """撤销操作 - Ctrl+Z
        
        撤销上一步操作，恢复到之前的状态
        """
        try:
            print(f"[撤销] 当前栈大小: {len(self.undo_stack)}")
            
            # 需要至少2个状态才能撤销（当前状态 + 历史状态）
            if len(self.undo_stack) < 2:
                self.statusbar.showMessage("❌ 没有可撤销的操作", 2000)
                print(f"[撤销] 栈大小不足，无法撤销")
                return
            
            # 移除当前状态
            current = self.undo_stack.pop()
            print(f"[撤销] 移除当前状态，图形数: {len(current)}")
            
            # 获取上一个状态（现在是undo_stack的最后一个）
            previous_state = self.undo_stack[-1]
            print(f"[撤销] 恢复到上一状态，图形数: {len(previous_state)}")
            
            # 恢复上一个状态
            self.canvas.load_shapes_data(previous_state)
            
            # 显示提示
            remaining = len(self.undo_stack) - 1
            self.statusbar.showMessage(f"✓ 已撤销 (剩余可撤销: {remaining}步)", 2000)
        except Exception as e:
            print(f"[撤销] 撤销操作失败: {e}")
            self.statusbar.showMessage(f"❌ 撤销失败: {str(e)}", 2000)
        
    def on_tool_changed(self, mode):
        """工具改变事件"""
        # 在改变工具前保存状态
        if mode != "select":
            self.save_state()
            
        self.canvas.set_drawing_mode(mode)
        
        # 更新状态栏
        mode_names = {
            "select": "选择",
            "draw_line": "绘制直线",
            "draw_rectangle": "绘制矩形",
            "draw_circle": "绘制圆形",
            "draw_polygon": "绘制多边形"
        }
        self.mode_label.setText(f"模式: {mode_names.get(mode, mode)}")
        
    def on_line_color_changed(self, color):
        """线条颜色改变事件"""
        self.canvas.set_drawing_properties(line_color=color)
        
    def on_fill_color_changed(self, color):
        """填充颜色改变事件"""
        self.canvas.set_drawing_properties(fill_color=color)
        
    def on_line_width_changed(self, width):
        """线宽改变事件"""
        self.canvas.set_drawing_properties(line_width=width)
        
    def on_line_style_changed(self, style):
        """线条样式改变事件"""
        self.canvas.set_drawing_properties(line_style=style)
        
    def on_fill_enabled_changed(self, enabled):
        """填充启用状态改变事件"""
        self.canvas.set_drawing_properties(fill_enabled=enabled)
        
    def on_smoothness_changed(self, smoothness):
        """曲线平滑度改变事件"""
        self.canvas.set_smoothness(smoothness)
        
    def on_grid_toggled(self, enabled):
        """网格开关切换事件"""
        self.canvas.set_grid_enabled(enabled)
        
    def on_brush_type_changed(self, brush_type_text):
        """画笔类型改变事件"""
        # 将中文名称转换为英文标识
        brush_type_map = {
            "铅笔": "pencil",
            "钢笔": "pen",
            "毛笔": "brush"
        }
        brush_type = brush_type_map.get(brush_type_text, "pencil")
        self.canvas.current_brush_type = brush_type
        
    def on_font_family_changed(self, font_family):
        """字体改变事件"""
        # 将中文名称转换为英文标识
        font_map = {
            "微软雅黑": "Microsoft YaHei",
            "宋体": "SimSun",
            "黑体": "SimHei",
            "楷体": "KaiTi",
            "Arial": "Arial"
        }
        font_name = font_map.get(font_family, font_family)
        self.canvas.current_font_family = font_name
        
    def on_font_size_changed(self, font_size):
        """字体大小改变事件"""
        self.canvas.current_font_size = font_size
        
    def on_text_color_changed(self, color):
        """文本颜色改变事件"""
        self.canvas.current_text_color = color
        
    def on_shape_selected(self, shape):
        """图形选中事件（不影响工具栏属性）"""
        self.property_panel.update_properties(shape)
        
        # 只更新详细属性面板，不影响工具栏属性
        # 工具栏属性保持独立，只用于新绘制的图形
        self.detailed_property_panel.set_shape_properties(shape)
        
    def on_shape_deselected(self):
        """图形取消选中事件"""
        self.property_panel.update_properties(None)
        self.detailed_property_panel.clear_properties()
        
    def on_canvas_clicked(self, pos):
        """画布点击事件"""
        self.coord_label.setText(f"坐标: ({pos.x():.1f}, {pos.y():.1f})")
        
    def on_layer_added(self, name, layer_id):
        """图层添加时的处理"""
        self.statusbar.showMessage(f"添加图层: {name}", 2000)
        
    def on_layer_removed(self, layer_id):
        """图层删除时的处理"""
        self.statusbar.showMessage(f"删除图层: {layer_id}", 2000)
        
    def on_layer_visibility_changed(self, layer_id, visible):
        """图层可见性改变时的处理"""
        status = "显示" if visible else "隐藏"
        self.statusbar.showMessage(f"图层 {layer_id} {status}", 2000)
        # 通知画布更新显示
        self.canvas.update()
        
    def on_active_layer_changed(self, layer_id):
        """活动图层改变时的处理"""
        self.statusbar.showMessage(f"切换到图层: {layer_id}", 2000)
        
    def on_layer_lock_changed(self, layer_id, locked):
        """图层锁定状态改变时的处理"""
        status = "锁定" if locked else "解锁"
        self.statusbar.showMessage(f"图层 {layer_id} {status}", 2000)
        
    def on_detailed_property_changed(self, property_name, value):
        """详细属性改变时的处理（只影响选中图形，不影响工具栏）"""
        if self.canvas.selected_shape:
            try:
                # 处理特殊属性
                if property_name in ['pos_x', 'pos_y', 'width', 'height', 'rotation', 'scale_x', 'scale_y', 'lock_aspect']:
                    self.handle_transform_property(property_name, value)
                elif hasattr(self.canvas.selected_shape, property_name):
                    # 应用属性到选中的图形
                    setattr(self.canvas.selected_shape, property_name, value)
                    self.canvas.update()
                    
                    # 只更新简单属性面板，避免循环更新详细属性面板
                    self.property_panel.update_properties(self.canvas.selected_shape)
                    
                    # 注意：不再更新工具栏属性，保持工具栏和详细属性面板的独立性
                    # 工具栏属性只用于新绘制的图形，详细属性面板只用于选中的图形
            except Exception as e:
                print(f"属性更新错误: {property_name} = {value}, 错误: {e}")
    
    def handle_transform_property(self, property_name, value):
        """处理变换属性（位置、大小、旋转、缩放）"""
        shape = self.canvas.selected_shape
        if not shape:
            return
            
        try:
            # 根据图形类型处理不同的变换属性
            if hasattr(shape, 'start_point') and hasattr(shape, 'end_point'):
                if property_name == 'pos_x':
                    # 移动图形的X坐标
                    dx = value - shape.start_point.x()
                    shape.move(dx, 0)
                elif property_name == 'pos_y':
                    # 移动图形的Y坐标
                    dy = value - shape.start_point.y()
                    shape.move(0, dy)
                elif property_name == 'width' and hasattr(shape, 'end_point'):
                    # 调整宽度
                    new_end_x = shape.start_point.x() + value
                    shape.end_point.setX(new_end_x)
                elif property_name == 'height' and hasattr(shape, 'end_point'):
                    # 调整高度
                    new_end_y = shape.start_point.y() + value
                    shape.end_point.setY(new_end_y)
                    
            # 处理旋转和缩放属性（如果图形支持）
            if property_name in ['rotation', 'scale_x', 'scale_y', 'lock_aspect']:
                if hasattr(shape, property_name):
                    setattr(shape, property_name, value)
                else:
                    # 如果图形不支持这些属性，可以添加默认值
                    print(f"图形 {shape.shape_type} 不支持属性 {property_name}")
                    
            self.canvas.update()
            
            # 更新简单属性面板
            self.property_panel.update_properties(shape)
                
        except Exception as e:
            print(f"变换属性处理错误: {property_name} = {value}, 错误: {e}")
        
    def new_file(self):
        """新建文件"""
        if self.check_save_changes():
            self.canvas.clear_canvas()
            self.current_file = None
            self.setWindowTitle("绘图系统 - 新文件")
            # 清空撤销栈并保存初始状态
            self.undo_stack.clear()
            self.save_state()
            
    def open_file(self):
        """打开文件"""
        if self.check_save_changes():
            file_path, _ = QFileDialog.getOpenFileName(
                self, "打开文件", "", "绘图文件 (*.json);;所有文件 (*)")
            
            if file_path:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        
                    self.canvas.load_shapes_data(data.get('shapes', []))
                    self.current_file = file_path
                    self.setWindowTitle(f"绘图系统 - {file_path}")
                    
                    # 清空撤销栈并保存初始状态
                    self.undo_stack.clear()
                    self.save_state()
                    
                    self.statusbar.showMessage(f"已打开文件: {file_path}", 3000)
                    
                except Exception as e:
                    QMessageBox.critical(self, "错误", f"打开文件失败: {str(e)}")
                    
    def save_file(self):
        """保存文件"""
        if self.current_file:
            self.save_to_file(self.current_file)
        else:
            self.save_as_file()
            
    def save_as_file(self):
        """另存为文件"""
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self, "保存文件", "", 
            "JSON绘图文件 (*.json);;PNG图片 (*.png);;所有文件 (*)"
        )
        
        if file_path:
            # 根据选择的过滤器判断文件类型
            if selected_filter == "PNG图片 (*.png)" or file_path.lower().endswith('.png'):
                self.save_to_png(file_path)
            else:
                self.save_to_file(file_path)
            
    def save_to_file(self, file_path):
        """保存到指定文件"""
        try:
            data = {
                'shapes': self.canvas.get_shapes_data(),
                'version': '1.0'
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                
            self.current_file = file_path
            self.setWindowTitle(f"绘图系统 - {file_path}")
            self.statusbar.showMessage(f"已保存JSON文件: {file_path}", 3000)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存JSON文件失败: {str(e)}")
    
    def save_to_png(self, file_path):
        """保存为PNG图片（支持光栅化管线与图层可见性）。"""
        try:
            # 确保文件扩展名为.png
            if not file_path.lower().endswith('.png'):
                file_path += '.png'
            
            # 创建画布大小的QImage（用于导出）
            canvas_size = self.canvas.size()
            export_image = QImage(canvas_size, QImage.Format.Format_ARGB32)
            export_image.fill(Qt.GlobalColor.white)  # 白色背景
            
            painter = QPainter(export_image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            
            # 应用视觉变换
            painter.translate(self.canvas.pan_offset.x(), self.canvas.pan_offset.y())
            painter.scale(self.canvas.zoom_factor, self.canvas.zoom_factor)
            
            # 混合渲染模式：支持光栅化和非光栅化图形共存
            # 1. 首先渲染所有需要光栅化的图形（按SSAA状态分组）
            rasterized_shapes = [s for s in self.canvas.shapes_list if getattr(s, 'use_rasterization', False)]
            if rasterized_shapes:
                # 分离SSAA和非SSAA图形
                normal_shapes = [s for s in rasterized_shapes if not getattr(s, 'use_ssaa', False)]
                ssaa_shapes = [s for s in rasterized_shapes if getattr(s, 'use_ssaa', False)]
                
                # 渲染非SSAA图形
                if normal_shapes:
                    self.canvas._rasterize_shapes_to_framebuffer(normal_shapes, use_ssaa=False)
                    self.canvas.framebuffer_normal.draw_image(painter)
                
                # 渲染SSAA图形
                if ssaa_shapes:
                    self.canvas._rasterize_shapes_to_framebuffer(ssaa_shapes, use_ssaa=True)
                    self.canvas.framebuffer_ssaa.draw_image_downsampled(painter)
            
            # 2. 然后渲染所有非光栅化的图形（使用传统QPainter）
            for shape in self.canvas.shapes_list:
                # 跳过光栅化图形（已经渲染过了）
                if getattr(shape, 'use_rasterization', False):
                    continue
                
                # 检查形状本身的可见性
                shape_visible = getattr(shape, 'visible', True)
                layer_visible = True
                opacity = 1.0
                
                if self.canvas.layer_manager and hasattr(shape, 'layer_id'):
                    layer_id = shape.layer_id
                    layer_visible = self.canvas.layer_manager.get_layer_visibility(layer_id)
                    # 获取图层不透明度
                    if layer_id in self.canvas.layer_manager.layers:
                        opacity = self.canvas.layer_manager.layers[layer_id].opacity
                
                if shape_visible and layer_visible:
                    painter.setOpacity(opacity)
                    shape.draw(painter)
                    painter.setOpacity(1.0)  # 重置
            
            painter.end()
            
            # 保存图片
            success = export_image.save(file_path, 'PNG')
            
            if success:
                self.statusbar.showMessage(f"已保存PNG图片: {file_path}", 3000)
            else:
                raise Exception("图片保存失败")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存PNG图片失败: {str(e)}")
            
    def clear_canvas(self):
        """清空画布"""
        reply = QMessageBox.question(self, "确认", "确定要清空画布吗？",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            self.save_state()
            self.canvas.clear_canvas()
            
    def check_save_changes(self):
        """检查是否需要保存更改"""
        # 简化实现，实际应用中可以检查文件是否有更改
        return True
        
    def reset_layout(self):
        """重置布局"""
        # 重置停靠窗口位置
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.layer_dock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.detailed_property_dock)
        self.tabifyDockWidget(self.layer_dock, self.detailed_property_dock)
        self.layer_dock.raise_()
        
        # 显示所有停靠窗口
        self.layer_dock.show()
        self.detailed_property_dock.show()
        
        self.statusbar.showMessage("布局已重置", 2000)

    def canvas_settings(self):
        """画布设置对话框"""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QSpinBox, QPushButton
        
        dialog = QDialog(self)
        dialog.setWindowTitle("画布设置")
        dialog.setFixedSize(300, 200)
        
        layout = QVBoxLayout(dialog)
        
        # 当前画布尺寸
        current_size = self.canvas.size()
        
        # 宽度设置
        width_layout = QHBoxLayout()
        width_layout.addWidget(QLabel("宽度:"))
        width_spin = QSpinBox()
        width_spin.setRange(400, 3000)
        width_spin.setValue(current_size.width())
        width_layout.addWidget(width_spin)
        width_layout.addWidget(QLabel("像素"))
        layout.addLayout(width_layout)
        
        # 高度设置
        height_layout = QHBoxLayout()
        height_layout.addWidget(QLabel("高度:"))
        height_spin = QSpinBox()
        height_spin.setRange(300, 2000)
        height_spin.setValue(current_size.height())
        height_layout.addWidget(height_spin)
        height_layout.addWidget(QLabel("像素"))
        layout.addLayout(height_layout)
        
        # 按钮
        button_layout = QHBoxLayout()
        ok_button = QPushButton("确定")
        cancel_button = QPushButton("取消")
        button_layout.addWidget(ok_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)
        
        # 连接信号
        ok_button.clicked.connect(dialog.accept)
        cancel_button.clicked.connect(dialog.reject)
        
        # 显示对话框
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_width = width_spin.value()
            new_height = height_spin.value()
            self.canvas.setFixedSize(new_width, new_height)
            self.statusbar.showMessage(f"画布尺寸已设置为 {new_width}x{new_height}", 3000)

    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(self, "关于", 
                         "绘图系统专业版 v2.0\n\n"
                         "一个功能丰富的专业绘图应用程序\n"
                         "• 支持多种图形绘制和编辑\n"
                         "• 图层管理功能\n"
                         "• 详细属性设置\n"
                         "• 撤销功能\n"
                         "• 文件保存和加载\n\n"
                         "特色功能：图形缩放、属性面板、图层管理")
        
    def closeEvent(self, event):
        """窗口关闭事件"""
        if self.check_save_changes():
            event.accept()
        else:
            event.ignore()
            
    def resizeEvent(self, event):
        """窗口大小变化事件"""
        super().resizeEvent(event)
        # 窗口大小改变时不再需要工具栏布局调整
        pass