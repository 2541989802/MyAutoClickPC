"""
状态机框架使用示例
包含各种实际应用场景的示例
"""

from state_machine import State, StateMachine
import time
import random
from typing import Optional


# ============================================================================
# 示例1: 游戏角色AI
# ============================================================================

class PatrolState(State):
    """巡逻状态"""
    
    def __init__(self):
        super().__init__("Patrol")
        self.patrol_points = [(0, 0), (10, 0), (10, 10), (0, 10)]
        self.current_point_index = 0
    
    def entry(self):
        super().entry()
        print(f"开始巡逻...")
    
    def process(self) -> Optional[State]:
        # 模拟巡逻
        elapsed = self.get_elapsed_time()
        
        # 每2秒移动到下一个巡逻点
        if elapsed >= 2.0:
            self.current_point_index = (self.current_point_index + 1) % len(self.patrol_points)
            point = self.patrol_points[self.current_point_index]
            print(f"  移动到巡逻点: {point}")
            self.enter_time = None  # 重置时间
            self.entry()  # 重新开始计时
        
        # 随机发现敌人（10%概率）
        if random.random() < 0.1:
            print("  发现敌人！")
            return ChaseState()
        
        # 随机感到疲劳（5%概率）
        if random.random() < 0.05:
            print("  累了，需要休息...")
            return RestState()
        
        return None


class ChaseState(State):
    """追逐状态"""
    
    def __init__(self):
        super().__init__("Chase")
        self.chase_duration = 5.0
    
    def entry(self):
        super().entry()
        print(f"开始追逐敌人...")
    
    def process(self) -> Optional[State]:
        elapsed = self.get_elapsed_time()
        
        if elapsed < self.chase_duration:
            print(f"  追逐中... ({elapsed:.1f}/{self.chase_duration}秒)")
            
            # 30%概率追上敌人
            if random.random() < 0.3:
                print("  追上敌人！开始攻击！")
                return AttackState()
            
            return None
        else:
            print("  敌人逃脱了...")
            return PatrolState()


class AttackState(State):
    """攻击状态"""
    
    def __init__(self):
        super().__init__("Attack")
        self.attack_count = 0
        self.max_attacks = 3
    
    def entry(self):
        super().entry()
        print(f"开始攻击！")
    
    def process(self) -> Optional[State]:
        elapsed = self.get_elapsed_time()
        
        # 每秒攻击一次
        if elapsed >= self.attack_count + 1:
            self.attack_count += 1
            damage = random.randint(10, 30)
            print(f"  攻击 #{self.attack_count}! 造成 {damage} 点伤害")
            
            if self.attack_count >= self.max_attacks:
                print("  敌人被击败！")
                # 增加击败计数
                defeats = self.state_machine.get_global_data('defeats', 0) + 1
                self.state_machine.set_global_data('defeats', defeats)
                return PatrolState()
        
        return None


class RestState(State):
    """休息状态"""
    
    def __init__(self):
        super().__init__("Rest")
        self.rest_duration = 3.0
    
    def entry(self):
        super().entry()
        print(f"开始休息，恢复体力...")
    
    def process(self) -> Optional[State]:
        elapsed = self.get_elapsed_time()
        
        if elapsed >= self.rest_duration:
            print("  休息完毕！体力恢复！")
            return PatrolState()
        
        if int(elapsed) != int(elapsed - 0.1):  # 每秒输出一次
            health = min(100, 50 + int(elapsed / self.rest_duration * 50))
            print(f"  休息中... 体力: {health}%")
        
        return None


def example_game_ai():
    """示例：游戏角色AI"""
    print("\n" + "=" * 60)
    print("示例1: 游戏角色AI")
    print("=" * 60)
    
    sm = StateMachine(PatrolState(), name="GameAI")
    sm.run(max_iterations=100, delay=0.1)
    
    defeats = sm.get_global_data('defeats', 0)
    print(f"\n总击败敌人数: {defeats}")
    sm.print_statistics()


# ============================================================================
# 示例2: 交通信号灯
# ============================================================================

class RedLightState(State):
    """红灯状态"""
    
    def __init__(self):
        super().__init__("RedLight")
        self.duration = 5.0
    
    def entry(self):
        super().entry()
        print("🔴 红灯 - 停止")
    
    def process(self) -> Optional[State]:
        if self.get_elapsed_time() >= self.duration:
            return GreenLightState()
        return None


class GreenLightState(State):
    """绿灯状态"""
    
    def __init__(self):
        super().__init__("GreenLight")
        self.duration = 5.0
    
    def entry(self):
        super().entry()
        print("🟢 绿灯 - 通行")
    
    def process(self) -> Optional[State]:
        if self.get_elapsed_time() >= self.duration:
            return YellowLightState()
        return None


class YellowLightState(State):
    """黄灯状态"""
    
    def __init__(self):
        super().__init__("YellowLight")
        self.duration = 2.0
    
    def entry(self):
        super().entry()
        print("🟡 黄灯 - 注意")
    
    def process(self) -> Optional[State]:
        if self.get_elapsed_time() >= self.duration:
            # 记录循环次数
            cycles = self.state_machine.get_global_data('cycles', 0) + 1
            self.state_machine.set_global_data('cycles', cycles)
            
            # 3个循环后停止
            if cycles >= 3:
                print(f"\n完成 {cycles} 个信号循环")
                self.state_machine.stop()
                return None
            
            return RedLightState()
        return None


def example_traffic_light():
    """示例：交通信号灯"""
    print("\n" + "=" * 60)
    print("示例2: 交通信号灯")
    print("=" * 60)
    
    sm = StateMachine(RedLightState(), name="TrafficLight")
    sm.run(delay=1.0)
    sm.print_statistics()


# ============================================================================
# 示例3: 自动售货机
# ============================================================================

class WaitingState(State):
    """等待状态"""
    
    def __init__(self):
        super().__init__("Waiting")
    
    def entry(self):
        super().entry()
        print("\n欢迎使用自动售货机！")
        print("请投币...")
    
    def process(self) -> Optional[State]:
        # 模拟用户投币（3秒后自动投币）
        if self.get_elapsed_time() >= 3.0:
            coin = random.choice([1, 2, 5])
            print(f"投入 {coin} 元")
            self.state_machine.set_global_data('money', coin)
            return SelectingState()
        return None


class SelectingState(State):
    """选择商品状态"""
    
    def __init__(self):
        super().__init__("Selecting")
        self.products = {
            'A': {'name': '可乐', 'price': 3},
            'B': {'name': '雪碧', 'price': 3},
            'C': {'name': '水', 'price': 2},
        }
    
    def entry(self):
        super().entry()
        money = self.state_machine.get_global_data('money', 0)
        print(f"\n您的余额: {money} 元")
        print("可选商品:")
        for key, prod in self.products.items():
            print(f"  {key}. {prod['name']} - {prod['price']}元")
    
    def process(self) -> Optional[State]:
        # 模拟用户选择（2秒后随机选择）
        if self.get_elapsed_time() >= 2.0:
            choice = random.choice(['A', 'B', 'C'])
            product = self.products[choice]
            money = self.state_machine.get_global_data('money', 0)
            
            print(f"\n您选择了: {choice}. {product['name']}")
            
            if money >= product['price']:
                self.state_machine.set_global_data('selected_product', product)
                return DispensingState()
            else:
                print(f"余额不足！还需要 {product['price'] - money} 元")
                return WaitingState()
        
        return None


class DispensingState(State):
    """出货状态"""
    
    def __init__(self):
        super().__init__("Dispensing")
    
    def entry(self):
        super().entry()
        product = self.state_machine.get_global_data('selected_product', {})
        money = self.state_machine.get_global_data('money', 0)
        
        print(f"\n正在出货: {product.get('name')}...")
        
        # 计算找零
        change = money - product.get('price', 0)
        if change > 0:
            print(f"找零: {change} 元")
    
    def process(self) -> Optional[State]:
        if self.get_elapsed_time() >= 2.0:
            print("取走您的商品！")
            print("感谢使用！\n")
            
            # 记录销售
            sales = self.state_machine.get_global_data('sales', 0) + 1
            self.state_machine.set_global_data('sales', sales)
            
            # 3次销售后停止
            if sales >= 3:
                print(f"今日销售 {sales} 件，机器休息")
                self.state_machine.stop()
                return None
            
            return WaitingState()
        
        return None


def example_vending_machine():
    """示例：自动售货机"""
    print("\n" + "=" * 60)
    print("示例3: 自动售货机")
    print("=" * 60)
    
    sm = StateMachine(WaitingState(), name="VendingMachine")
    sm.run(delay=0.5)
    sm.print_statistics()


# ============================================================================
# 示例4: 下载任务状态机
# ============================================================================

class PrepareDownloadState(State):
    """准备下载状态"""
    
    def __init__(self, url: str):
        super().__init__("PrepareDownload")
        self.url = url
    
    def entry(self):
        super().entry()
        print(f"准备下载: {self.url}")
        print("检查网络连接...")
    
    def process(self) -> Optional[State]:
        if self.get_elapsed_time() >= 1.0:
            # 90%概率连接成功
            if random.random() < 0.9:
                print("网络连接正常，开始下载")
                return DownloadingState(self.url)
            else:
                print("网络连接失败！")
                return DownloadErrorState("网络错误")
        return None


class DownloadingState(State):
    """下载中状态"""
    
    def __init__(self, url: str):
        super().__init__("Downloading")
        self.url = url
        self.total_size = 100
        self.downloaded = 0
    
    def entry(self):
        super().entry()
        print(f"开始下载 {self.url}...")
    
    def process(self) -> Optional[State]:
        # 模拟下载进度
        self.downloaded = min(self.total_size, int(self.get_elapsed_time() * 20))
        progress = (self.downloaded / self.total_size) * 100
        
        if int(self.get_elapsed_time() * 2) != int((self.get_elapsed_time() - 0.1) * 2):
            print(f"  下载进度: {progress:.0f}% ({self.downloaded}/{self.total_size}MB)")
        
        # 5%概率下载出错
        if random.random() < 0.05:
            return DownloadErrorState("下载中断")
        
        # 下载完成
        if self.downloaded >= self.total_size:
            return DownloadCompleteState()
        
        return None


class DownloadCompleteState(State):
    """下载完成状态"""
    
    def __init__(self):
        super().__init__("DownloadComplete")
    
    def entry(self):
        super().entry()
        print("✓ 下载完成！")
        
        # 记录成功次数
        success = self.state_machine.get_global_data('success_count', 0) + 1
        self.state_machine.set_global_data('success_count', success)
    
    def process(self) -> Optional[State]:
        if self.get_elapsed_time() >= 1.0:
            # 检查是否还有待下载文件
            queue = self.state_machine.get_global_data('download_queue', [])
            if queue:
                next_url = queue.pop(0)
                self.state_machine.set_global_data('download_queue', queue)
                print(f"\n队列中还有 {len(queue)} 个文件")
                return PrepareDownloadState(next_url)
            else:
                print("\n所有文件下载完成！")
                self.state_machine.stop()
        return None


class DownloadErrorState(State):
    """下载错误状态"""
    
    def __init__(self, error_msg: str):
        super().__init__("DownloadError")
        self.error_msg = error_msg
        self.retry_count = 0
        self.max_retries = 2
    
    def entry(self):
        super().entry()
        print(f"✗ 下载错误: {self.error_msg}")
        
        # 记录失败次数
        failures = self.state_machine.get_global_data('failure_count', 0) + 1
        self.state_machine.set_global_data('failure_count', failures)
    
    def process(self) -> Optional[State]:
        if self.get_elapsed_time() >= 2.0:
            self.retry_count += 1
            
            if self.retry_count <= self.max_retries:
                print(f"尝试重新下载 ({self.retry_count}/{self.max_retries})...")
                # 获取原URL重试
                url = self.state_machine.get_global_data('current_url', 'file.zip')
                return PrepareDownloadState(url)
            else:
                print("达到最大重试次数，放弃下载")
                self.state_machine.stop()
        
        return None


def example_download_manager():
    """示例：下载管理器"""
    print("\n" + "=" * 60)
    print("示例4: 下载管理器")
    print("=" * 60)
    
    # 设置下载队列
    download_queue = [
        'https://example.com/file1.zip',
        'https://example.com/file2.zip',
        'https://example.com/file3.zip',
    ]
    
    initial_url = download_queue.pop(0)
    
    sm = StateMachine(PrepareDownloadState(initial_url), name="DownloadManager")
    sm.set_global_data('download_queue', download_queue)
    sm.set_global_data('current_url', initial_url)
    
    sm.run(delay=0.2)
    
    success = sm.get_global_data('success_count', 0)
    failures = sm.get_global_data('failure_count', 0)
    print(f"\n下载统计: 成功 {success} 个, 失败 {failures} 个")
    
    sm.print_statistics()


# ============================================================================
# 主程序
# ============================================================================

if __name__ == "__main__":
    print("状态机框架 - 实用示例集合\n")
    
    examples = [
        ("游戏角色AI", example_game_ai),
        ("交通信号灯", example_traffic_light),
        ("自动售货机", example_vending_machine),
        ("下载管理器", example_download_manager),
    ]
    
    print("可用示例:")
    for i, (name, _) in enumerate(examples, 1):
        print(f"{i}. {name}")
    print("0. 运行所有示例")
    
    try:
        choice = input("\n请选择示例 (0-4): ").strip()
        
        if choice == '0':
            for name, func in examples:
                func()
                input("\n按 Enter 继续...")
        elif choice in ['1', '2', '3', '4']:
            idx = int(choice) - 1
            examples[idx][1]()
        else:
            print("无效选择")
    
    except KeyboardInterrupt:
        print("\n\n程序被中断")
    except Exception as e:
        print(f"\n错误: {e}")
    
    print("\n示例结束！")