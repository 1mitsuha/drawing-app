"""
图层管理器
"""

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QListWidget, 
                             QListWidgetItem, QPushButton, QLabel, QCheckBox,
                             QMenu, QMessageBox, QSizePolicy, QInputDialog)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor


class LayerItem(QListWidgetItem):
    """图层项"""
    
    def __init__(self, layer_name, layer_id, visible=True):
        super().__init__()
        self.layer_name = layer_name
        self.layer_id = layer_id
        self.visible = visible
        self.locked = False
        self.opacity = 1.0
        
        # 不设置文本，因为使用自定义控件显示
        # self.setText(layer_name)
        self.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)


class LayerWidget(QWidget):
    """图层控件"""
    
    def __init__(self, layer_item):
        super().__init__()
        self.layer_item = layer_item
        self.setup_ui()
        
    def setup_ui(self):
        layout = QHBoxLayout()
        layout.setContentsMargins(4, 2, 4, 2)  # 减少边距以更好地对齐选择背景
        layout.setSpacing(6)  # 减少间距
        
        # 可见性复选框
        self.visible_checkbox = QCheckBox()
        self.visible_checkbox.setChecked(self.layer_item.visible)
        self.visible_checkbox.toggled.connect(self.on_visibility_changed)
        self.visible_checkbox.setFixedSize(18, 18)  # 固定复选框大小
        layout.addWidget(self.visible_checkbox)
        
        # 图层名称标签 - 设置为可拉伸，确保有足够空间
        self.name_label = QLabel(self.layer_item.layer_name)
        self.name_label.setMinimumWidth(80)  # 减少最小宽度
        self.name_label.setMaximumHeight(24)  # 调整高度
        self.name_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.name_label, 1)  # 设置拉伸因子为1
        
        # 锁定按钮
        self.lock_button = QPushButton("🔓")
        self.lock_button.setFixedSize(24, 20)  # 调整按钮大小以更好匹配
        self.lock_button.setStyleSheet("""
            QPushButton {
                border: 1px solid #ccc;
                border-radius: 3px;
                background-color: transparent;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: rgba(0, 0, 0, 0.1);
            }
        """)
        self.lock_button.clicked.connect(self.toggle_lock)
        layout.addWidget(self.lock_button)
        
        self.setLayout(layout)
        
        # 设置固定高度以确保与选择背景对齐
        self.setFixedHeight(26)
        
        # 设置背景为透明，让选择背景完全显示
        self.setStyleSheet("""
            LayerWidget {
                background-color: transparent;
                border: none;
            }
        """)
        
    def on_visibility_changed(self, visible):
        self.layer_item.visible = visible
        # 通过父级图层管理器发出可见性变化信号
        layer_manager = self.parent()
        while layer_manager and not isinstance(layer_manager, LayerManager):
            layer_manager = layer_manager.parent()
        if layer_manager:
            layer_manager.layer_visibility_changed.emit(self.layer_item.layer_id, visible)
        
    def toggle_lock(self):
        self.layer_item.locked = not self.layer_item.locked
        self.lock_button.setText("🔒" if self.layer_item.locked else "🔓")
        
        # 通过父级图层管理器发出锁定状态变化信号
        layer_manager = self.parent()
        while layer_manager and not isinstance(layer_manager, LayerManager):
            layer_manager = layer_manager.parent()
        if layer_manager:
            layer_manager.layer_lock_changed.emit(self.layer_item.layer_id, self.layer_item.locked)


class LayerManager(QWidget):
    """图层管理器"""
    
    # 信号
    layer_added = pyqtSignal(str, int)  # 图层名称, 图层ID
    layer_removed = pyqtSignal(int)     # 图层ID
    layer_visibility_changed = pyqtSignal(int, bool)  # 图层ID, 可见性
    layer_lock_changed = pyqtSignal(int, bool)  # 图层ID, 锁定状态
    layer_order_changed = pyqtSignal(list)  # 新的图层顺序
    active_layer_changed = pyqtSignal(int)  # 活动图层ID
    
    def __init__(self):
        super().__init__()
        self.layers = {}  # 图层ID -> LayerItem
        self.next_layer_id = 1
        self.active_layer_id = None
        self.canvas = None  # 画布引用，由外部设置
        
        self.setup_ui()
        self.create_default_layer()
    
    def set_canvas(self, canvas):
        """设置画布引用"""
        self.canvas = canvas
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # 标题
        title_label = QLabel("图层管理")
        title_label.setStyleSheet("font-weight: bold; padding: 5px;")
        layout.addWidget(title_label)
        
        # 图层列表
        self.layer_list = QListWidget()
        self.layer_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.layer_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)  # 允许多选
        self.layer_list.itemSelectionChanged.connect(self.on_selection_changed)
        # 移除itemChanged连接，因为不再使用QListWidgetItem的编辑功能
        # self.layer_list.itemChanged.connect(self.on_item_renamed)
        self.layer_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.layer_list.customContextMenuRequested.connect(self.show_context_menu)
        
        # 设置图层列表样式，确保选择背景正确显示
        self.layer_list.setStyleSheet("""
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 4px;
                outline: none;
            }
            QListWidget::item {
                border: none;
                padding: 0px;
                margin: 1px;
                border-radius: 3px;
            }
            QListWidget::item:selected {
                background-color: #3b82f6;
                border: none;
            }
            QListWidget::item:hover {
                background-color: #f1f5f9;
            }
            QListWidget::item:selected:hover {
                background-color: #2563eb;
            }
        """)
        
        layout.addWidget(self.layer_list)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        
        self.add_button = QPushButton("添加图层")
        self.add_button.clicked.connect(lambda: self.add_layer())
        button_layout.addWidget(self.add_button)
        
        self.remove_button = QPushButton("删除图层")
        self.remove_button.clicked.connect(self.remove_layer)
        button_layout.addWidget(self.remove_button)
        
        layout.addLayout(button_layout)
        
        # 图层操作按钮
        operation_layout = QHBoxLayout()
        
        self.duplicate_button = QPushButton("复制图层")
        self.duplicate_button.clicked.connect(self.duplicate_layer)
        operation_layout.addWidget(self.duplicate_button)
        
        self.merge_button = QPushButton("合并图层")
        self.merge_button.clicked.connect(self.merge_layers)
        operation_layout.addWidget(self.merge_button)
        
        layout.addLayout(operation_layout)
        
        self.setLayout(layout)
        
    def create_default_layer(self):
        """创建默认图层"""
        self.add_layer("图层 1")
        
    def add_layer(self, name=None):
        """添加新图层"""
        if name is None:
            name = f"图层 {self.next_layer_id}"
        
        # 临时断开信号连接，避免在添加过程中触发不必要的信号
        try:
            self.layer_list.itemSelectionChanged.disconnect()
        except TypeError:
            # 如果没有连接的信号，忽略错误
            pass
        
        try:
            layer_item = LayerItem(name, self.next_layer_id)
            self.layers[self.next_layer_id] = layer_item
            
            # 添加到列表顶部（新图层在最上层）
            self.layer_list.insertItem(0, layer_item)
            
            # 创建自定义控件
            layer_widget = LayerWidget(layer_item)
            layer_widget.visible_checkbox.toggled.connect(
                lambda visible, lid=self.next_layer_id: self.layer_visibility_changed.emit(lid, visible)
            )
            
            # 设置列表项的尺寸提示，确保与widget对齐
            layer_item.setSizeHint(layer_widget.sizeHint())
            
            self.layer_list.setItemWidget(layer_item, layer_widget)
            
            # 设置为活动图层
            self.active_layer_id = self.next_layer_id
            self.layer_list.setCurrentItem(layer_item)
            
            # 发送信号
            self.layer_added.emit(name, self.next_layer_id)
            self.active_layer_changed.emit(self.next_layer_id)
            
            layer_id = self.next_layer_id
            self.next_layer_id += 1
            
            return layer_id
            
        finally:
            # 重新连接信号
            self.layer_list.itemSelectionChanged.connect(self.on_selection_changed)
        
    def remove_layer(self):
        """删除选中的图层及其上的所有图形"""
        current_item = self.layer_list.currentItem()
        if not current_item or len(self.layers) <= 1:
            QMessageBox.warning(self, "警告", "至少需要保留一个图层！")
            return
            
        layer_id = current_item.layer_id
        
        # 确认删除
        reply = QMessageBox.question(
            self, "确认删除", 
            f"确定要删除图层 '{current_item.layer_name}' 吗？\n（该图层上的所有图形也将被删除）",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # 删除该图层上的所有图形
            # 需要从canvas中删除属于该图层的所有图形
            if hasattr(self, 'canvas') and self.canvas:
                # 过滤出不属于该图层的图形
                self.canvas.shapes_list = [
                    shape for shape in self.canvas.shapes_list 
                    if not hasattr(shape, 'layer_id') or shape.layer_id != layer_id
                ]
                self.canvas.update()
            
            # 从列表中移除
            row = self.layer_list.row(current_item)
            self.layer_list.takeItem(row)
            
            # 从字典中移除
            del self.layers[layer_id]
            
            # 如果删除的是活动图层，选择新的活动图层
            if self.active_layer_id == layer_id:
                if self.layer_list.count() > 0:
                    new_active = self.layer_list.item(0)
                    self.set_active_layer(new_active.layer_id)
                else:
                    self.active_layer_id = None
                    
            self.layer_removed.emit(layer_id)
            
    def duplicate_layer(self):
        """复制当前图层"""
        current_item = self.layer_list.currentItem()
        if not current_item:
            return
            
        new_name = f"{current_item.layer_name} 副本"
        new_layer_id = self.add_layer(new_name)
        
        # 这里可以添加复制图层内容的逻辑
        # 由于图形数据在Canvas中管理，这里只是创建了图层结构
        
    def merge_layers(self):
        """合并选中的图层"""
        selected_items = self.layer_list.selectedItems()
        if len(selected_items) < 2:
            QMessageBox.information(self, "提示", "请选择至少两个图层进行合并！")
            return
        
        # 获取选中图层的ID
        selected_layer_ids = [item.layer_id for item in selected_items]
        
        # 目标图层是第一个选中的图层
        target_layer_id = selected_layer_ids[0]
        source_layer_ids = selected_layer_ids[1:]
        
        # 通知画布合并图层中的图形
        # 需要通过主窗口访问画布
        main_window = self.window()
        if hasattr(main_window, 'canvas') and main_window.canvas:
            main_window.canvas.merge_layers_shapes(source_layer_ids, target_layer_id)
        
        # 删除源图层
        for layer_id in source_layer_ids:
            for i in range(self.layer_list.count()):
                item = self.layer_list.item(i)
                if item.layer_id == layer_id:
                    self.layer_list.takeItem(i)
                    self.layer_removed.emit(layer_id)
                    break
        
        QMessageBox.information(self, "提示", f"已将 {len(source_layer_ids)} 个图层合并到目标图层！")
        
    def set_active_layer(self, layer_id):
        """设置活动图层"""
        if layer_id in self.layers and self.active_layer_id != layer_id:
            self.active_layer_id = layer_id
            
            # 临时断开信号连接，避免循环调用
            self.layer_list.itemSelectionChanged.disconnect()
            
            # 更新UI显示
            for i in range(self.layer_list.count()):
                item = self.layer_list.item(i)
                if item.layer_id == layer_id:
                    self.layer_list.setCurrentItem(item)
                    break
            
            # 重新连接信号
            self.layer_list.itemSelectionChanged.connect(self.on_selection_changed)
                    
            self.active_layer_changed.emit(layer_id)
            
    def get_active_layer_id(self):
        """获取活动图层ID"""
        return self.active_layer_id
        
    def get_layer_visibility(self, layer_id):
        """获取图层可见性"""
        if layer_id in self.layers:
            return self.layers[layer_id].visible
        return True
        
    def set_layer_visibility(self, layer_id, visible):
        """设置图层可见性"""
        if layer_id in self.layers:
            self.layers[layer_id].visible = visible
            # 更新UI
            for i in range(self.layer_list.count()):
                item = self.layer_list.item(i)
                if item.layer_id == layer_id:
                    widget = self.layer_list.itemWidget(item)
                    if widget:
                        widget.visible_checkbox.setChecked(visible)
                    break
                    
    def is_layer_locked(self, layer_id):
        """检查图层是否锁定"""
        if layer_id in self.layers:
            return self.layers[layer_id].locked
        return False
        
    def get_layer_order(self):
        """获取图层顺序（从上到下）"""
        order = []
        for i in range(self.layer_list.count()):
            item = self.layer_list.item(i)
            order.append(item.layer_id)
        return order
        
    def on_selection_changed(self):
        """选择变化时的处理"""
        current_item = self.layer_list.currentItem()
        if current_item and current_item.layer_id != self.active_layer_id:
            self.active_layer_id = current_item.layer_id
            self.active_layer_changed.emit(current_item.layer_id)
            
    def rename_layer_dialog(self, item):
        """显示重命名对话框"""
        if not isinstance(item, LayerItem):
            return
            
        current_name = item.layer_name
        new_name, ok = QInputDialog.getText(
            self, "重命名图层", "输入新的图层名称:", text=current_name
        )
        
        if ok and new_name.strip() and new_name != current_name:
            # 更新图层名称
            item.layer_name = new_name.strip()
            # 更新控件显示
            widget = self.layer_list.itemWidget(item)
            if widget:
                widget.name_label.setText(item.layer_name)
                
    def show_context_menu(self, position):
        """显示右键菜单"""
        item = self.layer_list.itemAt(position)
        if not item:
            return
            
        menu = QMenu(self)
        
        rename_action = menu.addAction("重命名")
        duplicate_action = menu.addAction("复制图层")
        menu.addSeparator()
        delete_action = menu.addAction("删除图层")
        
        action = menu.exec(self.layer_list.mapToGlobal(position))
        
        if action == rename_action:
            self.rename_layer_dialog(item)
        elif action == duplicate_action:
            self.duplicate_layer()
        elif action == delete_action:
            self.remove_layer()
            
    def get_layers_info(self):
        """获取所有图层信息"""
        layers_info = []
        for i in range(self.layer_list.count()):
            item = self.layer_list.item(i)
            layers_info.append({
                'id': item.layer_id,
                'name': item.layer_name,
                'visible': item.visible,
                'locked': item.locked,
                'opacity': item.opacity
            })
        return layers_info
        
    def load_layers_info(self, layers_info):
        """加载图层信息"""
        # 清空现有图层
        self.layer_list.clear()
        self.layers.clear()
        
        # 重建图层
        for layer_info in layers_info:
            layer_item = LayerItem(
                layer_info['name'], 
                layer_info['id'],
                layer_info.get('visible', True)
            )
            layer_item.locked = layer_info.get('locked', False)
            layer_item.opacity = layer_info.get('opacity', 1.0)
            
            self.layers[layer_info['id']] = layer_item
            self.layer_list.addItem(layer_item)
            
            # 创建控件
            layer_widget = LayerWidget(layer_item)
            layer_widget.visible_checkbox.toggled.connect(
                lambda visible, lid=layer_info['id']: self.layer_visibility_changed.emit(lid, visible)
            )
            
            # 设置列表项的尺寸提示，确保与widget对齐
            layer_item.setSizeHint(layer_widget.sizeHint())
            
            self.layer_list.setItemWidget(layer_item, layer_widget)
            
        # 更新下一个图层ID
        if layers_info:
            self.next_layer_id = max(layer['id'] for layer in layers_info) + 1
        else:
            self.next_layer_id = 1
            self.create_default_layer()
            
        # 设置第一个图层为活动图层
        if self.layer_list.count() > 0:
            first_item = self.layer_list.item(0)
            self.set_active_layer(first_item.layer_id)