"""
基于图片的状态机系统
整合图片识别、状态管理和可视化功能
"""

import os
import json
import pyautogui
import yaml
import time
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime

# 导入现有的类
from state_machine import State, StateMachine
from image_matcher import ImageMatcher, MatchMethod, MatchResult
from image_state import ImageState, TemplateMatchingImageState
from states.image_state_info import StateVisualizer
from clicker import Clicker


from state_machine import State, StateMachine
from image_matcher import ImageMatcher, MatchMethod, MatchResult
from image_state import ImageState, TemplateMatchingImageState
from states.image_state_info import StateVisualizer
from clicker import Clicker

class OffsetAwareClicker(Clicker):
    """支持offset坐标转换的Clicker子类"""
    
    def __init__(self, state_machine):
        super().__init__()
        self.state_machine = state_machine
    
    def click(self, x: int, y: int, width: int = 0, height: int = 0,
              button: str = 'left', clicks: int = 1, interval: float = 0.0) -> Tuple[int, int]:
        abs_x, abs_y = self.state_machine._calculate_absolute_position(x, y)
        return super().click(abs_x, abs_y, width, height, button, clicks, interval)

class ImageStateMachine(StateMachine):
    """
    基于图片识别的状态机 - 支持Offset
    """
    
    def __init__(self, image_folder: str, config_folder: str, 
                 visualization_folder: str = None,
                 match_method: MatchMethod = MatchMethod.COMBINED,
                 name: str = "ImageStateMachine",
                 state_instance: List[Tuple[ImageState, str]] = [],
                 global_data = {}):
        
        # 初始化基础状态机
        initial_state = ImageState("Initial", {})
        super().__init__(initial_state, name)
        
        # 文件夹路径
        self.image_folder = Path(image_folder)
        self.config_folder = Path(config_folder)
        self.visualization_folder = Path(visualization_folder) if visualization_folder else None
        
        # 截图区域（支持offset）
        self.screenshot_region = None  # (left, top, right, bottom)
        
        # 图片匹配器
        self.matcher = ImageMatcher(method=match_method)
        self.match_threshold = 0.4
        print(f"置信度阈值self.match_threshold{self.match_threshold}")
        
        # 可视化工具
        self.visualizer = StateVisualizer()
        self.clicker = OffsetAwareClicker(self)

        # 状态管理
        self.global_data = global_data
        self.image_states: Dict[str, ImageState] = {}
        self.state_images = {}
        for stat, path in state_instance:
            stat._set_clicker(self.clicker)
            stat.set_global_shared_data(self.global_data)
            self.image_states[stat.name] = stat
            self.state_images[stat.name] = path
        self.state_configs = {}
        
        # 匹配状态
        self.current_match_result = None
        self.last_match_time = 0
        self.match_interval = 2.0
        self.running = True
        
        # 创建文件夹并加载状态
        self._create_folders()
        self._load_all_states()
        
        if self.visualization_folder:
            self._generate_visualizations()
        
        self.logger.info(f"图片状态机初始化完成，加载 {len(self.image_states)} 个状态")
    
    def set_screenshot_region(self, region: Tuple[int, int, int, int]):
        """
        设置截图区域（支持offset计算）
        
        Args:
            region: (left, top, right, bottom) 截图区域
        """
        self.screenshot_region = region
        self.logger.info(f"设置截图区域: {region}")
        left, top, right, bottom = self.screenshot_region
        for k in self.image_states:
            v = self.image_states[k]
            v.clicker_area_height = bottom - top
            v.clicker_area_width = right - left
    
    def _calculate_absolute_position(self, relative_x: float, relative_y: float) -> Tuple[int, int]:
        """
        计算相对坐标的绝对位置（考虑offset）
        
        Args:
            relative_x: 相对X pixel坐标
            relative_y: 相对Y pixel坐标
            
        Returns:
            (x, y) 绝对坐标
        """
        screen_width, screen_height = pyautogui.size()
        if not self.screenshot_region:
            # 如果没有设置截图区域，使用全屏坐标
            return (int(relative_x * screen_width), 
                    int(relative_y * screen_height))
        
        left, top, right, bottom = self.screenshot_region
        
        abs_x = left + relative_x
        abs_y = top + relative_y
        
        return (abs_x, abs_y)
    
    def _create_state_instance(self, state_name: str, config: Dict) -> Optional[ImageState]:
        """
        创建支持offset的状态实例
        """
        try:
            enable_template = config.get('enable_template_matching', False)
            
            if enable_template:
                state = TemplateMatchingImageState(state_name, config, self.clicker)
            else:
                state = ImageState(state_name, config, self.clicker)
            
            if self.screenshot_region:
                left, top, right, bottom = self.screenshot_region
                state.clicker_area_height = bottom - top
                state.clicker_area_width = right - left
                
            state.set_global_shared_data(self.global_data)

            return state
            
        except Exception as e:
            self.logger.error(f"创建状态 {state_name} 失败: {e}")
            return None
    
    def _take_screenshot(self) -> Optional[str]:
        """
        截取屏幕截图（支持指定区域）
        """
        try:
            import pyautogui
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_path = Path("temp_screenshot.png")
            
            if self.screenshot_region:
                # 截取指定区域
                screenshot = pyautogui.screenshot(region=self.screenshot_region)
            else:
                # 截取全屏
                screenshot = pyautogui.screenshot()
            
            screenshot.save(screenshot_path)
            return str(screenshot_path)
            
        except Exception as e:
            self.logger.error(f"截图失败: {e}")
            return None
    
    def _match_current_state(self) -> Optional[MatchResult]:
        """
        匹配当前状态（支持offset区域）
        """
        current_time = time.time()
        
        if current_time - self.last_match_time < self.match_interval:
            return self.current_match_result
        
        try:
            screenshot_path = self._take_screenshot()
            if not screenshot_path:
                return self.current_match_result
            
            results = self.matcher.find_match(screenshot_path, top_k=1)
            if not results:
                return None
            
            best_match = results[0]
            self.last_match_time = current_time
            if best_match.similarity >= self.match_threshold:
                self.current_match_result = best_match
                return best_match
            else:
                print(f"最佳匹配{best_match}")
                print(f"匹配置信度不足: {best_match.similarity:.4f} < {self.match_threshold}")
                self.logger.debug(f"匹配置信度不足: {best_match.similarity:.4f} < {self.match_threshold}")
                return None
            
        except Exception as e:
            self.logger.error(f"状态匹配失败: {e}")
            return self.current_match_result
    
    def _create_folders(self) -> None:
        """创建必要的文件夹"""
        self.image_folder.mkdir(parents=True, exist_ok=True)
        self.config_folder.mkdir(parents=True, exist_ok=True)
        
        if self.visualization_folder:
            self.visualization_folder.mkdir(parents=True, exist_ok=True)
    
    def _load_all_states(self) -> None:
        """加载所有图片状态"""
        # 获取所有配置文件
        config_files = []
        for ext in ['*.json', '*.yaml', '*.yml']:
            config_files.extend(self.config_folder.glob(ext))
        
        if not config_files:
            self.logger.warning(f"在 {self.config_folder} 中未找到配置文件")
            return
        
        # 加载每个配置文件
        for config_file in config_files:
            try:
                # 加载配置
                if config_file.suffix.lower() in ['.json']:
                    with open(config_file, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                else:  # yaml/yml
                    with open(config_file, 'r', encoding='utf-8') as f:
                        config = yaml.safe_load(f)
                
                # 获取状态名称
                state_name = config.get('state_name', config_file.stem)
                
                # 查找对应的图片文件
                image_path = self._find_image_for_state(state_name)
                if not image_path:
                    self.logger.warning(f"未找到状态 {state_name} 的图片文件")
                    continue
                
                # 创建状态实例
                state = self._create_state_instance(state_name, config)
                if state and state_name not in self.image_states:
                    self.image_states[state_name] = state
                    self.state_images[state_name] = image_path
                    self.state_configs[state_name] = config
                    self.logger.info(f"加载状态: {state_name}")
                elif state_name in self.image_states:
                    self.logger.info(f"状态重复，跳过重复状态加载，保留第一次加载: {state_name}")
                
            except Exception as e:
                self.logger.error(f"加载配置文件 {config_file} 失败: {e}")
        
        # 将图片添加到匹配器数据库
        image_paths = list(self.state_images.values())
        if image_paths:
            self.matcher.add_database_images(image_paths)
            self.logger.info(f"添加 {len(image_paths)} 张图片到匹配器数据库")
        
        # 设置初始状态（使用第一个加载的状态）
        if self.image_states:
            first_state_name = list(self.image_states.keys())[0]
            self.current_state = self.image_states[first_state_name]
            self.current_state.state_machine = self
            self.current_state.entry()
            self.logger.info(f"设置初始状态: {first_state_name}")
    
    def _find_image_for_state(self, state_name: str) -> Optional[str]:
        """
        为状态查找对应的图片文件
        
        Args:
            state_name: 状态名称
            
        Returns:
            图片文件路径，如果未找到返回None
        """
        # 尝试多种可能的文件名
        possible_names = [
            state_name,
            state_name.lower(),
            state_name.replace(' ', '_'),
            state_name.replace(' ', ''),
        ]
        
        # 支持的图片格式
        extensions = ['.jpg', '.jpeg', '.png', '.bmp']
        
        for name in possible_names:
            for ext in extensions:
                image_path = self.image_folder / f"{name}{ext}"
                if image_path.exists():
                    return str(image_path)
        
        return None
    
    def _generate_visualizations(self) -> None:
        """为所有状态生成可视化图片"""
        if not self.visualization_folder:
            return
        
        self.logger.info("生成状态可视化图片...")
        
        for state_name, config in self.state_configs.items():
            image_path = self.state_images.get(state_name)
            if not image_path or not Path(image_path).exists():
                self.logger.warning(f"无法为状态 {state_name} 生成可视化：图片不存在")
                continue
            
            try:
                # 创建临时配置文件
                temp_config_path = self.visualization_folder / f"temp_{state_name}.json"
                with open(temp_config_path, 'w', encoding='utf-8') as f:
                    json.dump(config, f, indent=2, ensure_ascii=False)
                
                # 生成可视化图片
                output_path = self.visualization_folder / f"{state_name}_visualization.jpg"
                
                self.visualizer.visualize(
                    image_path=image_path,
                    config_path=str(temp_config_path),
                    output_path=str(output_path),
                    show=False
                )
                
                self.logger.info(f"生成状态 {state_name} 的可视化图片: {output_path}")
                
                # 删除临时配置文件
                temp_config_path.unlink(missing_ok=True)
                
            except Exception as e:
                self.logger.error(f"生成状态 {state_name} 的可视化失败: {e}")
    
    def _transition_to_matched_state(self, match_result: MatchResult) -> bool:
        """
        转换到匹配的状态
        
        Args:
            match_result: 匹配结果
            
        Returns:
            是否成功转换
        """
        # 从图片路径获取状态名称
        image_path = Path(match_result.image_path)
        state_name = None
        
        # 查找对应的状态名称
        for name, path in self.state_images.items():
            if Path(path).samefile(image_path):
                state_name = name
                break
        
        if not state_name:
            self.logger.error(f"未找到图片对应的状态: {image_path}")
            return False
        
        # 检查是否已经是当前状态
        if self.current_state and self.current_state.name == state_name:
            return True
        
        # 获取新状态实例
        new_state = self.image_states.get(state_name)
        if not new_state:
            self.logger.error(f"未找到状态实例: {state_name}")
            return False
        
        # 执行状态转换
        self._transition_to(new_state)
        return True
    
    def update(self) -> bool:
        """
        重写更新逻辑：使用图片匹配确定当前状态
        
        Returns:
            bool: 是否继续运行
        """
        if self.paused or not self.running:
            return self.running
        
        try:
            # 1. 匹配当前状态
            match_result = self._match_current_state()
            
            if match_result:
                # 2. 如果匹配到新状态，进行转换
                if not self._transition_to_matched_state(match_result):
                    self.logger.warning("状态转换失败")
                    return False
                
                # 记录匹配信息
                self.logger.debug(f"匹配到状态: {self.current_state.name}, "
                                f"相似度: {match_result.similarity:.4f}")
            
            # 3. 执行当前状态的process方法
            if self.current_state:
                next_state = self.current_state.process()
                
                # 4. 如果process返回新状态，重新进行图片匹配
                if next_state is not None:
                    self.logger.info(f"状态 {self.current_state.name} 请求转换，重新匹配状态...")
                    # 强制立即重新匹配
                    self.last_match_time = 0
                    # 这里不直接转换，而是等待下次匹配
            
            return True
            
        except Exception as e:
            self.logger.error(f"状态机更新失败: {e}")
            return False
    
    def get_current_match_info(self) -> Dict[str, Any]:
        """
        获取当前匹配信息
        
        Returns:
            匹配信息字典
        """
        if not self.current_match_result:
            return {}
        
        return {
            'matched_state': self.current_state.name if self.current_state else None,
            'similarity': self.current_match_result.similarity,
            'method': self.current_match_result.method,
            'match_details': self.current_match_result.match_details,
            'last_match_time': self.last_match_time,
        }
    
    def get_available_states(self) -> List[str]:
        """
        获取所有可用的状态名称
        
        Returns:
            状态名称列表
        """
        return list(self.image_states.keys())
    
    def get_state_info(self, state_name: str) -> Optional[Dict[str, Any]]:
        """
        获取状态信息
        
        Args:
            state_name: 状态名称
            
        Returns:
            状态信息字典
        """
        if state_name not in self.image_states:
            return None
        
        state = self.image_states[state_name]
        config = self.state_configs.get(state_name, {})
        image_path = self.state_images.get(state_name)
        
        return {
            'name': state_name,
            'config': config,
            'image_path': image_path,
            'click_info': state.get_click_info() if hasattr(state, 'get_click_info') else {},
        }
    
    def force_state_transition(self, state_name: str) -> bool:
        """
        强制转换到指定状态
        
        Args:
            state_name: 目标状态名称
            
        Returns:
            是否转换成功
        """
        if state_name not in self.image_states:
            self.logger.error(f"状态不存在: {state_name}")
            return False
        
        new_state = self.image_states[state_name]
        self._transition_to(new_state)
        self.logger.info(f"强制转换到状态: {state_name}")
        return True
    
    def set_match_threshold(self, threshold: float) -> None:
        """
        设置匹配阈值
        
        Args:
            threshold: 匹配阈值 (0.0-1.0)
        """
        self.match_threshold = max(0.0, min(1.0, threshold))
        self.logger.info(f"设置匹配阈值为: {self.match_threshold}")
    
    def set_match_interval(self, interval: float) -> None:
        """
        设置匹配间隔
        
        Args:
            interval: 匹配间隔（秒）
        """
        self.match_interval = max(0.1, interval)
        self.logger.info(f"设置匹配间隔为: {self.match_interval}秒")


class DemoImageStateMachine(ImageStateMachine):
    """
    演示用的图片状态机
    添加演示专用的功能
    """
    
    def __init__(self, image_folder: str, config_folder: str, 
                 visualization_folder: str = None):
        super().__init__(image_folder, config_folder, visualization_folder)
        
        # 演示统计
        self.match_count = 0
        self.successful_matches = 0
        
    def _match_current_state(self) -> Optional[MatchResult]:
        """重写匹配方法，添加统计功能"""
        result = super()._match_current_state()
        
        self.match_count += 1
        if result and result.similarity >= self.match_threshold:
            self.successful_matches += 1
        
        return result
    
    def get_demo_statistics(self) -> Dict[str, Any]:
        """获取演示统计信息"""
        return {
            'total_matches': self.match_count,
            'successful_matches': self.successful_matches,
            'success_rate': self.successful_matches / self.match_count if self.match_count > 0 else 0,
            'available_states': len(self.get_available_states()),
            'current_state': self.get_current_state_name(),
            'match_threshold': self.match_threshold,
        }


# ============================================================================
# 工具函数和演示
# ============================================================================

def create_sample_state_files(output_dir: str = "sample_states") -> None:
    """
    创建示例状态文件和配置
    
    Args:
        output_dir: 输出目录
    """
    output_path = Path(output_dir)
    
    # 创建子目录
    image_dir = output_path / "images"
    config_dir = output_path / "configs"
    viz_dir = output_path / "visualizations"
    
    image_dir.mkdir(parents=True, exist_ok=True)
    config_dir.mkdir(parents=True, exist_ok=True)
    viz_dir.mkdir(parents=True, exist_ok=True)
    
    # 示例状态配置
    sample_states = [
        {
            'name': 'MainMenu',
            'config': {
                "state_name": "MainMenu",
                "click_areas": [
                    {
                        "coords": [0.1, 0.2, 0.3, 0.3],
                        "next_state": "Settings",
                        "description": "设置按钮",
                        "click_type": "single",
                        "confidence": 0.9
                    },
                    {
                        "coords": [0.1, 0.4, 0.3, 0.5],
                        "next_state": "GamePlay",
                        "description": "开始游戏",
                        "click_type": "single",
                        "confidence": 0.8
                    }
                ],
                "random_click": True,
                "random_click_box": [0.5, 0.1, 0.8, 0.9],
                "click_delay": 2.0,
                "max_wait_time": 30.0,
                "retry_count": 3
            }
        },
        {
            'name': 'Settings',
            'config': {
                "state_name": "Settings",
                "click_areas": [
                    {
                        "coords": [0.8, 0.1, 0.95, 0.15],
                        "next_state": "MainMenu",
                        "description": "返回主菜单",
                        "click_type": "single",
                        "confidence": 0.9
                    }
                ],
                "random_click": False,
                "click_delay": 1.0,
                "max_wait_time": 20.0,
                "retry_count": 2
            }
        },
        {
            'name': 'GamePlay',
            'config': {
                "state_name": "GamePlay",
                "click_areas": [
                    {
                        "coords": [0.4, 0.4, 0.6, 0.6],
                        "next_state": "MainMenu",
                        "description": "游戏区域",
                        "click_type": "single",
                        "confidence": 0.7
                    }
                ],
                "random_click": True,
                "random_click_box": [0.1, 0.1, 0.9, 0.9],
                "click_delay": 0.5,
                "max_wait_time": 60.0,
                "retry_count": 5
            }
        }
    ]
    
    # 创建配置文件
    for state in sample_states:
        config_path = config_dir / f"{state['name']}.json"
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(state['config'], f, indent=2, ensure_ascii=False)
    
    print(f"创建示例状态文件在: {output_path}")
    print(f"请手动添加对应的图片文件到: {image_dir}")


def demo_image_state_machine():
    """演示图片状态机的使用"""
    print("\n" + "=" * 60)
    print("图片状态机演示")
    print("=" * 60)
    
    # 检查是否有示例文件
    sample_dir = "sample_states"
    if not Path(sample_dir).exists():
        print("创建示例文件...")
        create_sample_state_files(sample_dir)
        print("请先添加图片文件到 sample_states/images/ 目录")
        return
    
    # 创建图片状态机
    try:
        state_machine = DemoImageStateMachine(
            image_folder=f"{sample_dir}/images",
            config_folder=f"{sample_dir}/configs",
            visualization_folder=f"{sample_dir}/visualizations"
        )
        
        # 显示状态信息
        print(f"\n加载的状态数量: {len(state_machine.get_available_states())}")
        print("可用状态:", state_machine.get_available_states())
        
        # 显示状态机配置
        print(f"\n状态机配置:")
        print(f"匹配阈值: {state_machine.match_threshold}")
        print(f"匹配间隔: {state_machine.match_interval}秒")
        
        # 演示手动状态转换
        available_states = state_machine.get_available_states()
        if available_states:
            print(f"\n演示手动状态转换到: {available_states[0]}")
            state_machine.force_state_transition(available_states[0])
        
        # 演示获取状态信息
        if available_states:
            state_info = state_machine.get_state_info(available_states[0])
            if state_info:
                print(f"\n状态 {available_states[0]} 的信息:")
                print(f"图片路径: {state_info.get('image_path', 'N/A')}")
                print(f"点击区域: {len(state_info.get('config', {}).get('click_areas', []))}个")
        
        print("\n演示完成！")
        print("注意：实际运行需要真实的图片文件和屏幕截图功能")
        
    except Exception as e:
        print(f"演示失败: {e}")
        import traceback
        traceback.print_exc()


def run_image_state_machine(image_folder: str, config_folder: str, 
                           max_iterations: int = 100, delay: float = 1.0):
    """
    运行图片状态机
    
    Args:
        image_folder: 图片文件夹路径
        config_folder: 配置文件文件夹路径
        max_iterations: 最大迭代次数
        delay: 每次迭代延迟
    """
    print("启动图片状态机...")
    
    try:
        # 创建状态机
        state_machine = ImageStateMachine(
            image_folder=image_folder,
            config_folder=config_folder,
            visualization_folder="state_visualizations"
        )
        
        # 运行状态机
        state_machine.run(max_iterations=max_iterations, delay=delay)
        
        # 显示统计信息
        state_machine.print_statistics()
        
        # 显示匹配统计（如果是演示状态机）
        if isinstance(state_machine, DemoImageStateMachine):
            stats = state_machine.get_demo_statistics()
            print(f"\n图片匹配统计:")
            print(f"总匹配次数: {stats['total_matches']}")
            print(f"成功匹配: {stats['successful_matches']}")
            print(f"成功率: {stats['success_rate']:.2%}")
        
    except KeyboardInterrupt:
        print("\n用户中断")
    except Exception as e:
        print(f"运行失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) == 3:
        # 命令行模式
        image_folder = sys.argv[1]
        config_folder = sys.argv[2]
        
        run_image_state_machine(image_folder, config_folder)
        
    else:
        # 演示模式
        demo_image_state_machine()
        
        # 使用示例
        print("\n使用示例:")
        print("python image_state_machine.py <图片文件夹> <配置文件夹>")
        print("python image_state_machine.py ./images ./configs")