import json
import os
import random
import time
from typing import Dict, Optional
from image_matcher import ImageMatcher, MatchMethod
from image_state import ImageState
from state_machine import State

FilledHarbStateImgPath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "./FilledHarb/FilledHarb.png")

class FilledHarbState(ImageState):
    def __init__(self):
        current_folder = os.path.dirname(os.path.abspath(__file__))
        config_file = os.path.join(current_folder, "./FilledHarb/FilledHarb.json")
        self.image_matcher = ImageMatcher(method=MatchMethod.COMBINED)
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
            super().__init__("FilledHarb", config, None)

    def _select_click_area(self) -> Optional[Dict]:
        if self.global_data["FilledHarb.HasCheckHarb"] and self.global_data["FilledHarb.HasCheckEnhance"]:
            self.global_data["FilledHarb.HasCheckHarb"] = False
            self.global_data["FilledHarb.HasCheckEnhance"] = False
        # print("FilledHarbState._select_click_area A: ", self.global_data["FilledHarb.HasCheckEnhance"], self.global_data["FilledHarb.HasCheckHarb"])
        if self.global_data["FilledHarb.HasCheckEnhance"] or\
                (not self.global_data["FilledHarb.HasCheckHarb"] and random.randint(0,1)==0):
            self.global_data["FilledHarb.HasCheckHarb"] = True
            area = None
            next_state = "ShipRetire"
            for a in self.click_areas:
                if a["next_state"] == next_state:
                    area = a
                    break
            if not area:
                print(f"click area with next_state {next_state} is not found in State {self.name}")
                raise
            # print("FilledHarbState._select_click_area B: ", self.global_data["FilledHarb.HasCheckEnhance"], self.global_data["FilledHarb.HasCheckHarb"])
            return a
        else:
            self.global_data["FilledHarb.HasCheckEnhance"] = True
            area = None
            next_state = "ShipEnhance"
            for a in self.click_areas:
                if a["next_state"] == next_state:
                    area = a
                    break
            if not area:
                print(f"click area with next_state {next_state} is not found in State {self.name}")
                raise
            # print("FilledHarbState._select_click_area C: ", self.global_data["FilledHarb.HasCheckEnhance"], self.global_data["FilledHarb.HasCheckHarb"])
            return a

    def set_global_shared_data(self, global_data):
        super().set_global_shared_data(global_data)
        self.global_data["FilledHarb.HasCheckHarb"] = False
        self.global_data["FilledHarb.HasCheckEnhance"] = False

    def entry(self):
        self.global_data["InLevel.isBattlePaused"] = True
        return super().entry()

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
            
            if selected_area:
                # 执行区域点击
                if self._execute_click(selected_area):
                    self.last_click_time = time.time()
                    self.clicked_area = selected_area
                    # 获取下一个状态
                    next_state = self._get_next_state_from_area(selected_area)
                    if next_state:
                        self.logger.info(f"点击成功，转换到状态: {next_state.name}")
                        return next_state
                    else:
                        self.logger.info("点击成功，但没有指定下一个状态")
                        return None
                else:
                    self.current_retry += 1
                    self.logger.warning(f"点击失败，重试次数: {self.current_retry}")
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