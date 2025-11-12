"""
构建exe文件的脚本
"""
import os
import sys
import shutil
import subprocess

def clean_build():
    """清理之前的构建"""
    print("[清理] 清理旧的构建文件...")
    dirs_to_remove = ['build', 'dist']
    for dir_name in dirs_to_remove:
        if os.path.exists(dir_name):
            shutil.rmtree(dir_name)
            print(f"  [OK] 删除 {dir_name}/")
    
    # 删除.spec文件
    for file in os.listdir('.'):
        if file.endswith('.spec'):
            os.remove(file)
            print(f"  [OK] 删除 {file}")

def build_exe():
    """构建exe文件"""
    print("\n[构建] 开始构建exe文件...")
    
    # PyInstaller命令
    cmd = [
        'pyinstaller',
        '--name=DrawingApp',
        '--windowed',  # 不显示控制台窗口
        '--onefile',   # 打包成单个exe
        '--icon=NONE',  # 如果有图标文件，可以指定
        '--add-data=gui;gui',  # 包含gui模块
        '--add-data=core;core',  # 包含core模块
        '--add-data=utils;utils',  # 包含utils模块
        '--hidden-import=PyQt6.QtCore',
        '--hidden-import=PyQt6.QtGui',
        '--hidden-import=PyQt6.QtWidgets',
        '--hidden-import=core.canvas',
        '--hidden-import=core.shapes',
        '--hidden-import=gui.main_window',
        '--hidden-import=gui.layer_manager',
        '--hidden-import=gui.property_panel',
        '--hidden-import=gui.color_button',
        '--hidden-import=gui.icons',
        '--hidden-import=gui.styles',
        '--hidden-import=gui.toolbar',
        '--collect-all=PyQt6',
        'main.py'
    ]
    
    print("执行命令：")
    print(" ".join(cmd))
    print()
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=False)
        print("\n[成功] 构建成功！")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n[错误] 构建失败: {e}")
        return False

def show_result():
    """显示构建结果"""
    exe_path = os.path.join('dist', 'DrawingApp.exe')
    if os.path.exists(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"\n[完成] exe文件已生成！")
        print(f"[位置] {os.path.abspath(exe_path)}")
        print(f"[大小] {size_mb:.2f} MB")
        print(f"\n可以运行以下命令测试：")
        print(f'  cd dist')
        print(f'  .\\DrawingApp.exe')
    else:
        print("\n[错误] 未找到生成的exe文件")

def main():
    """主函数"""
    print("=" * 60)
    print("  绘图系统 - exe打包工具")
    print("=" * 60)
    
    # 检查是否安装了pyinstaller
    try:
        import PyInstaller
        print(f"[OK] PyInstaller版本: {PyInstaller.__version__}")
    except ImportError:
        print("[错误] 未安装PyInstaller")
        print("请运行: pip install pyinstaller")
        return
    
    # 清理
    clean_build()
    
    # 构建
    if build_exe():
        show_result()
    else:
        print("\n请检查错误信息并重试")

if __name__ == '__main__':
    main()

