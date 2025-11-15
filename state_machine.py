"""
状态机框架
提供完整的状态管理和状态转换功能
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, Type
from datetime import datetime
import logging
import time


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


class State(ABC):
    """
    状态基类
    所有状态都需要继承这个类并实现 process() 方法
    """
    
    def __init__(self, name: str = None):
        """
        初始化状态
        
        Args:
            name: 状态名称，如果不提供则使用类名
        """
        self.name = name or self.__class__.__name__
        self.state_machine = None  # 状态机引用
        self.enter_time = None     # 进入状态的时间
        self.data = {}             # 状态数据
        self.logger = logging.getLogger(f"State.{self.name}")
        self.global_data = None
    
    def entry(self) -> None:
        """
        状态进入时执行（只执行一次）
        可以在子类中重写此方法
        """
        self.enter_time = datetime.now()
        self.logger.info(f"进入状态: {self.name}")
    
    @abstractmethod
    def process(self) -> Optional['State']:
        """
        状态处理逻辑（持续调用）
        
        Returns:
            Optional[State]: 返回新状态则进行转换，返回None则保持当前状态
        """
        pass
    
    def exit(self) -> None:
        """
        状态退出时执行（只执行一次）
        可以在子类中重写此方法
        """
        duration = (datetime.now() - self.enter_time).total_seconds()
        self.logger.info(f"退出状态: {self.name}, 停留时间: {duration:.2f}秒")
    
    def get_elapsed_time(self) -> float:
        """
        获取在当前状态停留的时间（秒）
        
        Returns:
            float: 停留时间（秒）
        """
        if self.enter_time is None:
            return 0.0
        return (datetime.now() - self.enter_time).total_seconds()
    
    def set_global_shared_data(self, global_data:dict) -> None:
        self.global_data = global_data
    def set_data(self, key: str, value: Any) -> None:
        """
        设置状态数据
        
        Args:
            key: 数据键
            value: 数据值
        """
        self.data[key] = value
    
    def get_data(self, key: str, default: Any = None) -> Any:
        """
        获取状态数据
        
        Args:
            key: 数据键
            default: 默认值
            
        Returns:
            数据值
        """
        return self.data.get(key, default)
    
    def __str__(self) -> str:
        return f"State({self.name})"
    
    def __repr__(self) -> str:
        return self.__str__()


class StateMachine:
    """
    状态机类
    管理状态转换和执行
    """
    
    def __init__(self, initial_state: State, name: str = "StateMachine"):
        """
        初始化状态机
        
        Args:
            initial_state: 初始状态
            name: 状态机名称
        """
        self.name = name
        self.current_state = None
        self.previous_state = None
        self.initial_state = initial_state
        self.running = False
        self.paused = False
        
        # 状态转换历史
        self.transition_history = []
        self.max_history_size = 100
        
        # 全局数据（所有状态共享）
        self.global_data = {}
        
        # 统计信息
        self.total_transitions = 0
        self.start_time = None
        
        self.logger = logging.getLogger(f"StateMachine.{name}")
        
        # 设置初始状态
        self._transition_to(initial_state)
    
    def _transition_to(self, new_state: State) -> None:
        """
        内部方法：转换到新状态
        
        Args:
            new_state: 新状态
        """
        # 记录旧状态
        old_state = self.current_state
        
        # 执行旧状态的 exit()
        if old_state is not None:
            old_state.exit()
            self.previous_state = old_state
        
        # 切换到新状态
        self.current_state = new_state
        self.current_state.state_machine = self
        
        # 执行新状态的 entry()
        self.current_state.entry()
        
        # 记录转换历史
        self._record_transition(old_state, new_state)
        self.total_transitions += 1
        
        # 日志
        if old_state is None:
            self.logger.info(f"初始化状态: {new_state.name}")
        else:
            self.logger.info(f"状态转换: {old_state.name} -> {new_state.name}")
    
    def _record_transition(self, from_state: Optional[State], to_state: State) -> None:
        """
        记录状态转换历史
        
        Args:
            from_state: 源状态
            to_state: 目标状态
        """
        record = {
            'timestamp': datetime.now(),
            'from': from_state.name if from_state else None,
            'to': to_state.name,
        }
        
        self.transition_history.append(record)
        
        # 限制历史记录大小
        if len(self.transition_history) > self.max_history_size:
            self.transition_history.pop(0)
    
    def update(self) -> bool:
        """
        更新状态机（单次迭代）
        
        Returns:
            bool: 是否继续运行
        """
        if self.paused or not self.running:
            return self.running
        
        if self.current_state is None:
            self.logger.error("当前状态为空")
            return False
        
        try:
            # 调用当前状态的 process()
            next_state = self.current_state.process()
            
            # 如果返回了新状态，进行转换
            if next_state is not None:
                if not isinstance(next_state, State):
                    self.logger.error(f"process() 返回了非State对象: {type(next_state)}")
                    return False
                
                self._transition_to(next_state)
            
            return True
            
        except Exception as e:
            self.logger.error(f"状态处理错误: {e}", exc_info=True)
            return False
    
    def run(self, max_iterations: Optional[int] = None, 
            delay: float = 0.0) -> None:
        """
        运行状态机（持续循环）
        
        Args:
            max_iterations: 最大迭代次数（None表示无限循环）
            delay: 每次迭代后的延迟时间（秒）
        """
        self.running = True
        self.start_time = datetime.now()
        self.logger.info(f"状态机开始运行: {self.name}")
        
        iteration = 0
        
        try:
            while self.running:
                # 检查最大迭代次数
                if max_iterations is not None and iteration >= max_iterations:
                    self.logger.info(f"达到最大迭代次数: {max_iterations}")
                    break
                
                # 更新状态机
                if not self.update():
                    break
                
                iteration += 1
                
                # 延迟
                if delay > 0:
                    time.sleep(delay)
                    
        except KeyboardInterrupt:
            self.logger.info("收到中断信号")
        finally:
            self.stop()
    
    def stop(self) -> None:
        """停止状态机"""
        if self.running:
            self.running = False
            duration = (datetime.now() - self.start_time).total_seconds()
            self.logger.info(f"状态机停止, 运行时间: {duration:.2f}秒, 总转换次数: {self.total_transitions}")
            
            # 执行最后一个状态的 exit()
            if self.current_state:
                self.current_state.exit()
    
    def pause(self) -> None:
        """暂停状态机"""
        self.paused = True
        self.logger.info("状态机已暂停")
    
    def resume(self) -> None:
        """恢复状态机"""
        self.paused = False
        self.logger.info("状态机已恢复")
    
    def reset(self) -> None:
        """重置状态机到初始状态"""
        self.logger.info("重置状态机")
        self._transition_to(self.initial_state)
        self.total_transitions = 0
        self.transition_history.clear()
    
    def get_current_state_name(self) -> str:
        """
        获取当前状态名称
        
        Returns:
            str: 当前状态名称
        """
        return self.current_state.name if self.current_state else "None"
    
    def get_previous_state_name(self) -> Optional[str]:
        """
        获取上一个状态名称
        
        Returns:
            Optional[str]: 上一个状态名称
        """
        return self.previous_state.name if self.previous_state else None
    
    def get_transition_history(self, limit: int = 10) -> list:
        """
        获取状态转换历史
        
        Args:
            limit: 返回的记录数量
            
        Returns:
            list: 转换历史列表
        """
        return self.transition_history[-limit:]
    
    def set_global_data(self, key: str, value: Any) -> None:
        """
        设置全局数据（所有状态共享）
        
        Args:
            key: 数据键
            value: 数据值
        """
        self.global_data[key] = value
    
    def get_global_data(self, key: str, default: Any = None) -> Any:
        """
        获取全局数据
        
        Args:
            key: 数据键
            default: 默认值
            
        Returns:
            数据值
        """
        return self.global_data.get(key, default)
    
    def print_statistics(self) -> None:
        """打印统计信息"""
        print("\n" + "=" * 60)
        print(f"状态机统计: {self.name}")
        print("=" * 60)
        print(f"当前状态: {self.get_current_state_name()}")
        print(f"上一个状态: {self.get_previous_state_name()}")
        print(f"总转换次数: {self.total_transitions}")
        
        if self.start_time:
            duration = (datetime.now() - self.start_time).total_seconds()
            print(f"运行时间: {duration:.2f}秒")
        
        print("\n最近的状态转换:")
        for record in self.get_transition_history(5):
            from_state = record['from'] or 'Initial'
            to_state = record['to']
            timestamp = record['timestamp'].strftime('%H:%M:%S.%f')[:-3]
            print(f"  [{timestamp}] {from_state} -> {to_state}")
        
        print("=" * 60)


# ============================================================================
# 示例状态类
# ============================================================================

class IdleState(State):
    """空闲状态示例"""
    
    def __init__(self):
        super().__init__("Idle")
        self.wait_time = 2.0  # 等待2秒
    
    def entry(self):
        super().entry()
        print(f"[{self.name}] 进入空闲状态，等待 {self.wait_time} 秒...")
    
    def process(self) -> Optional[State]:
        # 等待指定时间后转换到工作状态
        if self.get_elapsed_time() >= self.wait_time:
            print(f"[{self.name}] 空闲结束，开始工作")
            return WorkingState()
        return None
    
    def exit(self):
        super().exit()
        print(f"[{self.name}] 离开空闲状态")


class WorkingState(State):
    """工作状态示例"""
    
    def __init__(self):
        super().__init__("Working")
        self.work_duration = 3.0
        self.work_count = 0
    
    def entry(self):
        super().entry()
        print(f"[{self.name}] 开始工作...")
    
    def process(self) -> Optional[State]:
        elapsed = self.get_elapsed_time()
        
        # 每秒输出一次进度
        if int(elapsed) > self.work_count:
            self.work_count = int(elapsed)
            print(f"[{self.name}] 工作中... {self.work_count}/{int(self.work_duration)}秒")
        
        # 工作完成后转换到完成状态
        if elapsed >= self.work_duration:
            print(f"[{self.name}] 工作完成！")
            return CompletedState()
        
        return None
    
    def exit(self):
        super().exit()
        print(f"[{self.name}] 停止工作")


class CompletedState(State):
    """完成状态示例"""
    
    def __init__(self):
        super().__init__("Completed")
    
    def entry(self):
        super().entry()
        print(f"[{self.name}] 任务完成！")
    
    def process(self) -> Optional[State]:
        # 完成状态持续1秒后返回空闲状态
        if self.get_elapsed_time() >= 1.0:
            # 获取状态机全局数据
            cycle_count = self.state_machine.get_global_data('cycle_count', 0) + 1
            self.state_machine.set_global_data('cycle_count', cycle_count)
            
            print(f"[{self.name}] 完成第 {cycle_count} 个循环")
            
            # 如果完成了3个循环，停止状态机
            if cycle_count >= 3:
                print(f"[{self.name}] 达到目标循环次数，准备停止")
                self.state_machine.stop()
                return None
            
            # 否则返回空闲状态
            return IdleState()
        
        return None
    
    def exit(self):
        super().exit()


# ============================================================================
# 演示函数
# ============================================================================

def demo_basic():
    """基础演示：简单的状态循环"""
    print("\n" + "=" * 60)
    print("演示1: 基础状态机")
    print("=" * 60)
    
    # 创建初始状态
    initial_state = IdleState()
    
    # 创建状态机
    sm = StateMachine(initial_state, name="BasicDemo")
    
    # 运行状态机（0.1秒更新一次）
    sm.run(delay=0.1)
    
    # 打印统计信息
    sm.print_statistics()


def demo_manual_control():
    """手动控制演示：手动调用update()"""
    print("\n" + "=" * 60)
    print("演示2: 手动控制状态机")
    print("=" * 60)
    
    # 创建状态机
    sm = StateMachine(IdleState(), name="ManualDemo")
    sm.running = True
    
    print("手动更新状态机 20 次...")
    for i in range(20):
        print(f"\n--- 迭代 {i+1} ---")
        if not sm.update():
            print("状态机停止")
            break
        time.sleep(0.5)
    
    sm.stop()
    sm.print_statistics()


def demo_with_data():
    """数据传递演示"""
    print("\n" + "=" * 60)
    print("演示3: 状态间数据传递")
    print("=" * 60)
    
    class DataState1(State):
        def __init__(self):
            super().__init__("DataState1")
        
        def entry(self):
            super().entry()
            # 设置状态数据
            self.set_data('message', 'Hello from State1')
            # 设置全局数据
            self.state_machine.set_global_data('counter', 1)
        
        def process(self):
            if self.get_elapsed_time() >= 1.0:
                return DataState2()
            return None
    
    class DataState2(State):
        def __init__(self):
            super().__init__("DataState2")
        
        def entry(self):
            super().entry()
            # 获取全局数据
            counter = self.state_machine.get_global_data('counter', 0)
            print(f"[{self.name}] 接收到计数器: {counter}")
            self.state_machine.set_global_data('counter', counter + 1)
        
        def process(self):
            counter = self.state_machine.get_global_data('counter', 0)
            if self.get_elapsed_time() >= 1.0:
                if counter >= 5:
                    print(f"[{self.name}] 计数器达到 {counter}，停止")
                    self.state_machine.stop()
                    return None
                return DataState1()
            return None
    
    sm = StateMachine(DataState1(), name="DataDemo")
    sm.run(delay=0.1)
    sm.print_statistics()


if __name__ == "__main__":
    print("状态机框架演示\n")
    
    # 运行演示
    demo_basic()
    
    input("\n按 Enter 继续下一个演示...")
    demo_manual_control()
    
    input("\n按 Enter 继续下一个演示...")
    demo_with_data()
    
    print("\n所有演示完成！")