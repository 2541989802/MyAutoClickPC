"""
图片状态配置可视化工具
读取图片和配置文件，显示点击区域和状态转换
"""

import cv2
import json
import yaml
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any


class StateVisualizer:
    """状态可视化工具"""
    
    def __init__(self):
        self.colors = {
            'box': (0, 255, 0),        # 绿色 - 点击区域边框
            'text_bg': (0, 0, 0),      # 黑色 - 文字背景
            'text': (255, 255, 255),   # 白色 - 文字
            'random_box': (255, 0, 0), # 蓝色 - 随机点击区域
            'title': (0, 255, 255),    # 黄色 - 状态标题
        }
        
    def load_config(self, config_path: str) -> Dict[str, Any]:
        """
        加载配置文件
        
        Args:
            config_path: 配置文件路径（支持JSON或YAML）
            
        Returns:
            配置字典
        """
        config_path = Path(config_path)
        
        if not config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_path}")
        
        # 根据文件扩展名选择解析方式
        if config_path.suffix.lower() in ['.json']:
            with open(config_path, 'r', encoding='utf-8') as f:
                print(f.read(), flush=True)
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
        elif config_path.suffix.lower() in ['.yaml', '.yml']:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
        else:
            raise ValueError(f"不支持的配置文件格式: {config_path.suffix}")
        
        return config
    
    def percentage_to_pixel(self, image_shape: Tuple[int, int], 
                           percentage_coords: List[float]) -> List[int]:
        """
        将百分比坐标转换为像素坐标
        
        Args:
            image_shape: 图片尺寸 (height, width)
            percentage_coords: 百分比坐标 [x1%, y1%, x2%, y2%]
            
        Returns:
            像素坐标 [x1, y1, x2, y2]
        """
        height, width = image_shape[:2]
        x1_pct, y1_pct, x2_pct, y2_pct = percentage_coords
        
        x1 = int(x1_pct * width)
        y1 = int(y1_pct * height)
        x2 = int(x2_pct * width)
        y2 = int(y2_pct * height)
        
        return [x1, y1, x2, y2]
    
    def draw_text_with_background(self, image: np.ndarray, text: str, 
                                  position: Tuple[int, int], 
                                  font_scale: float = 0.6,
                                  thickness: int = 2,
                                  text_color: Tuple[int, int, int] = None,
                                  bg_color: Tuple[int, int, int] = None) -> None:
        """
        绘制带背景的文字
        
        Args:
            image: 图片
            text: 文字内容
            position: 位置 (x, y)
            font_scale: 字体大小
            thickness: 字体粗细
            text_color: 文字颜色
            bg_color: 背景颜色
        """
        if text_color is None:
            text_color = self.colors['text']
        if bg_color is None:
            bg_color = self.colors['text_bg']
        
        font = cv2.FONT_HERSHEY_SIMPLEX
        
        # 获取文字尺寸
        (text_width, text_height), baseline = cv2.getTextSize(
            text, font, font_scale, thickness
        )
        
        x, y = position
        
        # 绘制背景矩形
        padding = 5
        cv2.rectangle(
            image,
            (x - padding, y - text_height - padding),
            (x + text_width + padding, y + baseline + padding),
            bg_color,
            -1
        )
        
        # 绘制文字
        cv2.putText(
            image,
            text,
            (x, y),
            font,
            font_scale,
            text_color,
            thickness,
            cv2.LINE_AA
        )
    
    def draw_click_areas(self, image: np.ndarray, 
                        click_areas: List[Dict[str, Any]]) -> np.ndarray:
        """
        绘制点击区域
        
        Args:
            image: 原始图片
            click_areas: 点击区域列表
            
        Returns:
            绘制后的图片
        """
        result = image.copy()
        height, width = result.shape[:2]
        
        for i, area in enumerate(click_areas):
            # 获取百分比坐标
            coords_pct = area.get('coords', [])
            if len(coords_pct) != 4:
                print(f"警告: 区域 {i} 坐标格式错误")
                continue
            
            # 转换为像素坐标
            x1, y1, x2, y2 = self.percentage_to_pixel((height, width), coords_pct)
            
            # 绘制矩形边框
            cv2.rectangle(result, (x1, y1), (x2, y2), self.colors['box'], 2)
            
            # 获取下一状态名称
            next_state = area.get('next_state', 'Unknown')
            
            # 在矩形中心绘制状态名称
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2
            
            # 调整文字位置使其居中
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.7
            thickness = 2
            (text_width, text_height), _ = cv2.getTextSize(
                next_state, font, font_scale, thickness
            )
            
            text_x = center_x - text_width // 2
            text_y = center_y + text_height // 2
            
            # 绘制带背景的文字
            self.draw_text_with_background(
                result,
                next_state,
                (text_x, text_y),
                font_scale=font_scale,
                thickness=thickness
            )
            
            # 在左上角绘制区域编号
            self.draw_text_with_background(
                result,
                f"#{i+1}",
                (x1 + 5, y1 + 20),
                font_scale=0.5,
                thickness=1
            )
        
        return result
    
    def draw_random_click_box(self, image: np.ndarray, 
                              random_box: List[float]) -> np.ndarray:
        """
        绘制随机点击区域
        
        Args:
            image: 图片
            random_box: 随机点击区域百分比坐标
            
        Returns:
            绘制后的图片
        """
        if not random_box or len(random_box) != 4:
            return image
        
        result = image.copy()
        height, width = result.shape[:2]
        
        # 转换为像素坐标
        x1, y1, x2, y2 = self.percentage_to_pixel((height, width), random_box)
        
        # 绘制虚线矩形
        self._draw_dashed_rectangle(result, (x1, y1), (x2, y2), 
                                    self.colors['random_box'], 2)
        
        # 绘制标签
        self.draw_text_with_background(
            result,
            "Random Click Area",
            (x1 + 5, y1 + 20),
            font_scale=0.6,
            thickness=2,
            text_color=self.colors['random_box']
        )
        
        return result
    
    def _draw_dashed_rectangle(self, image: np.ndarray, 
                              pt1: Tuple[int, int], 
                              pt2: Tuple[int, int],
                              color: Tuple[int, int, int],
                              thickness: int = 1,
                              gap: int = 10) -> None:
        """
        绘制虚线矩形
        
        Args:
            image: 图片
            pt1: 左上角坐标
            pt2: 右下角坐标
            color: 颜色
            thickness: 线宽
            gap: 虚线间隔
        """
        x1, y1 = pt1
        x2, y2 = pt2
        
        # 上边
        for x in range(x1, x2, gap * 2):
            cv2.line(image, (x, y1), (min(x + gap, x2), y1), color, thickness)
        
        # 下边
        for x in range(x1, x2, gap * 2):
            cv2.line(image, (x, y2), (min(x + gap, x2), y2), color, thickness)
        
        # 左边
        for y in range(y1, y2, gap * 2):
            cv2.line(image, (x1, y), (x1, min(y + gap, y2)), color, thickness)
        
        # 右边
        for y in range(y1, y2, gap * 2):
            cv2.line(image, (x2, y), (x2, min(y + gap, y2)), color, thickness)
    
    def visualize(self, image_path: str, config_path: str, 
                 output_path: Optional[str] = None,
                 show: bool = True) -> np.ndarray:
        """
        可视化状态配置
        
        Args:
            image_path: 图片路径
            config_path: 配置文件路径
            output_path: 输出图片路径（可选）
            show: 是否显示图片
            
        Returns:
            处理后的图片
        """
        # 读取图片
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"无法读取图片: {image_path}")
        
        # 加载配置
        config = self.load_config(config_path)
        
        # 获取状态名称
        state_name = config.get('state_name', 'Unknown State')
        
        # 在图片顶部绘制状态名称
        result = image.copy()
        self.draw_text_with_background(
            result,
            f"State: {state_name}",
            (10, 40),
            font_scale=1.0,
            thickness=2,
            text_color=self.colors['title']
        )
        
        # 绘制点击区域
        click_areas = config.get('click_areas', [])
        if click_areas:
            result = self.draw_click_areas(result, click_areas)
        
        # 绘制随机点击区域
        random_click = config.get('random_click', False)
        if random_click:
            random_box = config.get('random_click_box', [])
            result = self.draw_random_click_box(result, random_box)
            
            # 显示随机点击状态
            self.draw_text_with_background(
                result,
                "Random Click: ON",
                (10, 80),
                font_scale=0.6,
                thickness=2,
                text_color=(0, 255, 0)
            )
        
        # 保存结果
        if output_path:
            cv2.imwrite(output_path, result)
            print(f"结果已保存到: {output_path}")
        
        # 显示图片
        if show:
            # 调整窗口大小以适应屏幕
            height, width = result.shape[:2]
            max_width = 1200
            max_height = 800
            
            if width > max_width or height > max_height:
                scale = min(max_width / width, max_height / height)
                new_width = int(width * scale)
                new_height = int(height * scale)
                display_image = cv2.resize(result, (new_width, new_height))
            else:
                display_image = result
            
            cv2.imshow(f'State Visualization: {state_name}', display_image)
            print("\n按任意键关闭窗口...")
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        
        return result


def create_example_config(output_path: str = "example_config.json") -> None:
    """
    创建示例配置文件
    
    Args:
        output_path: 输出文件路径
    """
    example_config = {
        "state_name": "MainMenu",
        "click_areas": [
            {
                "coords": [0.1, 0.2, 0.4, 0.3],  # [x1%, y1%, x2%, y2%]
                "next_state": "Settings"
            },
            {
                "coords": [0.1, 0.4, 0.4, 0.5],
                "next_state": "StartGame"
            },
            {
                "coords": [0.1, 0.6, 0.4, 0.7],
                "next_state": "Exit"
            }
        ],
        "random_click": True,
        "random_click_box": [0.5, 0.1, 0.9, 0.9]  # 随机点击区域
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(example_config, f, indent=2, ensure_ascii=False)
    
    print(f"示例配置文件已创建: {output_path}")
    return example_config


def create_example_yaml_config(output_path: str = "example_config.yaml") -> None:
    """
    创建示例YAML配置文件
    
    Args:
        output_path: 输出文件路径
    """
    yaml_content = """state_name: MainMenu

click_areas:
  - coords: [0.1, 0.2, 0.4, 0.3]  # 左上角 x%, y%, 右下角 x%, y%
    next_state: Settings
  
  - coords: [0.1, 0.4, 0.4, 0.5]
    next_state: StartGame
  
  - coords: [0.1, 0.6, 0.4, 0.7]
    next_state: Exit

random_click: true
random_click_box: [0.5, 0.1, 0.9, 0.9]  # 随机点击区域
"""
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(yaml_content)
    
    print(f"示例YAML配置文件已创建: {output_path}")


def demo():
    """演示程序"""
    print("=" * 60)
    print("图片状态配置可视化工具")
    print("=" * 60)
    
    # 创建可视化器
    visualizer = StateVisualizer()
    
    # 检查是否有测试文件
    import os
    
    if not os.path.exists('test_image.jpg') or not os.path.exists('test_config.json'):
        print("\n没有找到测试文件，创建示例配置文件...")
        
        # 创建示例配置
        create_example_config('example_config.json')
        create_example_yaml_config('example_config.yaml')
        
        print("\n请准备以下文件:")
        print("1. 图片文件: test_image.jpg")
        print("2. 配置文件: test_config.json 或 test_config.yaml")
        print("\n配置文件格式参考 example_config.json 或 example_config.yaml")
        return
    
    try:
        # 可视化
        result = visualizer.visualize(
            image_path='test_image.jpg',
            config_path='test_config.json',
            output_path='result_visualization.jpg',
            show=True
        )
        
        print("\n可视化完成！")
        
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) == 3:
        # 命令行模式
        image_path = sys.argv[1]
        config_path = sys.argv[2]
        
        visualizer = StateVisualizer()
        
        try:
            result = visualizer.visualize(
                image_path=image_path,
                config_path=config_path,
                output_path='visualization_result.jpg',
                show=True
            )
            print("可视化成功！")
        except Exception as e:
            print(f"错误: {e}")
            sys.exit(1)
    else:
        # 演示模式
        demo()