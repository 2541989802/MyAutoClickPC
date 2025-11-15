"""
自动截图点击程序
功能：
1. 按 Ctrl+S 记录第一个坐标点
2. 按 Ctrl+E 记录第二个坐标点
3. 确定矩形区域后，每隔10秒截图该区域并点击一次
4. 当用户移动鼠标时,程序停止
5. 按 Ctrl+\ 两次记录子框位置，自动保存为JSON
"""

from pathlib import Path
import pyautogui
import keyboard
import time
from PIL import ImageGrab
import os
from datetime import datetime
import json

from states.image_state_info import StateVisualizer

class AutoScreenshotClicker:
    def __init__(self):
        self.point1 = None
        self.point2 = None
        self.running = False
        self.last_mouse_pos = None
        self.screenshot_folder = "screenshots"
        self.screenshot_count = 0
        self.subframe_points = []  # 存储子框的坐标点
        self.subframes = []  # 存储所有子框信息
        self.main_rect = None  # 主截图区域
        self.last_screenshot_name = None  # 最后一次截图的路径
        self.last_screenshot_path = None  # 最后一次截图的路径
        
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
            self.init_screen_shot()
    
    def on_ctrl_e(self):
        """Ctrl+E 热键处理：记录第二个坐标"""
        self.point2 = self.get_mouse_position()
        print(f"第二个坐标已记录: {self.point2}")
        
        if self.point1:
            self.init_screen_shot()
    
    def on_ctrl_backslash(self):
        """Ctrl+\ 热键处理：记录子框坐标点"""
        if not self.main_rect:
            print("请先确定主截图区域（Ctrl+S 和 Ctrl+E）")
            return
        
        current_pos = self.get_mouse_position()
        self.subframe_points.append(current_pos)
        print(f"子框坐标点 {len(self.subframe_points)} 已记录: {current_pos}")
        
        # 每两个点形成一个子框
        if len(self.subframe_points) == 2:
            self.create_subframe()
            self.subframe_points = []  # 清空，准备记录下一个子框
    
    def create_subframe(self):
        """根据两个坐标点创建子框"""
        if len(self.subframe_points) != 2:
            return
        
        p1, p2 = self.subframe_points
        left, top, right, bottom = self.main_rect
        
        # 计算相对于主截图区域左上角的坐标
        rel_x1 = p1[0] - left
        rel_y1 = p1[1] - top
        rel_x2 = p2[0] - left
        rel_y2 = p2[1] - top
        
        # 计算主区域的宽高
        main_width = right - left
        main_height = bottom - top
        
        # 计算比例（0-1之间）
        ratio_x1 = rel_x1 / main_width
        ratio_y1 = rel_y1 / main_height
        ratio_x2 = rel_x2 / main_width
        ratio_y2 = rel_y2 / main_height
        
        # 整理子框坐标（确保左上角和右下角正确）
        sub_left = min(ratio_x1, ratio_x2)
        sub_top = min(ratio_y1, ratio_y2)
        sub_right = max(ratio_x1, ratio_x2)
        sub_bottom = max(ratio_y1, ratio_y2)
        
        subframe_id = len(self.subframes) + 1
        subframe_info = {
            "id": subframe_id,
            "coords": [
                round(sub_left, 4),
                round(sub_top, 4),
                round(sub_right, 4),
                round(sub_bottom, 4),
            ],
            "description": f"{subframe_id}",
            "next_state": f"{subframe_id}",
            "click_type": "single",
            "confidence": 0.7
        }
        
        self.subframes.append(subframe_info)
        print(f"\n子框 {subframe_id} 已创建:")
        print(f"  比例坐标 - 左上: ({sub_left:.4f}, {sub_top:.4f}), 右下: ({sub_right:.4f}, {sub_bottom:.4f})")
        
        # 如果有最后一次截图，立即保存JSON
        if self.last_screenshot_path:
            self.save_subframes_json(self.last_screenshot_path, self.last_screenshot_name)
    
    def save_subframes_json(self, screenshot_path, image_name):
        """保存子框信息到JSON文件"""
        if not self.subframes:
            return
        
        # 生成JSON文件路径（与截图同名）
        json_path = os.path.splitext(screenshot_path)[0] + ".json"
        
        # json_data = {
        #     "screenshot": os.path.basename(screenshot_path),
        #     "main_rect": {
        #         "left": self.main_rect[0],
        #         "top": self.main_rect[1],
        #         "right": self.main_rect[2],
        #         "bottom": self.main_rect[3]
        #     },
        #     "subframes": self.subframes
        # }
        json_data = {
            "state_name": "TEST",
            "click_areas": self.subframes,
            "random_click": False,
            "random_click_box": [
                0.1,
                0.1,
                0.9,
                0.9
            ],
            "click_delay": 1,
            "max_wait_time": 60000.0,
            "retry_count": 5
        }
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)
        visualizer = StateVisualizer()

        current_folder = os.path.dirname(os.path.abspath(__file__))
        visualization_folder = Path(os.path.join(current_folder, self.screenshot_folder))
        visualization_folder.mkdir(parents=True, exist_ok=True)

        output_path = visualization_folder / f"{self.last_screenshot_name}_visualization.jpg"


        temp_config_path = visualization_folder / f"temp_{self.last_screenshot_name}.json"
        with open(temp_config_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)

        visualizer.visualize(
            image_path=self.last_screenshot_path,
            config_path=str(temp_config_path),
            output_path=str(output_path),
            show=False
        )
    
        temp_config_path.unlink(missing_ok=True)
        
        print(f"子框信息已保存到: {json_path}")
    
    def init_screen_shot(self):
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
        
        self.main_rect = (left, top, right, bottom)
        
        print(f"\n矩形区域已确定:")
        print(f"左上角: ({left}, {top})")
        print(f"右下角: ({right}, {bottom})")
        print(f"宽度: {right - left}, 高度: {bottom - top}")
        print(f"按 Ctrl+P 截图")
        print(f"按 Ctrl+\\ 两次标记子框（两次点击确定一个子框）")
        
        try:
            def screenshot():
                self.screenshot_count += 1
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                img_name = f"screenshot_{timestamp}_{self.screenshot_count}.png"
                filename = f"{self.screenshot_folder}/{img_name}"
                
                screenshot = ImageGrab.grab(bbox=(left, top, right, bottom))
                screenshot.save(filename)
                self.last_screenshot_name = img_name
                self.last_screenshot_path = filename
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 截图已保存: {filename}")
                
                # 如果有子框信息，保存JSON
                if self.subframes:
                    self.save_subframes_json(filename, img_name)

            keyboard.add_hotkey('ctrl+p', screenshot)            
        except KeyboardInterrupt:
            print("\n程序被用户中断")
        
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
        print("4. 按 Ctrl+P 截图")
        print("5. 按 Ctrl+\\ 两次标记一个子框（相对于截图区域的比例位置）")
        print("6. 子框信息会自动保存为与截图同名的JSON文件")
        print("7. 按 Ctrl+C 可以随时退出程序")
        print("\n等待热键输入...")
        print("=" * 60 + "\n")
        
        # 注册热键
        keyboard.add_hotkey('ctrl+s', self.on_ctrl_s)
        keyboard.add_hotkey('ctrl+e', self.on_ctrl_e)
        keyboard.add_hotkey('ctrl+\\', self.on_ctrl_backslash)
        
        try:
            # 保持程序运行
            keyboard.wait()
        except KeyboardInterrupt:
            print(f"\n程序结束，共截图 {self.screenshot_count} 次")
            print(f"共创建 {len(self.subframes)} 个子框")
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