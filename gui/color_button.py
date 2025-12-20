"""
颜色选择按钮组件
"""

from PyQt6.QtWidgets import QPushButton, QColorDialog
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap, QColor


class ColorButton(QPushButton):
    """颜色选择按钮"""
    
    color_changed = pyqtSignal(QColor)
    
    def __init__(self, color=QColor("#000000"), parent=None):
        super().__init__(parent)
        self.current_color = color
        self.setFixedSize(30, 30)
        self.update_color_display()
        self.clicked.connect(self.choose_color)
        
    @property
    def color(self):
        """获取当前颜色"""
        return self.current_color
        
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