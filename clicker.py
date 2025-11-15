"""
自动点击类 - 支持单次点击和拖拽功能
需要安装: pip install pyautogui pillow --break-system-packages
"""

import pyautogui
import time
import random
from typing import Tuple, Optional, Union


class Clicker:
    """自动点击类，提供鼠标点击和拖拽功能，支持矩形范围内随机点击"""
    
    def __init__(self, move_duration: float = 0.2):
        """
        初始化自动点击器
        
        Args:
            move_duration: 鼠标移动的持续时间（秒），默认0.2秒
        """
        self.move_duration = move_duration
        self.last_mouse_pos = None
        # 设置PyAutoGUI的安全特性
        pyautogui.FAILSAFE = True  # 鼠标移到屏幕角落可中断
        pyautogui.PAUSE = 0.1  # 每次调用后暂停时间
    
    def _get_random_point_in_rect(self, x: int, y: int, 
                                   width: int = 0, height: int = 0) -> Tuple[int, int]:
        """
        在矩形范围内获取随机点
        
        Args:
            x: 矩形左上角X坐标（或单点X坐标）
            y: 矩形左上角Y坐标（或单点Y坐标）
            width: 矩形宽度，0表示单点
            height: 矩形高度，0表示单点
            
        Returns:
            (random_x, random_y): 矩形范围内的随机坐标
        """
        if width <= 0 or height <= 0:
            return x, y
        
        random_x = random.randint(x, x + width)
        random_y = random.randint(y, y + height)
        return random_x, random_y
    def click(self, x: int, y: int, width: int = 0, height: int = 0,
          button: str = 'left', clicks: int = 1, interval: float = 0.0) -> Tuple[int, int]:
        """
        在指定坐标或矩形范围内随机位置点击鼠标，并在按压期间加入微小移动以模拟真实操作。
        """
        try:
            # 1. 获取随机点（如果指定了矩形范围）
            actual_x, actual_y = self._get_random_point_in_rect(x, y, width, height)
            
            # 2. 移动到目标位置（根据你的需求，这里保持原有的移动逻辑）
            pyautogui.moveTo(actual_x, actual_y, duration=self.move_duration)
            time.sleep(1)  # 移动后短暂停顿，模拟反应时间

            # 3. 对每次点击执行以下操作
            for i in range(clicks):
                # 3.1 按下鼠标
                pyautogui.mouseDown(actual_x, actual_y, button=button)
                
                # 3.2 【核心改进】在按住按钮期间，进行一个非常微小的随机移动
                # 移动范围建议在±1到±3像素内，模拟人手不稳的状态
                shaking = random.randint(0,1)
                for j in range(shaking):
                    move_dx = random.randint(-2, 2)
                    move_dy = random.randint(-2, 2)
                    # 使用极短的移动时间，确保在按压状态下完成
                    shaking = random.randint(3,7)
                    print(f"抖动{move_dx} {move_dy} {shaking/100}")
                    pyautogui.moveRel(move_dx, move_dy, duration=shaking/100)
                
                # 3.3 抬起鼠标，完成一次点击
                time.sleep(random.randint(3,7)/100)
                position = self.get_position()
                pyautogui.mouseUp(position[0], position[1], button=button) # 注意抬起位置是移动后的新位置

                # 3.4 如果不是最后一次点击，等待间隔时间
                if i < clicks - 1:
                    time.sleep(interval)

            # pyautogui.mouseDown(actual_x, actual_y, button=button)
            time.sleep(random.randint(3,7)/100)
            # pyautogui.mouseUp(actual_x + move_dx, actual_y + move_dy, button=button) # 注意抬起位置是移动后的新位置
            pyautogui.moveTo(actual_x, actual_y, duration=self.move_duration)
            # 4. 日志记录（可选，用于调试和观察实际点击位置）
            click_info = f"坐标 ({actual_x}, {actual_y})" if (width == 0 and height == 0) else f"矩形范围 ({x}, {y}, {width}x{height}) 内的 ({actual_x}, {actual_y})"
            print(f"已在 {click_info} 执行 {clicks} 次 {button} 点击")

            time.sleep(random.randint(3,7)/100)
            self.last_mouse_pos = self.get_position()
            print(f"position:{self.last_mouse_pos}")
            return actual_x, actual_y
            
        except Exception as e:
            print(f"点击失败: {e}")
            return x, y
    
    def double_click(self, x: int, y: int, width: int = 0, height: int = 0,
                     button: str = 'left') -> Tuple[int, int]:
        """
        在指定坐标或矩形范围内随机位置双击鼠标
        
        Args:
            x: 目标X坐标（或矩形左上角X坐标）
            y: 目标Y坐标（或矩形左上角Y坐标）
            width: 矩形宽度，默认0表示精确点击
            height: 矩形高度，默认0表示精确点击
            button: 鼠标按钮 ('left', 'right', 'middle')
            
        Returns:
            (actual_x, actual_y): 实际点击的坐标
        """
        return self.click(x, y, width, height, button=button, clicks=2, interval=0.1)
    
    def right_click(self, x: int, y: int, width: int = 0, height: int = 0) -> Tuple[int, int]:
        """
        在指定坐标或矩形范围内随机位置右键点击
        
        Args:
            x: 目标X坐标（或矩形左上角X坐标）
            y: 目标Y坐标（或矩形左上角Y坐标）
            width: 矩形宽度，默认0表示精确点击
            height: 矩形高度，默认0表示精确点击
            
        Returns:
            (actual_x, actual_y): 实际点击的坐标
        """
        return self.click(x, y, width, height, button='right')
    
    def drag(self, start_x: int, start_y: int, end_x: int, end_y: int,
             start_width: int = 0, start_height: int = 0,
             end_width: int = 0, end_height: int = 0,
             duration: float = 0.5, button: str = 'left') -> Tuple[Tuple[int, int], Tuple[int, int]]:
        """
        从起始坐标或矩形范围拖拽到结束坐标或矩形范围
        
        Args:
            start_x: 起始X坐标（或起始矩形左上角X坐标）
            start_y: 起始Y坐标（或起始矩形左上角Y坐标）
            end_x: 结束X坐标（或结束矩形左上角X坐标）
            end_y: 结束Y坐标（或结束矩形左上角Y坐标）
            start_width: 起始矩形宽度，默认0表示精确起点
            start_height: 起始矩形高度，默认0表示精确起点
            end_width: 结束矩形宽度，默认0表示精确终点
            end_height: 结束矩形高度，默认0表示精确终点
            duration: 拖拽持续时间（秒），默认0.5秒
            button: 鼠标按钮 ('left', 'right', 'middle')
            
        Returns:
            ((actual_start_x, actual_start_y), (actual_end_x, actual_end_y)): 实际起点和终点坐标
        """
        try:
            # 获取随机起点和终点
            actual_start_x, actual_start_y = self._get_random_point_in_rect(
                start_x, start_y, start_width, start_height
            )
            actual_end_x, actual_end_y = self._get_random_point_in_rect(
                end_x, end_y, end_width, end_height
            )
            
            # 移动到起始位置
            pyautogui.moveTo(actual_start_x, actual_start_y, duration=self.move_duration)
            time.sleep(0.1)
            
            # 执行拖拽
            pyautogui.drag(actual_end_x - actual_start_x, actual_end_y - actual_start_y, 
                          duration=duration, button=button)
            
            if start_width > 0 or start_height > 0 or end_width > 0 or end_height > 0:
                print(f"已从矩形 ({start_x}, {start_y}, {start_width}x{start_height}) 内的 ({actual_start_x}, {actual_start_y}) "
                      f"拖拽到矩形 ({end_x}, {end_y}, {end_width}x{end_height}) 内的 ({actual_end_x}, {actual_end_y})")
            else:
                print(f"已从 ({actual_start_x}, {actual_start_y}) 拖拽到 ({actual_end_x}, {actual_end_y})")
            
            self.last_mouse_pos = actual_end_x, actual_end_y
            return (actual_start_x, actual_start_y), (actual_end_x, actual_end_y)
            
        except Exception as e:
            print(f"拖拽失败: {e}")
            return (start_x, start_y), (end_x, end_y)
    
    def drag_to(self, end_x: int, end_y: int, end_width: int = 0, end_height: int = 0,
                duration: float = 0.5, button: str = 'left') -> Tuple[Tuple[int, int], Tuple[int, int]]:
        """
        从当前位置拖拽到目标坐标或矩形范围
        
        Args:
            end_x: 目标X坐标（或目标矩形左上角X坐标）
            end_y: 目标Y坐标（或目标矩形左上角Y坐标）
            end_width: 目标矩形宽度，默认0表示精确终点
            end_height: 目标矩形高度，默认0表示精确终点
            duration: 拖拽持续时间（秒）
            button: 鼠标按钮
            
        Returns:
            ((current_x, current_y), (actual_end_x, actual_end_y)): 起点和实际终点坐标
        """
        try:
            current_x, current_y = pyautogui.position()
            
            # 获取随机终点
            actual_end_x, actual_end_y = self._get_random_point_in_rect(
                end_x, end_y, end_width, end_height
            )
            
            pyautogui.dragTo(actual_end_x, actual_end_y, duration=duration, button=button)
            
            if end_width > 0 or end_height > 0:
                print(f"已从当前位置 ({current_x}, {current_y}) 拖拽到矩形 ({end_x}, {end_y}, {end_width}x{end_height}) 内的 ({actual_end_x}, {actual_end_y})")
            else:
                print(f"已从当前位置 ({current_x}, {current_y}) 拖拽到 ({actual_end_x}, {actual_end_y})")
            
            self.last_mouse_pos = actual_end_x, actual_end_y
            return (current_x, current_y), (actual_end_x, actual_end_y)
            
        except Exception as e:
            print(f"拖拽失败: {e}")
            return (0, 0), (end_x, end_y)
    
    def get_position(self) -> Tuple[int, int]:
        """
        获取当前鼠标位置
        
        Returns:
            (x, y): 当前鼠标坐标
        """
        pos = pyautogui.position()
        return pos.x, pos.y
    
    def get_screen_size(self) -> Tuple[int, int]:
        """
        获取屏幕尺寸
        
        Returns:
            (width, height): 屏幕宽度和高度
        """
        size = pyautogui.size()
        return size.width, size.height
    
    def move_to(self, x: int, y: int, duration: Optional[float] = None) -> None:
        """
        移动鼠标到指定位置（不点击）
        
        Args:
            x: 目标X坐标
            y: 目标Y坐标
            duration: 移动持续时间，None则使用默认值
        """
        if duration is None:
            duration = self.move_duration
        
        try:
            pyautogui.moveTo(x, y, duration=duration)
            print(f"已移动到 ({x}, {y})")
        except Exception as e:
            print(f"移动失败: {e}")


def demo():
    """演示自动点击类的使用"""
    print("=== 自动点击类演示 ===\n")
    
    # 创建自动点击器实例
    clicker = Clicker(move_duration=0.3)
    
    # 获取屏幕信息
    screen_width, screen_height = clicker.get_screen_size()
    print(f"屏幕尺寸: {screen_width} x {screen_height}")
    
    # 获取当前鼠标位置
    current_x, current_y = clicker.get_position()
    print(f"当前鼠标位置: ({current_x}, {current_y})\n")
    
    print("3秒后开始演示...")
    time.sleep(3)
    
    # 演示1: 精确单次点击
    print("\n1. 演示精确单次点击")
    center_x, center_y = screen_width // 2, screen_height // 2
    clicker.click(center_x, center_y)
    time.sleep(1)
    
    # 演示2: 矩形范围内随机点击
    print("\n2. 演示矩形范围内随机点击（100x100区域）")
    clicker.click(center_x - 50, center_y - 50, width=100, height=100)
    time.sleep(1)
    
    # 演示3: 矩形范围内多次随机点击
    print("\n3. 演示矩形范围内连续3次随机点击")
    for i in range(3):
        clicker.click(center_x - 100, center_y - 100, width=200, height=200)
        time.sleep(0.5)
    time.sleep(1)
    
    # 演示4: 双击矩形范围
    print("\n4. 演示矩形范围内双击")
    clicker.double_click(center_x + 50, center_y, width=80, height=80)
    time.sleep(1)
    
    # 演示5: 右键点击矩形范围
    print("\n5. 演示矩形范围内右键点击")
    clicker.right_click(center_x - 100, center_y, width=50, height=50)
    time.sleep(1)
    
    # 演示6: 精确拖拽
    print("\n6. 演示精确拖拽（绘制一条线）")
    start_x, start_y = center_x - 200, center_y
    end_x, end_y = center_x + 200, center_y
    clicker.drag(start_x, start_y, end_x, end_y, duration=1.0)
    time.sleep(1)
    
    # 演示7: 矩形范围内随机拖拽
    print("\n7. 演示矩形范围内随机拖拽")
    clicker.drag(
        center_x - 150, center_y - 100,  # 起始矩形左上角
        center_x + 100, center_y + 50,   # 结束矩形左上角
        start_width=80, start_height=80,  # 起始矩形大小
        end_width=100, end_height=100,    # 结束矩形大小
        duration=1.2
    )
    time.sleep(1)
    
    # 演示8: 从当前位置拖拽到矩形范围
    print("\n8. 演示从当前位置拖拽到矩形范围")
    clicker.drag_to(center_x, center_y - 100, end_width=60, end_height=60, duration=0.8)
    
    print("\n演示完成！")


if __name__ == "__main__":
    # 运行演示
    # 注意：演示会移动你的鼠标，确保不会干扰其他工作
    response = input("是否运行演示？(y/n): ")
    if response.lower() == 'y':
        demo()
    else:
        print("\n使用示例:")
        print("from auto_clicker import AutoClicker")
        print("clicker = AutoClicker()")
        print("\n# 精确点击")
        print("clicker.click(100, 200)")
        print("\n# 矩形范围内随机点击（左上角100,200，宽50，高50）")
        print("clicker.click(100, 200, width=50, height=50)")
        print("\n# 精确拖拽")
        print("clicker.drag(100, 100, 300, 300)")
        print("\n# 矩形范围内随机拖拽")
        print("clicker.drag(100, 100, 300, 300, start_width=50, start_height=50, end_width=80, end_height=80)")