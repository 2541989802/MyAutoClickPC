"""
生成测试图片和配置文件
用于演示状态可视化工具
"""

import cv2
import numpy as np
import json


def create_test_image(output_path='test_image.jpg', width=800, height=600):
    """
    创建测试图片
    
    Args:
        output_path: 输出路径
        width: 图片宽度
        height: 图片高度
    """
    # 创建白色背景
    img = np.ones((height, width, 3), dtype=np.uint8) * 240
    
    # 添加渐变背景
    for i in range(height):
        color_val = int(240 - (i / height) * 40)
        img[i, :] = (color_val, color_val, color_val + 15)
    
    # 绘制标题
    title = "Main Menu"
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(img, title, (250, 80), font, 2, (50, 50, 150), 3, cv2.LINE_AA)
    
    # 定义按钮
    buttons = [
        {"text": "New Game", "y": 150, "color": (100, 200, 100)},
        {"text": "Load Game", "y": 250, "color": (100, 150, 200)},
        {"text": "Settings", "y": 350, "color": (200, 150, 100)},
        {"text": "Exit", "y": 450, "color": (200, 100, 100)},
    ]
    
    # 绘制按钮
    for btn in buttons:
        # 按钮背景
        x1, y1 = 80, btn['y']
        x2, y2 = 320, btn['y'] + 60
        
        # 绘制阴影
        cv2.rectangle(img, (x1+3, y1+3), (x2+3, y2+3), (100, 100, 100), -1)
        
        # 绘制按钮
        cv2.rectangle(img, (x1, y1), (x2, y2), btn['color'], -1)
        cv2.rectangle(img, (x1, y1), (x2, y2), (50, 50, 50), 2)
        
        # 绘制按钮文字
        text_size = cv2.getTextSize(btn['text'], font, 0.8, 2)[0]
        text_x = x1 + (x2 - x1 - text_size[0]) // 2
        text_y = y1 + (y2 - y1 + text_size[1]) // 2
        cv2.putText(img, btn['text'], (text_x, text_y), 
                   font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    
    # 绘制侧边栏
    sidebar_x = 480
    cv2.rectangle(img, (sidebar_x, 100), (width-80, height-100), 
                 (220, 230, 240), -1)
    cv2.rectangle(img, (sidebar_x, 100), (width-80, height-100), 
                 (100, 110, 120), 2)
    
    # 侧边栏标题
    cv2.putText(img, "Info Panel", (sidebar_x+20, 140), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (80, 80, 80), 2, cv2.LINE_AA)
    
    # 添加一些装饰元素
    for i in range(5):
        y = 180 + i * 60
        cv2.line(img, (sidebar_x+20, y), (width-100, y), (150, 160, 170), 1)
        cv2.putText(img, f"Item {i+1}", (sidebar_x+30, y+25), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1, cv2.LINE_AA)
    
    # 保存图片
    cv2.imwrite(output_path, img)
    print(f"测试图片已创建: {output_path}")
    return img


def create_test_config(output_path='test_config.json'):
    """
    创建测试配置文件
    
    Args:
        output_path: 输出路径
    """
    config = {
        "state_name": "MainMenu",
        "click_areas": [
            {
                "coords": [0.1, 0.25, 0.4, 0.35],
                "next_state": "NewGame"
            },
            {
                "coords": [0.1, 0.417, 0.4, 0.517],
                "next_state": "LoadGame"
            },
            {
                "coords": [0.1, 0.583, 0.4, 0.683],
                "next_state": "Settings"
            },
            {
                "coords": [0.1, 0.75, 0.4, 0.85],
                "next_state": "Exit"
            }
        ],
        "random_click": True,
        "random_click_box": [0.6, 0.167, 0.9, 0.833]
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print(f"测试配置文件已创建: {output_path}")
    return config


def create_game_battle_example():
    """创建游戏战斗界面示例"""
    width, height = 1000, 700
    img = np.ones((height, width, 3), dtype=np.uint8) * 30
    
    # 添加战斗背景
    cv2.rectangle(img, (0, 0), (width, height//2), (50, 70, 90), -1)
    
    # 敌人区域
    enemy_y = 150
    cv2.rectangle(img, (350, enemy_y-20), (650, enemy_y+120), 
                 (80, 60, 60), -1)
    cv2.rectangle(img, (350, enemy_y-20), (650, enemy_y+120), 
                 (150, 100, 100), 3)
    cv2.putText(img, "Enemy", (450, enemy_y+50), 
               cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 200, 200), 3, cv2.LINE_AA)
    
    # HP条
    cv2.rectangle(img, (370, enemy_y+70), (630, enemy_y+90), 
                 (100, 100, 100), -1)
    cv2.rectangle(img, (370, enemy_y+70), (530, enemy_y+90), 
                 (100, 200, 100), -1)
    cv2.putText(img, "HP", (365, enemy_y+65), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    
    # 玩家区域（底部）
    player_area_y = height - 150
    cv2.rectangle(img, (0, player_area_y), (width, height), 
                 (40, 50, 60), -1)
    
    # 技能按钮
    skills = [
        {"name": "Attack", "x": 50, "color": (100, 100, 200)},
        {"name": "Defend", "x": 250, "color": (100, 200, 100)},
        {"name": "Item", "x": 450, "color": (200, 200, 100)},
        {"name": "Escape", "x": 650, "color": (200, 100, 100)},
    ]
    
    btn_width, btn_height = 150, 80
    for skill in skills:
        x1 = skill['x']
        y1 = player_area_y + 30
        x2 = x1 + btn_width
        y2 = y1 + btn_height
        
        # 绘制按钮
        cv2.rectangle(img, (x1, y1), (x2, y2), skill['color'], -1)
        cv2.rectangle(img, (x1, y1), (x2, y2), (200, 200, 200), 2)
        
        # 文字
        text_size = cv2.getTextSize(skill['name'], cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
        text_x = x1 + (btn_width - text_size[0]) // 2
        text_y = y1 + (btn_height + text_size[1]) // 2
        cv2.putText(img, skill['name'], (text_x, text_y), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    
    # 保存图片
    cv2.imwrite('battle_scene.jpg', img)
    print("战斗界面图片已创建: battle_scene.jpg")
    
    # 创建配置
    config = {
        "state_name": "Battle",
        "click_areas": [
            {
                "coords": [0.05, 0.757, 0.20, 0.871],
                "next_state": "AttackAction"
            },
            {
                "coords": [0.25, 0.757, 0.40, 0.871],
                "next_state": "DefendAction"
            },
            {
                "coords": [0.45, 0.757, 0.60, 0.871],
                "next_state": "UseItem"
            },
            {
                "coords": [0.65, 0.757, 0.80, 0.871],
                "next_state": "TryEscape"
            }
        ],
        "random_click": True,
        "random_click_box": [0.1, 0.1, 0.9, 0.6]
    }
    
    with open('battle_config.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print("战斗配置文件已创建: battle_config.json")


def create_all_examples():
    """创建所有示例"""
    print("=" * 60)
    print("创建测试图片和配置文件")
    print("=" * 60)
    
    # 1. 主菜单示例
    print("\n1. 创建主菜单示例...")
    create_test_image('test_image.jpg')
    create_test_config('test_config.json')
    
    # 2. 战斗界面示例
    print("\n2. 创建战斗界面示例...")
    create_game_battle_example()
    
    print("\n" + "=" * 60)
    print("所有示例创建完成！")
    print("=" * 60)
    # print("\n可以运行以下命令查看效果:")
    # print("  python state_visualizer.py test_image.jpg test_config.json")
    # print("  python state_visualizer.py battle_scene.jpg battle_config.json")


if __name__ == "__main__":
    create_all_examples()