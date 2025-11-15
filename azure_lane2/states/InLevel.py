import json
import os
import random
import time
from typing import Dict, Optional

from pyautogui import sleep
from image_matcher import ImageMatcher, MatchMethod
from image_state import ImageState
from state_machine import State

InLevelStateImgPath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "./InLevel/InLevel.png")

class InLevelState(ImageState):
    def __init__(self):
        current_folder = os.path.dirname(os.path.abspath(__file__))
        config_file = os.path.join(current_folder, "./InLevel/InLevel.json")
        self.image_matcher = ImageMatcher(method=MatchMethod.COMBINED)
        with open(config_file, 'r', encoding='utf-8') as f:
            self.config = json.load(f)
            super().__init__("InLevel", self.config, None)

    def _select_click_area(self) -> Optional[Dict]:
        if(len(self.click_areas)<=0):
            print(f"State {self.name} expect at least 1 click area, check maybe check config")
            raise
        area = None
        if(self.global_data["InLevel.isBattlePaused"]):
            print("detect battle is paused, try to resume")
            area = self.click_areas[0]  # should have only 1 click area
        else:
            print("detect battle is ongoing, no action taken")

        return area

    def set_global_shared_data(self, global_data):
        super().set_global_shared_data(global_data)
        # currently more like just senario based clicker, so set the varialbe in another state.
        # should changed to assignment in exit once the states are well defined
        self.global_data["InLevel.isBattlePaused"] = False

    def process(self)->Optional[State]:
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
            while(selected_area):
                # 执行区域点击
                if self._execute_click(selected_area):
                    self.last_click_time = time.time()
                    self.clicked_area = selected_area
                    self.global_data["InLevel.isBattlePaused"] = False
                else:
                    self.logger.warning(f"点击失败，重试次数: {self.current_retry}")
                    self.click_areas_idx -=1
                selected_area = self._select_click_area()
                sleep(random.randint(5,20)/10)
            
            # 获取下一个状态
            next_state = self._get_next_state_from_area(self.click_areas[-1])
            if next_state:
                self.logger.info(f"点击成功，转换到状态: {next_state.name}")
                print("E")
                return next_state
            else:
                self.logger.info("点击成功，但没有指定下一个状态")
                print("F")
                return None

        except Exception as e:
            self.logger.error(f"状态处理异常: {e}")
            self.current_retry += 1
            return None

    def exit(self):
        self.global_data["InLevel.isBattlePaused"] = True
        super().exit()