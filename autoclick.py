"""
自动截图点击程序
功能：
1. 按 Ctrl+S 记录第一个坐标点
2. 按 Ctrl+E 记录第二个坐标点
3. 确定矩形区域后，每隔10秒截图该区域并点击一次
4. 当用户移动鼠标时，程序停止
"""

import pyautogui
import keyboard
import time
from PIL import ImageGrab
import os
from datetime import datetime

class AutoScreenshotClicker:
    def __init__(self):
        self.point1 = None
        self.point2 = None
        self.running = False
        self.last_mouse_pos = None
        self.screenshot_folder = "screenshots"
        
        # 创建截图保存文件夹
        if not os.path.exists(self.screenshot_folder):
            os.makedirs(self.screenshot_folder)
    
    def get_mouse_position(self):
        """获取当前鼠标位置"""
        return pyautogui.position()
    
    def on_ctrl_s(self):
        """Ctrl+S 热键处理：记录第一个坐标"""
        self.point1 = self.get_mouse_position()
        print(f"第一个坐标已记录: {self.point1}")
        
        if self.point2:
            self.start_automation()
    
    def on_ctrl_e(self):
        """Ctrl+E 热键处理：记录第二个坐标"""
        self.point2 = self.get_mouse_position()
        print(f"第二个坐标已记录: {self.point2}")
        
        if self.point1:
            self.start_automation()
    
    def start_automation(self):
        """开始自动化流程"""
        if not self.point1 or not self.point2:
            return
        
        # 计算矩形区域（确保左上角和右下角正确）
        x1, y1 = self.point1
        x2, y2 = self.point2
        
        left = min(x1, x2)
        top = min(y1, y2)
        right = max(x1, x2)
        bottom = max(y1, y2)
        
        print(f"\n矩形区域已确定:")
        print(f"左上角: ({left}, {top})")
        print(f"右下角: ({right}, {bottom})")
        print(f"宽度: {right - left}, 高度: {bottom - top}")
        print(f"\n开始自动化流程...")
        print(f"- 每10秒截图并点击一次")
        print(f"- 移动鼠标即可停止程序\n")
        
        self.running = True
        self.last_mouse_pos = self.get_mouse_position()
        
        # 计算点击位置（矩形中心）
        click_x = (left + right) // 2
        click_y = (top + bottom) // 2
        
        screenshot_count = 0
        
        try:
            while self.running:
                # 检查鼠标是否移动
                current_pos = self.get_mouse_position()
                if current_pos != self.last_mouse_pos:
                    print(f"\n检测到鼠标移动，程序停止")
                    self.running = False
                    break
                
                # 截图
                screenshot_count += 1
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{self.screenshot_folder}/screenshot_{timestamp}_{screenshot_count}.png"
                
                screenshot = ImageGrab.grab(bbox=(left, top, right, bottom))
                screenshot.save(filename)
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 截图已保存: {filename}")
                
                # 点击矩形中心位置
                pyautogui.click(click_x, click_y)
                self.last_mouse_pos = self.get_mouse_position()
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 已点击位置: ({click_x}, {click_y})")
                
                # 等待10秒，每0.5秒检查一次鼠标位置
                for _ in range(20):  # 10秒 / 0.5秒 = 20次
                    time.sleep(0.5)
                    current_pos = self.get_mouse_position()
                    distance = ((current_pos[0] - self.last_mouse_pos[0]) ** 2 + 
                   (current_pos[1] - self.last_mouse_pos[1]) ** 2) ** 0.5

                    if distance:
                        print(f"\n检测到鼠标移动，程序停止")
                        self.running = False
                        break
                
        except KeyboardInterrupt:
            print("\n程序被用户中断")
        
        print(f"\n程序结束，共截图 {screenshot_count} 次")
        self.reset()
    
    def reset(self):
        """重置状态"""
        self.point1 = None
        self.point2 = None
        self.running = False
        self.last_mouse_pos = None
    
    def run(self):
        """运行主程序"""
        print("=" * 60)
        print("自动截图点击程序")
        print("=" * 60)
        print("\n使用说明:")
        print("1. 按 Ctrl+S 记录第一个坐标点（鼠标当前位置）")
        print("2. 按 Ctrl+E 记录第二个坐标点（鼠标当前位置）")
        print("3. 两个坐标点确定后，程序自动开始运行")
        print("4. 程序会每10秒截图矩形区域并点击一次")
        print("5. 移动鼠标即可停止程序")
        print("6. 按 Ctrl+C 可以随时退出程序")
        print("\n等待热键输入...")
        print("=" * 60 + "\n")
        
        # 注册热键
        keyboard.add_hotkey('ctrl+s', self.on_ctrl_s)
        keyboard.add_hotkey('ctrl+e', self.on_ctrl_e)
        
        try:
            # 保持程序运行
            keyboard.wait()
        except KeyboardInterrupt:
            print("\n程序退出")

if __name__ == "__main__":
    # 检查依赖
    try:
        import pyautogui
        import keyboard
        from PIL import ImageGrab
    except ImportError as e:
        print("缺少必要的库，请先安装:")
        print("pip install pyautogui keyboard pillow")
        exit(1)
    
    app = AutoScreenshotClicker()
    app.run()