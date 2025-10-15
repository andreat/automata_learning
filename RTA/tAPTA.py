class Region:
    """表示时间区域的类，可以是单点[t,t]或区间(t1,t2)"""
    def __init__(self, lower, upper, lower_inclusive=True, upper_inclusive=False):
        # 下界值
        self.lower = lower
        # 上界值
        self.upper = upper
        # 下界是否包含（闭区间）
        self.lower_inclusive = lower_inclusive
        # 上界是否包含（闭区间）
        self.upper_inclusive = upper_inclusive
    
    def contains(self, value):
        """检查该区域是否包含给定值"""
        # 检查值是否大于等于下界（闭区间）或严格大于下界（开区间）
        if self.lower_inclusive:
            lower_check = value >= self.lower
        else:
            lower_check = value > self.lower
        
        # 检查值是否小于等于上界（闭区间）或严格小于上界（开区间）
        if self.upper_inclusive:
            upper_check = value <= self.upper
        else:
            upper_check = value < self.upper
        
        # 只有同时满足下界和上界条件时，返回True
        return lower_check and upper_check
    
    def __str__(self):
        # 字符串表示，根据包含关系显示为[x,y]、(x,y)、[x,y)或(x,y]
        left = '[' if self.lower_inclusive else '('
        right = ']' if self.upper_inclusive else ')'
        # 如果上界是无穷大，使用∞符号
        upper_str = str(self.upper) if self.upper != float('inf') else '∞'
        return f"{left}{self.lower}, {upper_str}{right}"
    
    def __eq__(self, other):
        # 判断两个区域是否相等
        if not isinstance(other, Region):
            return False
        # 比较所有属性是否完全相同
        return (self.lower == other.lower and 
                self.upper == other.upper and 
                self.lower_inclusive == other.lower_inclusive and 
                self.upper_inclusive == other.upper_inclusive)
    
    def __hash__(self):
        # 生成哈希值，用于作为字典键或集合元素
        return hash((self.lower, self.upper, self.lower_inclusive, self.upper_inclusive))


class State:
    """TAPTA中的状态"""
    def __init__(self, state_id):
        # 状态的唯一标识符
        self.id = state_id
        # 是否为接受状态（默认为False）
        self.is_accepting = False
        # 是否为拒绝状态（默认为False）
        self.is_rejecting = False
        # 状态转换字典，键为(符号, 区域)对，值为目标状态
        self.transitions = {}  # {(symbol, region): target_state}
    
    def add_transition(self, symbol, region, target_state):
        """添加从当前状态到目标状态的转换"""
        # 将(符号, 区域)对作为键，目标状态作为值，添加到转换字典中
        self.transitions[(symbol, region)] = target_state
    
    def get_transition(self, symbol, region):
        """获取给定符号和区域的转换目标状态"""
        # 遍历所有转换
        for (sym, reg), target in self.transitions.items():
            # 如果找到匹配的符号和区域，返回对应的目标状态
            if sym == symbol and reg == region:
                return target
        # 如果没有找到匹配的转换，返回None
        return None
    
    def mark_as_accepting(self):
        """将状态标记为接受状态"""
        # 设置为接受状态
        self.is_accepting = True
        # 确保不同时是拒绝状态
        self.is_rejecting = False
    
    def mark_as_rejecting(self):
        """将状态标记为拒绝状态"""
        # 设置为拒绝状态
        self.is_rejecting = True
        # 确保不同时是接受状态
        self.is_accepting = False


class TAPTA:
    """时间自动机（Timed Automaton with Pure Time Actions）"""
    def __init__(self):
        # 存储所有状态的字典，键为状态ID，值为状态对象
        self.states = {}
        # 创建并设置初始状态q0
        self.initial_state = self.create_state()
        
    def create_state(self):
        """创建新状态并返回"""
        # 使用当前状态数量作为新状态的ID
        state_id = len(self.states)
        # 创建新状态对象
        state = State(state_id)
        # 将新状态添加到状态字典中
        self.states[state_id] = state
        # 返回新创建的状态
        return state
    
    def delta(self, state, symbol_region_pair):
        """转换函数δ(q, (σ, I))"""
        # 从符号-区域对中解包符号和区域
        symbol, region = symbol_region_pair
        # 调用状态的get_transition方法获取目标状态
        return state.get_transition(symbol, region)
    
    def add_transition(self, source_state, symbol, region, target_state):
        """添加从源状态到目标状态的转换"""
        # 调用源状态的add_transition方法添加转换
        source_state.add_transition(symbol, region, target_state)


def BuildTimedAPTA(S_positive, S_negative):
    """
    构建时间APTA自动机 (符合伪代码命名)
    
    参数:
    S_positive: 正例集合，每个例子是一个时间轨迹，例如[(a,1), (b,2)]
    S_negative: 负例集合，格式同上
    
    返回:
    构建好的TAPTA自动机
    """
    # 合并正例和负例集合，用于计算最大常数和构建自动机
    S = S_positive + S_negative
    
    # 确定最大常数κ (向上取整到最近的整数)
    kappa = 0
    # 遍历所有轨迹
    for trace in S:
        # 遍历轨迹中的每个符号-时间对
        for _, tau in trace:
            # 计算时间值向上取整后的最大值
            kappa = max(kappa, int(tau) + (1 if tau > int(tau) else 0))
    
    # 输出计算得到的最大常数κ
    print(f"计算得到最大常数κ: {kappa}")
    
    # 定义时间区域列表
    Regions = []
    # 添加[0,0]区域（精确的时间点0）
    Regions.append(Region(0, 0, True, True))
    
    # 添加(0,1), [1,1], ..., [kappa, kappa]区域
    for i in range(kappa):
        # 添加(i, i+1)区域（开区间）
        Regions.append(Region(i, i+1, False, False))
        # 添加[i+1, i+1]区域（精确的时间点i+1）
        Regions.append(Region(i+1, i+1, True, True))
    
    # 添加(kappa, infinity)区域（表示大于κ的所有时间值）
    Regions.append(Region(kappa, float('inf'), False, False))
    
    # 打印所有创建的时间区域
    print("创建的时间区域:")
    for r in Regions:
        print(f"  {r}")
    
    # 初始化TAPTA自动机
    T = TAPTA()
    
    # 对每个轨迹进行处理
    for omega in S:
        # 从初始状态q0开始
        q = T.initial_state
        
        # 遍历轨迹中的每个符号-时间对
        for i in range(len(omega)):
            # 解包当前符号和时间值
            sigma, tau = omega[i]
            
            # 找到时间值所在的区域I
            I = None
            # 遍历所有区域，找到包含当前时间值的区域
            for region in Regions:
                if region.contains(tau):
                    I = region
                    break
            
            # 调试信息，显示时间值映射到哪个区域
            print(f"时间值 {tau} 映射到区域 {I}")
            
            # 如果没有对应的转换，创建新状态和转换
            if T.delta(q, (sigma, I)) is None:
                # 创建新状态
                q_new = T.create_state()
                # 添加从当前状态到新状态的转换
                T.add_transition(q, sigma, I, q_new)
            
            # 移动到下一个状态（无论是新创建的还是已存在的）
            q = T.delta(q, (sigma, I))
        
        # 标记最终状态
        if omega in S_positive:
            # 如果轨迹是正例，将最终状态标记为接受状态
            q.mark_as_accepting()
        else:
            # 如果轨迹是负例，将最终状态标记为拒绝状态
            q.mark_as_rejecting()
    
    # 返回构建好的TAPTA自动机
    return T
