"""
主窗口实现
整合所有组件，提供完整的用户界面
"""

import json
from PyQt6.QtWidgets import (QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, 
                            QStatusBar, QMenuBar, QFileDialog, QMessageBox,
                            QDockWidget, QTextEdit, QLabel, QSplitter)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QKeySequence

from core.canvas import Canvas
from gui.toolbar import DrawingToolBar, FileToolBar, EditToolBar
from gui.layer_manager import LayerManager
from gui.property_panel import PropertyPanel as DetailedPropertyPanel


class PropertyPanel(QWidget):
    """属性面板"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        """设置界面"""
        layout = QVBoxLayout(self)
        
        # 标题
        title = QLabel("属性面板")
        title.setStyleSheet("font-weight: bold; font-size: 14px; padding: 5px;")
        layout.addWidget(title)
        
        # 属性显示区域
        self.property_text = QTextEdit()
        self.property_text.setReadOnly(True)
        self.property_text.setMaximumHeight(200)
        layout.addWidget(self.property_text)
        
        # 说明文本
        help_text = QLabel("""
使用说明：
• 选择工具：点击图形进行选择和拖动
• 绘图工具：选择工具后在画布上绘制
• 多边形：左键添加点，右键完成绘制
• 删除：选中图形后按Delete键或点击删除按钮
• 快捷键：Esc取消当前操作
        """)
        help_text.setWordWrap(True)
        help_text.setStyleSheet("padding: 10px; background-color: #f0f0f0; border-radius: 5px;")
        layout.addWidget(help_text)
        
        layout.addStretch()
        
    def update_properties(self, shape):
        """更新属性显示"""
        if shape:
            props = shape.get_properties()
            text = f"""选中图形属性：
类型：{shape.__class__.__name__}
线条颜色：{props['line_color']}
填充颜色：{props['fill_color']}
线条宽度：{props['line_width']}
线条样式：{props['line_style']}
填充启用：{props['fill_enabled']}
"""
            # 添加特定属性
            if hasattr(shape, 'start_point') and hasattr(shape, 'end_point'):
                text += f"起点：({shape.start_point.x():.1f}, {shape.start_point.y():.1f})\n"
                text += f"终点：({shape.end_point.x():.1f}, {shape.end_point.y():.1f})\n"
            elif hasattr(shape, 'center') and hasattr(shape, 'radius'):
                text += f"中心：({shape.center.x():.1f}, {shape.center.y():.1f})\n"
                text += f"半径：{shape.radius:.1f}\n"
            elif hasattr(shape, 'points'):
                text += f"顶点数：{len(shape.points)}\n"
                
            self.property_text.setText(text)
        else:
            self.property_text.setText("未选中任何图形")


class MainWindow(QMainWindow):
    """主窗口类"""
    
    def __init__(self):
        super().__init__()
        self.current_file = None
        self.setup_ui()
        self.setup_connections()
        self.setup_undo_redo()
        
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
        main_layout = QHBoxLayout(central_widget)
        
        # 创建分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)
        
        # 创建画布（稍后设置图层管理器）
        self.canvas = Canvas()
        splitter.addWidget(self.canvas)
        
        # 创建右侧面板容器
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # 创建简单属性面板（保持兼容性）
        self.property_panel = PropertyPanel()
        right_layout.addWidget(self.property_panel)
        
        splitter.addWidget(right_panel)
        
        # 设置分割器比例
        splitter.setStretchFactor(0, 3)  # 画布占3/4
        splitter.setStretchFactor(1, 1)  # 右侧面板占1/4
        
        # 创建停靠窗口
        self.setup_dock_widgets()
        
        # 创建工具栏
        self.setup_toolbars()
        
        # 创建菜单栏
        self.setup_menus()
        
        # 创建状态栏
        self.setup_statusbar()
        
    def setup_toolbars(self):
        """设置工具栏"""
        # 文件工具栏
        self.file_toolbar = FileToolBar()
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.file_toolbar)
        
        # 编辑工具栏
        self.edit_toolbar = EditToolBar()
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.edit_toolbar)
        
        # 绘图工具栏
        self.drawing_toolbar = DrawingToolBar()
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.drawing_toolbar)
        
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
        
        redo_action = QAction("重做", self)
        redo_action.setShortcut(QKeySequence.StandardKey.Redo)
        redo_action.triggered.connect(self.redo)
        edit_menu.addAction(redo_action)
        
        edit_menu.addSeparator()
        
        delete_action = QAction("删除", self)
        delete_action.setShortcut(QKeySequence.StandardKey.Delete)
        delete_action.triggered.connect(self.canvas.delete_selected_shape)
        edit_menu.addAction(delete_action)
        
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
        # 工具栏信号
        self.drawing_toolbar.tool_changed.connect(self.on_tool_changed)
        self.drawing_toolbar.line_color_changed.connect(self.on_line_color_changed)
        self.drawing_toolbar.fill_color_changed.connect(self.on_fill_color_changed)
        self.drawing_toolbar.line_width_changed.connect(self.on_line_width_changed)
        self.drawing_toolbar.line_style_changed.connect(self.on_line_style_changed)
        self.drawing_toolbar.fill_enabled_changed.connect(self.on_fill_enabled_changed)
        
        # 文件工具栏信号
        self.file_toolbar.new_file.connect(self.new_file)
        self.file_toolbar.open_file.connect(self.open_file)
        self.file_toolbar.save_file.connect(self.save_file)
        self.file_toolbar.save_as_file.connect(self.save_as_file)
        self.file_toolbar.clear_btn.clicked.connect(self.clear_canvas)
        
        # 编辑工具栏信号
        self.edit_toolbar.undo.connect(self.undo)
        self.edit_toolbar.redo.connect(self.redo)
        self.edit_toolbar.delete_selected.connect(self.canvas.delete_selected_shape)
        
        # 画布信号
        self.canvas.shape_selected.connect(self.on_shape_selected)
        self.canvas.shape_deselected.connect(self.on_shape_deselected)
        self.canvas.canvas_clicked.connect(self.on_canvas_clicked)
        
        # 图层管理器信号
        self.layer_manager.layer_added.connect(self.on_layer_added)
        self.layer_manager.layer_removed.connect(self.on_layer_removed)
        self.layer_manager.layer_visibility_changed.connect(self.on_layer_visibility_changed)
        self.layer_manager.active_layer_changed.connect(self.on_active_layer_changed)
        
        # 详细属性面板信号
        self.detailed_property_panel.property_changed.connect(self.on_detailed_property_changed)
        
    def setup_undo_redo(self):
        """设置撤销重做功能"""
        self.undo_stack = []
        self.redo_stack = []
        self.max_undo_steps = 50
        
    def save_state(self):
        """保存当前状态到撤销栈"""
        state = self.canvas.get_shapes_data()
        self.undo_stack.append(state)
        
        # 限制撤销栈大小
        if len(self.undo_stack) > self.max_undo_steps:
            self.undo_stack.pop(0)
            
        # 清空重做栈
        self.redo_stack.clear()
        
        # 更新按钮状态
        self.update_undo_redo_buttons()
        
    def undo(self):
        """撤销操作"""
        if self.undo_stack:
            # 保存当前状态到重做栈
            current_state = self.canvas.get_shapes_data()
            self.redo_stack.append(current_state)
            
            # 恢复上一个状态
            previous_state = self.undo_stack.pop()
            self.canvas.load_shapes_data(previous_state)
            
            self.update_undo_redo_buttons()
            
    def redo(self):
        """重做操作"""
        if self.redo_stack:
            # 保存当前状态到撤销栈
            current_state = self.canvas.get_shapes_data()
            self.undo_stack.append(current_state)
            
            # 恢复重做状态
            redo_state = self.redo_stack.pop()
            self.canvas.load_shapes_data(redo_state)
            
            self.update_undo_redo_buttons()
            
    def update_undo_redo_buttons(self):
        """更新撤销重做按钮状态"""
        self.edit_toolbar.set_undo_enabled(len(self.undo_stack) > 0)
        self.edit_toolbar.set_redo_enabled(len(self.redo_stack) > 0)
        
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
            self.undo_stack.clear()
            self.redo_stack.clear()
            self.update_undo_redo_buttons()
            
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
                    
                    # 清空撤销重做栈
                    self.undo_stack.clear()
                    self.redo_stack.clear()
                    self.update_undo_redo_buttons()
                    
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
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存文件", "", "绘图文件 (*.json);;所有文件 (*)")
        
        if file_path:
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
            self.statusbar.showMessage(f"已保存文件: {file_path}", 3000)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存文件失败: {str(e)}")
            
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

    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(self, "关于", 
                         "绘图系统专业版 v2.0\n\n"
                         "一个功能丰富的专业绘图应用程序\n"
                         "• 支持多种图形绘制和编辑\n"
                         "• 图层管理功能\n"
                         "• 详细属性设置\n"
                         "• 撤销重做功能\n"
                         "• 文件保存和加载\n\n"
                         "特色功能：图形缩放、属性面板、图层管理")
        
    def closeEvent(self, event):
        """窗口关闭事件"""
        if self.check_save_changes():
            event.accept()
        else:
            event.ignore()