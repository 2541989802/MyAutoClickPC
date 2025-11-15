"""
主程序入口 - 自动截图点击系统
整合图片状态机和自动点击器
"""

import sys
import os
from pathlib import Path

# 导入重构后的模块
from azure_lane2.states.GetStates import getExtraAzureLane
from image_state_machine import ImageStateMachine
from autoclick_image import AutoClickerImage
from image_state_machine import create_sample_state_files

def main():
    """主函数"""
    print("=" * 60)
    print("自动截图点击系统 - 重构版")
    print("=" * 60)
    if len(sys.argv) == 3:
        # 命令行模式
        image_folder = sys.argv[1]
        config_folder = sys.argv[2]
    else:
        print("python main.py <图片文件夹> <配置文件夹>")
        print("python main.py ./images ./configs")
    # 配置路径
    visualization_folder = "visualizations"
    
    # 创建示例文件（如果不存在）
    if not Path(image_folder).exists() or not Path(config_folder).exists():
        print("创建示例状态文件...")
        create_sample_state_files("states")
        print(f"请将状态图片放入 {image_folder} 目录")
        return
    
    try:
        extra_states =getExtraAzureLane()
        # 创建图片状态机
        state_machine = ImageStateMachine(
            image_folder=image_folder,
            config_folder=config_folder,
            visualization_folder=visualization_folder,
            state_instance = extra_states
        )
        
        # 创建自动点击器
        autoclicker = AutoClickerImage(state_machine)
        
        # 运行自动点击器
        autoclicker.run()
        
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"程序运行错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # 检查依赖
    try:
        import pyautogui
        import keyboard
        from PIL import ImageGrab
    except ImportError as e:
        print("缺少必要的库，请先安装:")
        print("pip install pyautogui keyboard pillow")
        sys.exit(1)
    
    main()