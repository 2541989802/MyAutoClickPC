"""
自动点击器模块
处理截图、点击逻辑和开始/结束条件检测
"""

import pyautogui
import keyboard
import time
from PIL import ImageGrab
import os
from datetime import datetime
from pathlib import Path
from image_state_machine import ImageStateMachine

class AutoClickerImage:
    """自动截图点击器，集成图片状态机"""
    
    def __init__(self, state_machine: ImageStateMachine):
        """
        初始化自动点击器
        
        Args:
            state_machine: 图片状态机实例
        """
        self.state_machine = state_machine
        self.point1 = None
        self.point2 = None
        self.running = False
        self.last_mouse_pos = None
        self.screenshot_folder = "screenshots"
        
        # 创建截图保存文件夹
        if not os.path.exists(self.screenshot_folder):
            os.makedirs(self.screenshot_folder)
        
        # 点击统计
        self.click_count = 0
        self.screenshot_count = 0
        
        print("自动点击器初始化完成")
    
    def get_mouse_position(self):
        """获取当前鼠标位置"""
        return pyautogui.position()
    
    def calculate_offset_position(self, relative_x: float, relative_y: float) -> tuple:
        """
        计算相对坐标的绝对位置（考虑offset）
        
        Args:
            relative_x: 相对X坐标 (0.0-1.0)
            relative_y: 相对Y坐标 (0.0-1.0)
            
        Returns:
            (x, y) 绝对坐标
        """
        if not self.point1 or not self.point2:
            return (int(relative_x * pyautogui.size().width), 
                    int(relative_y * pyautogui.size().height))
        
        # 计算矩形区域
        x1, y1 = self.point1
        x2, y2 = self.point2
        
        left = min(x1, x2)
        top = min(y1, y2)
        right = max(x1, x2)
        bottom = max(y1, y2)
        
        width = right - left
        height = bottom - top
        
        # 计算绝对坐标（考虑offset）
        abs_x = left + int(relative_x * width)
        abs_y = top + int(relative_y * height)
        
        return (abs_x, abs_y)
    
    def on_ctrl_s(self):
        """Ctrl+S 热键处理：记录第一个坐标"""
        self.point1 = self.get_mouse_position()
        print(f"第一个坐标已记录: {self.point1}")
        
        if self.point2:
            self._start_automation()
    
    def on_ctrl_e(self):
        """Ctrl+E 热键处理：记录第二个坐标"""
        self.point2 = self.get_mouse_position()
        print(f"第二个坐标已记录: {self.point2}")
        
        if self.point1:
            self._start_automation()
    
    def _start_automation(self):
        """开始自动化流程"""
        if not self.point1 or not self.point2:
            return
        
        # 计算矩形区域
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
        print(f"- 使用图片状态机进行智能点击")
        print(f"- 移动鼠标即可停止程序\n")
        
        self.running = True
        self.last_mouse_pos = self.get_mouse_position()
        self.screenshot_count = 0
        
        # 设置状态机的截图区域
        self.state_machine.set_screenshot_region((left, top, right, bottom))
        
        try:
            while self.running:
                # 检查鼠标是否移动
                if self._check_mouse_moved(50):
                    print(f"\n检测到鼠标移动，程序停止")
                    self.running = False
                    break
                
                # 使用状态机进行智能点击
                success = self._run_state_machine_cycle()

                if not success:
                    print("状态机执行失败，停止程序")
                    self.running = False
                    break
                
                # 等待一段时间后继续
                time.sleep(2)
                
        except KeyboardInterrupt:
            print("\n程序被用户中断")
        
        print(f"\n程序结束，共截图 {self.screenshot_count} 次，点击 {self.click_count} 次")
        self._reset()
    
    def _check_mouse_moved(self, threshold: int = 5) -> bool:
        """
        检查鼠标是否移动
        
        Args:
            threshold: 移动阈值（像素）
            
        Returns:
            bool: 是否移动
        """
        current_pos = self.get_mouse_position()
        self.last_mouse_pos = self.state_machine.clicker.last_mouse_pos
        
        if not self.last_mouse_pos:
            self.last_mouse_pos = current_pos
            return False
        
        distance = ((current_pos[0] - self.last_mouse_pos[0]) ** 2 + 
                   (current_pos[1] - self.last_mouse_pos[1]) ** 2) ** 0.5
        
        moved = distance > threshold
        
        if not moved:
            self.last_mouse_pos = current_pos
        else:
            print(f"self.last_mouse_pos: {self.last_mouse_pos}, current_pos: {current_pos}")
        
        return moved
    
    def _run_state_machine_cycle(self) -> bool:
        """
        运行一次状态机周期
        
        Returns:
            bool: 是否成功执行
        """
        try:
            # 更新状态机
            continue_running = self.state_machine.update()
            
            if not continue_running:
                return False
            
            # 获取当前匹配信息
            match_info = self.state_machine.get_current_match_info()
            
            if match_info and 'matched_state' in match_info:
                current_state = match_info['matched_state']
                similarity = match_info.get('similarity', 0)
                
                print(f"[{datetime.now().strftime('%H:%M:%S')}] "
                      f"状态: {current_state}, 相似度: {similarity:.4f}")
            else:
                print("没有发现match_info")
            
            # 截图保存（用于调试）
            self._take_debug_screenshot()
            
            return True
            
        except Exception as e:
            print(f"状态机执行错误: {e}")
            return False
    
    def _take_debug_screenshot(self):
        """拍摄调试用截图"""
        if not self.point1 or not self.point2:
            return
        
        self.screenshot_count += 1
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.screenshot_folder}/debug_{timestamp}_{self.screenshot_count}.png"
        
        try:
            x1, y1 = self.point1
            x2, y2 = self.point2
            
            left = min(x1, x2)
            top = min(y1, y2)
            right = max(x1, x2)
            bottom = max(y1, y2)
            
            screenshot = ImageGrab.grab(bbox=(left, top, right, bottom))
            screenshot.save(filename)
            
        except Exception as e:
            print(f"调试截图失败: {e}")
    
    def _reset(self):
        """重置状态"""
        self.point1 = None
        self.point2 = None
        self.running = False
        self.last_mouse_pos = None
        self.click_count = 0
        self.screenshot_count = 0
    
    def run(self):
        """运行主程序"""
        print("=" * 60)
        print("自动截图点击系统 - 就绪")
        print("=" * 60)
        print("\n使用说明:")
        print("1. 按 Ctrl+S 记录第一个坐标点（鼠标当前位置）")
        print("2. 按 Ctrl+E 记录第二个坐标点（鼠标当前位置）")
        print("3. 两个坐标点确定后，程序自动开始运行")
        print("4. 程序会使用图片状态机进行智能点击")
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