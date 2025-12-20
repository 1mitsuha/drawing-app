"""
SSAA (Super Sampling Anti-Aliasing) 超采样反走样
通过渲染到更高分辨率再下采样实现反走样效果
"""

from __future__ import annotations
from typing import Optional

from PyQt6.QtGui import QImage, QColor
from PyQt6.QtCore import Qt

from .framebuffer import Framebuffer


class SSAAFramebuffer(Framebuffer):
    """支持超采样反走样的帧缓冲。
    
    工作原理：
    1. 渲染到 scale 倍分辨率的高分辨率图像
    2. 下采样（downsample）到目标分辨率
    3. 下采样过程中的像素平均产生反走样效果
    """
    
    def __init__(self, width: int, height: int, background: Optional[QColor] = None, scale: int = 2):
        """初始化 SSAA 帧缓冲。
        
        参数:
            width: 目标宽度
            height: 目标高度
            background: 背景色
            scale: 超采样倍数（2 = 2x SSAA, 4 = 4x SSAA）
        """
        self.scale = max(1, int(scale))
        self.target_width = max(1, int(width))
        self.target_height = max(1, int(height))
        
        # 创建高分辨率帧缓冲
        super().__init__(
            self.target_width * self.scale,
            self.target_height * self.scale,
            background
        )
        
        # 缓存下采样结果
        self._downsampled_cache = None
        self._cache_valid = False
    
    def set_pixel(self, x: int, y: int, color: QColor, alpha: float = 1.0):
        """设置像素（坐标已按 scale 缩放）。"""
        super().set_pixel(x, y, color, alpha)
        self._cache_valid = False
    
    def clear(self, color: QColor):
        """清空帧缓冲。"""
        super().clear(color)
        self._cache_valid = False
    
    def downsample(self) -> QImage:
        """下采样到目标分辨率（应用反走样效果）。
        
        使用 Qt 的平滑缩放算法进行高质量下采样。
        """
        if self._cache_valid and self._downsampled_cache is not None:
            return self._downsampled_cache
        
        # 使用 SmoothTransformation 进行高质量下采样
        self._downsampled_cache = self.image.scaled(
            self.target_width,
            self.target_height,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation  # 关键：平滑变换
        )
        self._cache_valid = True
        return self._downsampled_cache
    
    def get_target_size(self):
        """返回目标分辨率（下采样后的尺寸）。"""
        return (self.target_width, self.target_height)
    
    def resize(self, width: int, height: int, background: Optional[QColor] = None):
        """调整帧缓冲尺寸。"""
        self.target_width = max(1, int(width))
        self.target_height = max(1, int(height))
        
        super().resize(
            self.target_width * self.scale,
            self.target_height * self.scale,
            background
        )
        self._cache_valid = False
    
    def draw_image_downsampled(self, painter):
        """将下采样后的图像绘制到 painter（应用反走样效果）。
        
        这是对外的主要接口，用于在 paintEvent 中显示反走样后的结果。
        """
        downsampled = self.downsample()
        painter.drawImage(0, 0, downsampled)


def create_framebuffer(width: int, height: int, background: Optional[QColor] = None, 
                       enable_ssaa: bool = False, ssaa_scale: int = 2):
    """工厂函数：根据配置创建普通帧缓冲或 SSAA 帧缓冲。
    
    参数:
        width: 宽度
        height: 高度
        background: 背景色
        enable_ssaa: 是否启用 SSAA
        ssaa_scale: SSAA 倍数（2 或 4）
    
    返回:
        Framebuffer 或 SSAAFramebuffer 实例
    """
    if enable_ssaa and ssaa_scale > 1:
        return SSAAFramebuffer(width, height, background, ssaa_scale)
    else:
        return Framebuffer(width, height, background)

