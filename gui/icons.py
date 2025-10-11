"""
SVG图标生成器
为工具栏按钮生成现代化的SVG图标
"""

from PyQt6.QtGui import QIcon, QPixmap, QPainter
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtCore import QByteArray, QSize, Qt
from gui.styles import get_color

def create_svg_icon(svg_content, size=24, color=None):
    """从SVG内容创建QIcon"""
    if color:
        svg_content = svg_content.replace('currentColor', color)
    
    # 创建SVG渲染器
    svg_bytes = QByteArray(svg_content.encode('utf-8'))
    renderer = QSvgRenderer(svg_bytes)
    
    # 创建像素图
    pixmap = QPixmap(QSize(size, size))
    pixmap.fill(Qt.GlobalColor.transparent)
    
    # 渲染SVG到像素图
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    
    return QIcon(pixmap)

# SVG图标定义
ICONS = {
    'select': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M3 3L10.5 10.5M10.5 10.5L21 21M10.5 10.5L21 3M10.5 10.5L3 21" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
    </svg>
    ''',
    
    'line': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M4 20L20 4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
    </svg>
    ''',
    
    'rectangle': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect x="3" y="3" width="18" height="14" rx="2" 
              stroke="currentColor" stroke-width="2" fill="none"/>
    </svg>
    ''',
    
    'circle': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="12" cy="12" r="9" 
                stroke="currentColor" stroke-width="2" fill="none"/>
    </svg>
    ''',
    
    'ellipse': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <ellipse cx="12" cy="12" rx="9" ry="6" 
                 stroke="currentColor" stroke-width="2" fill="none"/>
    </svg>
    ''',
    
    'curve': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M3 12C3 12 6 4 12 12C18 20 21 12 21 12" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round" fill="none"/>
    </svg>
    ''',
    
    'polygon': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M12 2L22 8.5L18 19.5H6L2 8.5L12 2Z" 
              stroke="currentColor" stroke-width="2" stroke-linejoin="round" fill="none"/>
    </svg>
    ''',
    
    'text': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M4 7V4H20V7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M9 20H15" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M12 4V20" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    ''',
    
    'new': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M14.5 2H6C5.46957 2 4.96086 2.21071 4.58579 2.58579C4.21071 2.96086 4 3.46957 4 4V20C4 20.5304 4.21071 21.0391 4.58579 21.4142C4.96086 21.7893 5.46957 22 6 22H18C18.5304 22 19.0391 21.7893 19.4142 21.4142C19.7893 21.0391 20 20.5304 20 20V7.5L14.5 2Z" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
        <path d="M14 2V8H20" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    ''',
    
    'open': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M14 2H6C5.46957 2 4.96086 2.21071 4.58579 2.58579C4.21071 2.96086 4 3.46957 4 4V20C4 20.5304 4.21071 21.7893 4.58579 21.4142C4.96086 21.7893 5.46957 22 6 22H18C18.5304 22 19.0391 21.7893 19.4142 21.4142C19.7893 21.0391 20 20.5304 20 20V8L14 2Z" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
        <path d="M14 2V8H20" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M16 13H8" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M16 17H8" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M10 9H8" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    ''',
    
    'save': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M19 21H5C4.46957 21 3.96086 20.7893 3.58579 20.4142C3.21071 20.0391 3 19.5304 3 19V5C3 4.46957 3.21071 3.96086 3.58579 3.58579C3.96086 3.21071 4.46957 3 5 3H16L21 8V19C21 19.5304 20.7893 20.0391 20.4142 20.4142C20.0391 20.7893 19.5304 21 19 21Z" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
        <path d="M17 21V13H7V21" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M7 3V8H15" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    ''',
    
    'undo': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M3 7V3H7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M3 3L13 13C15.2091 15.2091 18.7909 15.2091 21 13C23.2091 10.7909 23.2091 7.20914 21 5C18.7909 2.79086 15.2091 2.79086 13 5L3 15" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    ''',
    
    'redo': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M21 7V3H17" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M21 3L11 13C8.79086 15.2091 5.20914 15.2091 3 13C0.790861 10.7909 0.790861 7.20914 3 5C5.20914 2.79086 8.79086 2.79086 11 5L21 15" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    ''',
    
    'delete': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M3 6H5H21" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M8 6V4C8 3.46957 8.21071 2.96086 8.58579 2.58579C8.96086 2.21071 9.46957 2 10 2H14C14.5304 2 15.0391 2.21071 15.4142 2.58579C15.7893 2.96086 16 3.46957 16 4V6M19 6V20C19 20.5304 18.7893 21.0391 18.4142 21.4142C18.0391 21.7893 17.5304 22 17 22H7C6.46957 22 5.96086 21.7893 5.58579 21.4142C5.21071 21.0391 5 20.5304 5 20V6H19Z" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    ''',
    
    'clear': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
        <path d="M15 9L9 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        <path d="M9 9L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
    </svg>
    ''',
    
    'grid': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M3 3H21V21H3V3Z" stroke="currentColor" stroke-width="2" fill="none"/>
        <path d="M9 3V21" stroke="currentColor" stroke-width="1"/>
        <path d="M15 3V21" stroke="currentColor" stroke-width="1"/>
        <path d="M3 9H21" stroke="currentColor" stroke-width="1"/>
        <path d="M3 15H21" stroke="currentColor" stroke-width="1"/>
    </svg>
    ''',
    
    'triangle': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M12 3L21 20H3L12 3Z" 
              stroke="currentColor" stroke-width="2" stroke-linejoin="round" fill="none"/>
    </svg>
    ''',
    
    'pentagon': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M12 2L21 8L17.5 19H6.5L3 8L12 2Z" 
              stroke="currentColor" stroke-width="2" stroke-linejoin="round" fill="none"/>
    </svg>
    ''',
    
    'hexagon': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M12 2L20 7V17L12 22L4 17V7L12 2Z" 
              stroke="currentColor" stroke-width="2" stroke-linejoin="round" fill="none"/>
    </svg>
    ''',
    
    'star': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M12 2L15 9L22 10L17 15L18.5 22L12 18L5.5 22L7 15L2 10L9 9L12 2Z" 
              stroke="currentColor" stroke-width="2" stroke-linejoin="round" fill="none"/>
    </svg>
    ''',
    
    'rounded_rectangle': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect x="3" y="6" width="18" height="12" rx="4" ry="4"
              stroke="currentColor" stroke-width="2" fill="none"/>
    </svg>
    ''',
    
    'bezier': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M3 18C3 18 7 14 12 12C17 10 21 6 21 6" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round" fill="none"/>
        <circle cx="3" cy="18" r="2" fill="currentColor"/>
        <circle cx="21" cy="6" r="2" fill="currentColor"/>
    </svg>
    ''',
    
    'reset': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M4 12C4 7.6 7.6 4 12 4C14.4 4 16.6 5.1 18 6.9L20 9M20 4V9H15" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M20 12C20 16.4 16.4 20 12 20C9.6 20 7.4 18.9 6 17.1L4 15" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>
    ''',
    
    'copy': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect x="8" y="8" width="12" height="12" rx="2" 
              stroke="currentColor" stroke-width="2" fill="none"/>
        <path d="M4 16V4C4 2.9 4.9 2 6 2H16" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
    </svg>
    ''',
    
    'align': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <line x1="4" y1="6" x2="20" y2="6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        <line x1="4" y1="12" x2="20" y2="12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        <line x1="4" y1="18" x2="20" y2="18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        <rect x="7" y="9" width="10" height="6" stroke="currentColor" stroke-width="2" fill="none"/>
    </svg>
    ''',
    
    'snap': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="6" cy="6" r="2" fill="currentColor"/>
        <circle cx="12" cy="6" r="2" fill="currentColor"/>
        <circle cx="18" cy="6" r="2" fill="currentColor"/>
        <circle cx="6" cy="12" r="2" fill="currentColor"/>
        <circle cx="12" cy="12" r="2" fill="currentColor"/>
        <circle cx="18" cy="12" r="2" fill="currentColor"/>
        <circle cx="6" cy="18" r="2" fill="currentColor"/>
        <circle cx="12" cy="18" r="2" fill="currentColor"/>
        <circle cx="18" cy="18" r="2" fill="currentColor"/>
    </svg>
    ''',
    
    'lock': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect x="5" y="11" width="14" height="10" rx="2" 
              stroke="currentColor" stroke-width="2" fill="none"/>
        <path d="M8 11V7C8 4.8 9.8 3 12 3C14.2 3 16 4.8 16 7V11" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        <circle cx="12" cy="16" r="1.5" fill="currentColor"/>
    </svg>
    ''',
    
    'export': '''
    <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M21 15V19C21 20.1 20.1 21 19 21H5C3.9 21 3 20.1 3 19V15" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        <polyline points="7 10 12 5 17 10" 
                  stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <line x1="12" y1="5" x2="12" y2="15" 
              stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
    </svg>
    '''
}

def get_icon(name, color=None):
    """获取指定名称的图标"""
    if name not in ICONS:
        return QIcon()
    
    if color is None:
        color = get_color('text_secondary')
    
    return create_svg_icon(ICONS[name], color=color)

def get_toolbar_icon(name):
    """获取工具栏图标（使用默认颜色）"""
    return get_icon(name, get_color('text_secondary'))