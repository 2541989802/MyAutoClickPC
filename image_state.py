"""
基于图片的状态类
继承状态机框架，实现根据图片识别和点击的状态
"""

from enum import Enum
import random
import time
from typing import Optional, Dict, List, Tuple, Any
from pathlib import Path
import logging

import pyautogui

# 导入现有的类
from state_machine import State
from clicker import Clicker

class ImageState(State):
    """
    基于图片识别的状态类
    根据图片配置执行点击操作，支持点击区域和随机点击
    """
    class ClickAreaOrder(Enum):
        Random = "random",
        Sequence = "sequence"

    # seems name need to also match the image name
    def __init__(self, name: str, config: Dict[str, Any], clicker: Clicker = None):
        """
        初始化图片状态
        
        Args:
            name: 状态名称
            config: 状态配置字典
            clicker: 点击器实例
        """
        super().__init__(name)
        self.config = config
        self.clicker = clicker or Clicker()
        
        # 点击区域信息
        self.click_areas = self._parse_click_areas(config.get('click_areas', []))
        self.click_area_idx = 0
        self.click_area_order = self.ClickAreaOrder(config.get('click_area_order', self.ClickAreaOrder.Random.value))
        self.random_click = config.get('random_click', False)
        self.random_click_box = config.get('random_click_box', [])
        
        # 点击参数
        self.click_delay = config.get('click_delay', 1.0)
        self.max_wait_time = config.get('max_wait_time', 10.0)
        self.retry_count = config.get('retry_count', 3)
        
        # 状态变量
        self.current_retry = 0
        self.last_click_time = 0
        self.clicked_area = None
        
        # 屏幕尺寸
        self.clicker_area_width, self.clicker_area_height = self.clicker.get_screen_size()
        
        self.logger.info(f"初始化图片状态: {name}, 点击区域: {len(self.click_areas)}个, "
                        f"随机点击: {self.random_click}")
    def _set_clicker(self, clicker):
        self.clicker = clicker

    def _parse_click_areas(self, click_areas_config: List[Dict]) -> List[Dict]:
        """
        解析点击区域配置
        
        Args:
            click_areas_config: 点击区域配置列表
            
        Returns:
            解析后的点击区域列表
        """
        parsed_areas = []
        
        for area_config in click_areas_config:
            area = {
                'coords': area_config.get('coords', []),
                'next_state': area_config.get('next_state'),
                'description': area_config.get('description', ''),
                'click_type': area_config.get('click_type', 'single'),  # single, double, right
                'confidence': area_config.get('confidence', 0.8),
            }
            
            # 验证坐标格式
            if len(area['coords']) == 4:
                parsed_areas.append(area)
            else:
                self.logger.warning(f"跳过无效坐标区域: {area['coords']}")
        
        return parsed_areas
    
    def _percentage_to_pixel(self, percentage_coords: List[float]) -> Tuple[int, int, int, int]:
        """
        将百分比坐标转换为像素坐标
        
        Args:
            percentage_coords: 百分比坐标 [x1%, y1%, x2%, y2%]
            
        Returns:
            像素坐标 (x1, y1, width, height)
        """
        if len(percentage_coords) != 4:
            return (0, 0, 0, 0)
        
        x1_pct, y1_pct, x2_pct, y2_pct = percentage_coords
        
        x1 = int(x1_pct * self.clicker_area_width)
        y1 = int(y1_pct * self.clicker_area_height)
        x2 = int(x2_pct * self.clicker_area_width)
        y2 = int(y2_pct * self.clicker_area_height)
        
        width = max(0, x2 - x1)
        height = max(0, y2 - y1)
        
        return (x1, y1, width, height)
    
    def _get_random_point_in_area(self, area_coords: List[float]) -> Tuple[int, int]:
        """
        在区域内获取随机点
        
        Args:
            area_coords: 区域百分比坐标
            
        Returns:
            随机点坐标 (x, y)
        """
        x1, y1, width, height = self._percentage_to_pixel(area_coords)
        
        if width <= 0 or height <= 0:
            return (x1, y1)
        
        random_x = random.randint(x1, x1 + width)
        random_y = random.randint(y1, y1 + height)
        
        return (random_x, random_y)
    
    def _execute_click(self, area: Dict) -> bool:
        """
        执行点击操作
        
        Args:
            area: 点击区域配置
            
        Returns:
            点击是否成功
        """
        try:
            coords = area['coords']
            click_type = area['click_type']
            
            # 转换为像素坐标
            x1, y1, width, height = self._percentage_to_pixel(coords)
            
            # 根据点击类型执行不同操作
            if click_type == 'double':
                self.clicker.double_click(x1, y1, width, height)
            elif click_type == 'right':
                self.clicker.right_click(x1, y1, width, height)
            else:  # single click
                self.clicker.click(x1, y1, width, height)
            
            self.logger.info(f"在区域 {area.get('description', '未知')} 执行{click_type}点击")
            return True
            
        except Exception as e:
            self.logger.error(f"点击执行失败: {e}")
            return False
    
    def _execute_random_click(self) -> bool:
        """
        执行随机点击
        
        Returns:
            点击是否成功
        """
        try:
            if not self.random_click_box:
                # 如果没有指定随机点击区域，在整个屏幕随机点击
                x = random.randint(0, self.clicker_area_width)
                y = random.randint(0, self.clicker_area_height)
                self.clicker.click(x, y)
                self.logger.info(f"在全屏随机点击: ({x}, {y})")
            else:
                # 在指定区域内随机点击
                x, y = self._get_random_point_in_area(self.random_click_box)
                self.clicker.click(x, y)
                self.logger.info(f"在随机区域点击: ({x}, {y})")
            
            return True
            
        except Exception as e:
            self.logger.error(f"随机点击失败: {e}")
            return False
    
    def _select_click_area(self) -> Optional[Dict]:
        """
        选择要点击的区域
        可以重写此方法实现自定义的选择逻辑
        
        Returns:
            选择的点击区域配置
        """
        if not self.click_areas:
            return None
        match self.click_area_order:
            case self.ClickAreaOrder.Sequence:
                print(f"_select_click_area: ClickAreaOrder.Sequence[{self.click_area_idx}]")
                area = None
                if(self.click_area_idx!=len(self.click_areas)):
                    area = self.click_areas[self.click_area_idx]
                self.click_area_idx = (self.click_area_idx + 1) % (len(self.click_areas)+1)
                return area
            case _:
                print("_select_click_area: _")
                # 默认实现：随机选择一个区域
                if self.click_area_idx==0:
                    self.click_area_idx = -1
                    return random.choice(self.click_areas)
                else:
                    self.click_area_idx = 0
                    return None
            
    
    def _should_click(self) -> bool:
        """
        判断是否应该执行点击
        可以重写此方法实现自定义的点击条件判断
        
        Returns:
            是否应该点击
        """
        current_time = time.time()
        
        # 检查点击延迟
        if current_time - self.last_click_time < self.click_delay:
            return False
        
        # 检查重试次数
        if self.current_retry >= self.retry_count:
            self.logger.warning(f"达到最大重试次数: {self.retry_count}")
            return False
        
        # 检查等待时间
        if self.get_elapsed_time() > self.max_wait_time:
            self.logger.warning(f"超过最大等待时间: {self.max_wait_time}秒")
            return False
        
        return True
    
    def _get_next_state_from_area(self, area: Dict) -> Optional[State]:
        """
        从点击区域获取下一个状态
        可以重写此方法实现自定义的状态转换逻辑
        
        Args:
            area: 点击区域配置
            
        Returns:
            下一个状态实例
        """
        next_state_name = area.get('next_state')
        if not next_state_name:
            return None
        
        # 这里需要根据状态名称创建对应的状态实例
        # 实际使用时需要根据具体状态类实现
        return self._create_state_instance(next_state_name)
    
    def _create_state_instance(self, state_name: str) -> Optional[State]:
        """
        根据状态名称创建状态实例
        需要根据具体项目实现
        
        Args:
            state_name: 状态名称
            
        Returns:
            状态实例
        """
        # 这里只是示例，实际使用时需要根据具体状态类实现
        # 例如：从状态工厂或注册表中获取状态类
        self.logger.info(f"需要创建状态实例: {state_name}")
        return None
    
    def process(self) -> Optional[State]:
        """
        状态处理逻辑
        执行图片识别和点击操作
        
        Returns:
            下一个状态或None
        """
        # 检查是否应该执行点击
        if not self._should_click():
            return None
        
        try:
            # 选择点击区域
            selected_area = self._select_click_area()
            
            if selected_area:
                while (selected_area!=None):
                    # 执行区域点击
                    if self._execute_click(selected_area):
                        self.last_click_time = time.time()
                        self.clicked_area = selected_area
                        
                        print(f"pyautogui.position(){pyautogui.position()}")
                        # 获取下一个状态
                    else:
                        self.current_retry += 1
                        self.logger.warning(f"点击失败，重试次数: {self.current_retry}")
                        return None
                    selected_area = self._select_click_area()
                
                next_state = self._get_next_state_from_area(self.clicked_area)
                if next_state:
                    self.logger.info(f"点击成功，转换到状态: {next_state.name}")
                    return next_state
                else:
                    self.logger.info("点击成功，但没有指定下一个状态")
                    return None
            elif self.random_click:
                # 执行随机点击
                if self._execute_random_click():
                    self.last_click_time = time.time()
                    self.logger.info("随机点击成功")
                    
                    # 随机点击后的状态转换逻辑
                    next_state = self._handle_random_click_result()
                    return next_state
                else:
                    self.current_retry += 1
                    self.logger.warning(f"随机点击失败，重试次数: {self.current_retry}")
                    return None
            
            else:
                self.logger.warning("没有可用的点击区域，且未启用随机点击")
                return None
                
        except Exception as e:
            self.logger.error(f"状态处理异常: {e}")
            self.current_retry += 1
            return None
    
    def _handle_random_click_result(self) -> Optional[State]:
        """
        处理随机点击后的结果
        可以重写此方法实现自定义的随机点击后逻辑
        
        Returns:
            下一个状态
        """
        # 默认实现：随机点击后不进行状态转换
        return None
    
    def get_click_info(self) -> Dict[str, Any]:
        """
        获取点击信息
        
        Returns:
            点击信息字典
        """
        return {
            'click_areas': self.click_areas,
            'random_click': self.random_click,
            'random_click_box': self.random_click_box,
            'clicked_area': self.clicked_area,
            'current_retry': self.current_retry,
            'last_click_time': self.last_click_time,
        }


class TemplateMatchingImageState(ImageState):
    """
    支持模板匹配的图片状态类
    继承ImageState，增加图片识别功能
    """
    
    def __init__(self, name: str, config: Dict[str, Any], clicker: Clicker = None):
        super().__init__(name, config, clicker)
        
        # 图片识别相关配置
        self.template_path = config.get('template_path')
        self.confidence_threshold = config.get('confidence_threshold', 0.8)
        self.enable_template_matching = config.get('enable_template_matching', False)
        
        # 识别结果
        self.last_match_position = None
        self.last_match_confidence = 0.0
        
        self.logger.info(f"初始化模板匹配状态: {name}, 模板匹配: {self.enable_template_matching}")
    
    def _template_match(self) -> Tuple[bool, Tuple[int, int, int, int], float]:
        """
        执行模板匹配
        需要实现具体的图片识别逻辑
        
        Returns:
            (是否匹配成功, 匹配位置(x,y,w,h), 置信度)
        """
        # 这里需要实现具体的模板匹配逻辑
        # 可以使用OpenCV、pyautogui等库
        
        # 示例实现（需要安装相关库）
        try:
            import pyautogui
            
            if not self.template_path or not Path(self.template_path).exists():
                return False, (0, 0, 0, 0), 0.0
            
            # 使用pyautogui进行模板匹配
            result = pyautogui.locateOnScreen(
                self.template_path,
                confidence=self.confidence_threshold
            )
            
            if result:
                x, y, w, h = result
                self.last_match_position = (x, y, w, h)
                self.last_match_confidence = self.confidence_threshold
                return True, (x, y, w, h), self.confidence_threshold
            else:
                return False, (0, 0, 0, 0), 0.0
                
        except ImportError:
            self.logger.warning("未安装模板匹配所需的库")
            return False, (0, 0, 0, 0), 0.0
        except Exception as e:
            self.logger.error(f"模板匹配失败: {e}")
            return False, (0, 0, 0, 0), 0.0
    
    def process(self) -> Optional[State]:
        """
        重写处理逻辑，支持模板匹配
        """
        # 如果启用模板匹配，先进行图片识别
        if self.enable_template_matching:
            matched, position, confidence = self._template_match()
            
            if not matched:
                self.logger.debug("模板匹配未找到目标")
                return None
            
            self.logger.info(f"模板匹配成功，位置: {position}, 置信度: {confidence}")
        
        # 调用父类的处理逻辑
        return super().process()


# ============================================================================
# 使用示例和演示
# ============================================================================

def create_example_image_state() -> ImageState:
    """创建示例图片状态"""
    
    # 示例配置
    example_config = {
        'state_name': 'MainMenuState',
        'click_areas': [
            {
                'coords': [0.1, 0.2, 0.3, 0.3],  # 百分比坐标
                'next_state': 'SettingsState',
                'description': '设置按钮',
                'click_type': 'single',
                'confidence': 0.9
            },
            {
                'coords': [0.1, 0.4, 0.3, 0.5],
                'next_state': 'StartGameState',
                'description': '开始游戏按钮',
                'click_type': 'double',
                'confidence': 0.8
            },
            {
                'coords': [0.1, 0.6, 0.3, 0.7],
                'next_state': 'ExitState',
                'description': '退出按钮',
                'click_type': 'right',
                'confidence': 0.7
            }
        ],
        'random_click': True,
        'random_click_box': [0.5, 0.1, 0.9, 0.9],
        'click_delay': 2.0,
        'max_wait_time': 30.0,
        'retry_count': 3
    }
    
    # 创建点击器
    clicker = Clicker(move_duration=0.3)
    
    # 创建图片状态
    image_state = ImageState('MainMenu', example_config, clicker)
    
    return image_state


class DemoNextState(State):
    """演示用的下一个状态"""
    
    def __init__(self, name: str = "DemoNextState"):
        super().__init__(name)
        self.wait_time = 2.0
    
    def process(self) -> Optional[State]:
        if self.get_elapsed_time() >= self.wait_time:
            self.logger.info(f"{self.name} 完成，返回主菜单状态")
            # 返回一个模拟的图片状态
            return create_example_image_state()
        return None


class CustomImageState(ImageState):
    """
    自定义图片状态示例
    演示如何重写方法实现自定义逻辑
    """
    
    def _select_click_area(self) -> Optional[Dict]:
        """重写区域选择逻辑：按置信度排序选择最高区域"""
        if not self.click_areas:
            return None
        
        # 按置信度排序
        sorted_areas = sorted(self.click_areas, key=lambda x: x.get('confidence', 0), reverse=True)
        
        # 选择置信度最高的区域
        if sorted_areas and sorted_areas[0].get('confidence', 0) > 0.7:
            return sorted_areas[0]
        
        return None
    
    def _should_click(self) -> bool:
        """重写点击条件：添加额外的条件检查"""
        if not super()._should_click():
            return False
        
        # 添加自定义条件
        # 例如：只在特定时间点击，或者检查某些状态变量
        
        return True
    
    def _get_next_state_from_area(self, area: Dict) -> Optional[State]:
        """重写状态转换逻辑"""
        next_state_name = area.get('next_state')
        
        if next_state_name == 'DemoNextState':
            return DemoNextState()
        
        # 其他状态转换逻辑...
        return super()._get_next_state_from_area(area)


def demo_image_state():
    """演示图片状态的使用"""
    print("\n" + "=" * 60)
    print("图片状态类演示")
    print("=" * 60)
    
    # 创建图片状态
    image_state = create_example_image_state()
    
    # 演示点击信息获取
    click_info = image_state.get_click_info()
    print(f"点击区域数量: {len(click_info['click_areas'])}")
    print(f"随机点击: {click_info['random_click']}")
    print(f"当前重试次数: {click_info['current_retry']}")
    
    # 演示坐标转换
    test_coords = [0.1, 0.2, 0.3, 0.3]
    pixel_coords = image_state._percentage_to_pixel(test_coords)
    print(f"坐标转换示例: {test_coords} -> {pixel_coords}")
    
    # 演示自定义状态
    custom_config = {
        'state_name': 'CustomState',
        'click_areas': [
            {
                'coords': [0.2, 0.3, 0.4, 0.4],
                'next_state': 'DemoNextState',
                'description': '演示按钮',
                'confidence': 0.9
            }
        ],
        'random_click': False
    }
    
    custom_state = CustomImageState('CustomState', custom_config)
    print(f"创建自定义状态: {custom_state.name}")
    
    print("\n演示完成！")


if __name__ == "__main__":
    # 运行演示
    demo_image_state()