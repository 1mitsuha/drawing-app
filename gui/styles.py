"""
现代化UI样式定义
提供统一的样式表和配色方案
"""

# 现代化配色方案
COLORS = {
    # 主色调
    'primary': '#2563eb',      # 蓝色
    'primary_dark': '#1d4ed8',
    'primary_light': '#3b82f6',
    
    # 背景色
    'background': '#ffffff',
    'background_secondary': '#f8fafc',
    'background_dark': '#1e293b',
    
    # 文字色
    'text_primary': '#1e293b',
    'text_secondary': '#64748b',
    'text_muted': '#94a3b8',
    'text_white': '#ffffff',
    
    # 边框色
    'border': '#e2e8f0',
    'border_focus': '#3b82f6',
    'border_hover': '#cbd5e1',
    
    # 状态色
    'success': '#10b981',
    'warning': '#f59e0b',
    'error': '#ef4444',
    'info': '#06b6d4',
    
    # 工具栏色
    'toolbar_bg': '#f1f5f9',
    'toolbar_hover': '#e2e8f0',
    'toolbar_active': '#dbeafe',
    
    # 面板色
    'panel_bg': '#ffffff',
    'panel_header': '#f8fafc',
    'panel_border': '#e2e8f0',
}

# 主窗口样式
MAIN_WINDOW_STYLE = f"""
QMainWindow {{
    background-color: {COLORS['background']};
    color: {COLORS['text_primary']};
    font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;
    font-size: 9pt;
}}

QMenuBar {{
    background-color: {COLORS['background']};
    border-bottom: 1px solid {COLORS['border']};
    padding: 4px;
}}

QMenuBar::item {{
    background-color: transparent;
    padding: 6px 12px;
    border-radius: 4px;
    margin: 2px;
}}

QMenuBar::item:selected {{
    background-color: {COLORS['toolbar_hover']};
}}

QMenuBar::item:pressed {{
    background-color: {COLORS['toolbar_active']};
}}

QMenu {{
    background-color: {COLORS['background']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    padding: 4px;
}}

QMenu::item {{
    padding: 8px 16px;
    border-radius: 4px;
    margin: 1px;
}}

QMenu::item:selected {{
    background-color: {COLORS['toolbar_hover']};
}}

QStatusBar {{
    background-color: {COLORS['background_secondary']};
    border-top: 1px solid {COLORS['border']};
    padding: 4px;
}}
"""

# 工具栏样式
TOOLBAR_STYLE = f"""
QToolBar {{
    background-color: {COLORS['toolbar_bg']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    padding: 4px;
    spacing: 2px;
    margin: 2px;
}}

QToolBar::separator {{
    background-color: {COLORS['border']};
    width: 1px;
    margin: 4px 6px;
}}

QPushButton {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 6px 12px;
    font-weight: 500;
    min-width: 60px;
}}

QPushButton:hover {{
    background-color: {COLORS['toolbar_hover']};
    border-color: {COLORS['border_hover']};
}}

QPushButton:pressed {{
    background-color: {COLORS['toolbar_active']};
    border-color: {COLORS['border_focus']};
}}

QPushButton:checked {{
    background-color: {COLORS['primary']};
    color: {COLORS['text_white']};
    border-color: {COLORS['primary_dark']};
}}

QPushButton:checked:hover {{
    background-color: {COLORS['primary_light']};
}}

QSpinBox, QDoubleSpinBox {{
    background-color: {COLORS['background']};
    border: 1px solid {COLORS['border']};
    border-radius: 4px;
    padding: 4px 8px;
    min-width: 60px;
}}

QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: {COLORS['border_focus']};
    outline: none;
}}

QComboBox {{
    background-color: {COLORS['background']};
    border: 1px solid {COLORS['border']};
    border-radius: 4px;
    padding: 4px 8px;
    min-width: 80px;
}}

QComboBox:focus {{
    border-color: {COLORS['border_focus']};
}}

QComboBox::drop-down {{
    border: none;
    width: 20px;
}}

QComboBox::down-arrow {{
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 4px solid {COLORS['text_secondary']};
    margin-right: 4px;
}}

QCheckBox {{
    spacing: 8px;
    font-weight: 500;
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 2px solid {COLORS['border']};
    border-radius: 3px;
    background-color: {COLORS['background']};
}}

QCheckBox::indicator:hover {{
    border-color: {COLORS['border_hover']};
}}

QCheckBox::indicator:checked {{
    background-color: {COLORS['primary']};
    border-color: {COLORS['primary']};
    image: none;
}}

QLabel {{
    color: {COLORS['text_secondary']};
    font-weight: 500;
    margin: 0 4px;
}}
"""

# 停靠窗口样式
DOCK_WIDGET_STYLE = f"""
QDockWidget {{
    background-color: {COLORS['panel_bg']};
    border: 1px solid {COLORS['panel_border']};
    border-radius: 6px;
    titlebar-close-icon: none;
    titlebar-normal-icon: none;
}}

QDockWidget::title {{
    background-color: {COLORS['panel_header']};
    border-bottom: 1px solid {COLORS['panel_border']};
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 8px 12px;
    font-weight: 600;
    color: {COLORS['text_primary']};
}}

QDockWidget::close-button, QDockWidget::float-button {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 3px;
    padding: 2px;
}}

QDockWidget::close-button:hover, QDockWidget::float-button:hover {{
    background-color: {COLORS['toolbar_hover']};
}}
"""

# 属性面板样式
PROPERTY_PANEL_STYLE = f"""
QWidget {{
    background-color: {COLORS['panel_bg']};
    color: {COLORS['text_primary']};
}}

QTextEdit {{
    background-color: {COLORS['background_secondary']};
    border: 1px solid {COLORS['border']};
    border-radius: 4px;
    padding: 8px;
    font-family: 'Consolas', 'Monaco', monospace;
    font-size: 8pt;
}}

QTextEdit:focus {{
    border-color: {COLORS['border_focus']};
}}
"""

# 滚动条样式
SCROLLBAR_STYLE = f"""
QScrollBar:vertical {{
    background-color: {COLORS['background_secondary']};
    width: 12px;
    border-radius: 6px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background-color: {COLORS['border_hover']};
    border-radius: 6px;
    min-height: 20px;
    margin: 2px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {COLORS['text_secondary']};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background-color: {COLORS['background_secondary']};
    height: 12px;
    border-radius: 6px;
    margin: 0;
}}

QScrollBar::handle:horizontal {{
    background-color: {COLORS['border_hover']};
    border-radius: 6px;
    min-width: 20px;
    margin: 2px;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {COLORS['text_secondary']};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}
"""

# 完整样式表
COMPLETE_STYLE = MAIN_WINDOW_STYLE + TOOLBAR_STYLE + DOCK_WIDGET_STYLE + PROPERTY_PANEL_STYLE + SCROLLBAR_STYLE

def get_style():
    """获取应用程序样式"""
    return """
    /* 主窗口样式 */
    QMainWindow {
        background-color: #f8fafc;
        color: #1e293b;
        font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;
    }
    
    /* 菜单栏样式 */
    QMenuBar {
        background-color: #ffffff;
        border-bottom: 1px solid #e2e8f0;
        padding: 4px 8px;
        font-size: 9pt;
    }
    
    QMenuBar::item {
        background-color: transparent;
        padding: 6px 12px;
        border-radius: 4px;
        margin: 0 2px;
    }
    
    QMenuBar::item:selected {
        background-color: #f1f5f9;
        color: #3b82f6;
    }
    
    QMenu {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 4px;
        font-size: 9pt;
    }
    
    QMenu::item {
        padding: 8px 16px;
        border-radius: 4px;
        margin: 1px;
    }
    
    QMenu::item:selected {
        background-color: #f1f5f9;
        color: #3b82f6;
    }
    
    QMenu::separator {
        height: 1px;
        background-color: #e2e8f0;
        margin: 4px 8px;
    }
    
    /* 工具栏样式 */
    QToolBar {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 6px;
        spacing: 4px;
        margin: 4px;
    }
    
    QToolBar QToolButton {
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 6px;
        padding: 8px;
        margin: 2px;
        min-width: 36px;
        min-height: 36px;
        font-size: 9pt;
    }
    
    QToolBar QToolButton:hover {
        background-color: #f1f5f9;
        border-color: #cbd5e1;
    }
    
    QToolBar QToolButton:pressed {
        background-color: #e2e8f0;
        border-color: #94a3b8;
    }
    
    QToolBar QToolButton:checked {
        background-color: #3b82f6;
        color: white;
        border-color: #2563eb;
    }
    
    /* 复选框样式 */
    QCheckBox {
        font-size: 9pt;
        color: #374151;
        spacing: 6px;
    }
    
    QCheckBox::indicator {
        width: 16px;
        height: 16px;
        border: 2px solid #cbd5e1;
        border-radius: 3px;
        background-color: #ffffff;
    }
    
    QCheckBox::indicator:hover {
        border-color: #3b82f6;
    }
    
    QCheckBox::indicator:checked {
        background-color: #3b82f6;
        border-color: #3b82f6;
        image: url(data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTIiIGhlaWdodD0iMTIiIHZpZXdCb3g9IjAgMCAxMiAxMiIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEwIDNMNC41IDguNUwyIDYiIHN0cm9rZT0id2hpdGUiIHN0cm9rZS13aWR0aD0iMiIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIi8+Cjwvc3ZnPgo=);
    }
    
    /* 标签样式 */
    QLabel {
        color: #374151;
        font-size: 9pt;
    }
    
    /* 停靠窗口样式 */
    QDockWidget {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        titlebar-close-icon: none;
        titlebar-normal-icon: none;
        margin: 4px;
    }
    
    QDockWidget::title {
        background-color: #f8fafc;
        border-bottom: 1px solid #e2e8f0;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        padding: 12px 16px;
        font-weight: 600;
        font-size: 10pt;
        color: #374151;
    }
    
    /* 属性面板样式 */
    QWidget#PropertyPanel {
        background-color: #ffffff;
        border-radius: 8px;
    }
    
    /* 状态栏样式 */
    QStatusBar {
        background-color: #ffffff;
        border-top: 1px solid #e2e8f0;
        padding: 4px 8px;
        font-size: 9pt;
        color: #64748b;
    }
    
    /* 滚动条样式 */
    QScrollBar:vertical {
        background-color: #f1f5f9;
        width: 12px;
        border-radius: 6px;
        margin: 0;
    }
    
    QScrollBar::handle:vertical {
        background-color: #cbd5e1;
        border-radius: 6px;
        min-height: 20px;
        margin: 2px;
    }
    
    QScrollBar::handle:vertical:hover {
        background-color: #94a3b8;
    }
    
    QScrollBar::handle:vertical:pressed {
        background-color: #64748b;
    }
    
    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {
        height: 0px;
    }
    
    QScrollBar:horizontal {
        background-color: #f1f5f9;
        height: 12px;
        border-radius: 6px;
        margin: 0;
    }
    
    QScrollBar::handle:horizontal {
        background-color: #cbd5e1;
        border-radius: 6px;
        min-width: 20px;
        margin: 2px;
    }
    
    QScrollBar::handle:horizontal:hover {
        background-color: #94a3b8;
    }
    
    QScrollBar::handle:horizontal:pressed {
        background-color: #64748b;
    }
    
    QScrollBar::add-line:horizontal,
    QScrollBar::sub-line:horizontal {
        width: 0px;
    }
    
    /* 分割器样式 */
    QSplitter::handle {
        background-color: #e2e8f0;
    }
    
    QSplitter::handle:horizontal {
        width: 2px;
    }
    
    QSplitter::handle:vertical {
        height: 2px;
    }
    
    QSplitter::handle:hover {
        background-color: #cbd5e1;
    }
    """

def get_color(color_name):
    """获取指定颜色"""
    return COLORS.get(color_name, '#000000')