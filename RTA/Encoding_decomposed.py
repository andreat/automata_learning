import z3
from z3 import *
from Min3RTA import TDRTA
from typing import List, Any, Dict, Set, Tuple
from itertools import product

class EncodingDecomposed:
    def __init__(self, min3drta:TDRTA, sizes, sym_mode="bfs", extra_clauses=None):
        """
        初始化分解编码器
        
        参数:
        min3drta: 要编码的TDRTA实例
        sizes: 包含各子DRTA大小信息的元组，如(3,4)表示分解为两个子DRTA，状态数分别为3和4
        sym_mode: 对称模式
        extra_clauses: 额外的约束
        """
        self.min3drta = min3drta  # 存储TDRTA实例
        self.sizes = sizes  # 存储各子DRTA的大小参数
        self.sym_mode = sym_mode  # 存储对称模式
        self.extra_clauses = extra_clauses  # 存储额外约束
        
        # 初始化Z3求解器
        self.solver = Solver()
        # 存储所有生成的变量
        self.variables = {}
        # 子DRTA的数量
        self.n_sub_drtas = len(self.sizes)
        # 获取节点列表
        self.node_list = list(self.min3drta.nodes)
        self.clauses = []

        # 生成时间区域编码
        self._generate_symbol_encoding()

    @classmethod
    def from_min3drta(cls, min3drta:TDRTA, sizes, sym_mode="bfs", extra_clauses=None):
        """
        类方法：从Min3RTA创建EncodingDecomposed实例并返回clauses
        
        参数:
        min3drta: Min3RTA实例
        sizes: 大小参数元组
        sym_mode: 对称模式
        extra_clauses: 额外的clauses
        
        返回:
        编码后的clauses列表
        """
        # 创建EncodingDecomposed实例
        encoding = cls(min3drta, sizes, sym_mode, extra_clauses)
        # 直接返回clauses
        return encoding.clauses()
    
    def _generate_symbol_encoding(self):
        print(f"生成编码，分解为{self.n_sub_drtas}个子DRTA")

    def color_accepting(self, sub_drta_idx: int, color: int) -> int:
        """
        为接受状态创建颜色编码
        
        参数:
        sub_drta_idx: 子DRTA的索引
        color: 颜色编号
        
        返回:
        对应的变量ID
        """
        var_name = f"accepting_{sub_drta_idx}_{color}"
        if var_name not in self.variables:
            self.variables[var_name] = Bool(var_name)
        return self.variables[var_name]
    
    def color_node(self, sub_drta_idx: int, node: int, color: int) -> int:
        """
        为自动机节点创建颜色编码
        
        参数:
        sub_drta_idx: 子DRTA的索引
        node: 节点编号
        color: 颜色编号
        
        返回:
        对应的变量ID
        """
        var_name = f"node_{sub_drta_idx}_{node}_color_{color}"
        if var_name not in self.variables:
            self.variables[var_name] = Bool(var_name)
        return self.variables[var_name]
    
    def parent_relation(self, sub_drta_idx: int, token: Any, region: Any, color1: int, color2: int) -> int:
        """
        为转移关系创建编码
        
        参数:
        sub_drta_idx: 子DRTA的索引
        token: 转移的符号或动作
        region: 时间区域约束
        color1: 源状态颜色
        color2: 目标状态颜色
        
        返回:
        对应的变量ID
        """
        # 变量名中包含子DRTA索引和时间区域信息
        var_name = f"trans_{sub_drta_idx}_{token}_{region}_{color1}_{color2}"
        if var_name not in self.variables:
            self.variables[var_name] = Bool(var_name)
        return self.variables[var_name]
    
    def generate_onehot_color_clauses(self):
        """
        为每个子DRTA生成OneHot编码的颜色约束
        确保每个节点在每个子DRTA中至少有一种颜色且最多有一种颜色
        
        返回:
        含有OneHot约束的Z3约束列表
        """
        # 为每个子DRTA分别添加约束
        for sub_idx in range(self.n_sub_drtas):
            n_colors = self.sizes[sub_idx]  # 当前子DRTA的颜色数
            
            # 使用SMT求解器添加约束
            for n in self.node_list:
                # 对于初始节点(节点0)，强制使用颜色0
                if n == 0:
                    constraint = self.color_node(sub_idx, 0, 0)
                    self.solver.add(constraint)
                    self.clauses.append(f"子DRTA {sub_idx} 的节点0必须使用颜色0: {constraint}")
                else:
                    # 其他节点至少有一种颜色
                    # 为节点创建布尔变量
                    node_color_vars = []
                    for c in range(n_colors):
                        node_color_vars.append(self.color_node(sub_idx, n, c))
                    constraint = Or(*node_color_vars)
                    self.solver.add(constraint)
                    self.clauses.append(f"子DRTA {sub_idx} 的节点{n}至少有一种颜色: {constraint}")
                
                # 每个节点最多有一种颜色
                if n not in self.min3drta.registered_nodes:  # 跳过被忽略的拒绝节点
                    for i in range(n_colors):
                        for j in range(i + 1, n_colors):  # i < j
                            # 两个变量不能同时为真
                            var_i = self.color_node(sub_idx, n, i)
                            var_j = self.color_node(sub_idx, n, j)
                            constraint = Not(And(var_i, var_j))
                            self.solver.add(constraint)
                            self.clauses.append(f"子DRTA {sub_idx} 的节点{n}的颜色{i}和{j}互斥: {constraint}")
    
    def generate_accept_reject_clauses(self):
        """
        生成接受状态和拒绝状态的约束
        - 所有的子DRTA都要接受所有正例
        - 每一个负例至少被一个子DRTA拒绝
        
        返回:
        含有接受/拒绝状态约束的Z3约束列表
        """
        # 1. 所有子DRTA都接受所有正例
        for n in self.min3drta.accepting:
            for sub_idx in range(self.n_sub_drtas):
                n_colors = self.sizes[sub_idx]
                for c in range(n_colors):
                    color_var = self.color_node(sub_idx, n, c)
                    accept_var = self.color_accepting(sub_idx, c)
                    # 约束: 如果节点n有颜色c，则颜色c必须是接受颜色
                    constraint = Implies(color_var, accept_var)
                    self.solver.add(constraint)
                    self.clauses.append(f"子DRTA {sub_idx} 的接受节点{n}的颜色{c}必须是接受颜色: {constraint}")
        
        # 2. 负例必须被至少一个子DRTA拒绝
        # 模仿代码模式：对于每个负例节点，对于所有可能的颜色组合，至少有一个子DRTA拒绝该节点
        for n in self.min3drta.rejecting:  # v \in V^{-}
            # 生成所有可能的颜色组合
            color_combinations = product(*[range(self.sizes[sub_idx]) for sub_idx in range(self.n_sub_drtas)])
            
            for colors in color_combinations:
                # 对于每个颜色组合，构建一个子句
                clause_vars = []
                
                for sub_idx, c in enumerate(colors):
                    color_var = self.color_node(sub_idx, n, c)  # x_{v,i}^{k}
                    accept_var = self.color_accepting(sub_idx, c)  # z_{i}^{k}
                    # 子句: Not(color_var) OR Not(accept_var)
                    # 等价于: color_var AND accept_var => False
                    # 即：如果节点n在子DRTA sub_idx中被分配颜色c且颜色c是接受颜色，则矛盾
                    subclause = Or(Not(color_var), Not(accept_var))
                    clause_vars.append(subclause)
                
                # 至少有一个子DRTA拒绝该节点（对于这个颜色组合）
                # 即：至少有一个子句为真
                constraint = Or(*clause_vars)
                self.solver.add(constraint)
                self.clauses.append(f"负例节点{n}在颜色组合{colors}下至少被一个子DRTA拒绝: {constraint}")

    def generate_transition_clauses(self):
        """
        为每个子DRTA生成转移关系的约束
        确保对于树中的每条边，如果源节点有颜色c1且存在从c1经过特定时间区域到c2的转移，则目标节点有颜色c2
        
        返回:
        含有转移约束的Z3约束列表
        """
        # 为每个子DRTA分别添加约束
        for sub_idx in range(self.n_sub_drtas):
            n_colors = self.sizes[sub_idx]  # 当前子DRTA的颜色数
            
            # 遍历所有转移边标签
            for (source, target, key), (symbol, region_str) in self.min3drta.edge_labels.items():
                # 对所有可能的颜色组合添加约束
                for color1 in range(n_colors):
                    for color2 in range(n_colors):
                        source_var = self.color_node(sub_idx, source, color1)
                        target_var = self.color_node(sub_idx, target, color2)
                        # 创建带时间区域的转移变量
                        trans_var = self.parent_relation(sub_idx, symbol, region_str, color1, color2)
                        
                        # 约束: 如果源节点颜色为color1且存在带区域约束的symbol转移到color2，
                        # 则目标节点必须具有颜色color2
                        constraint = Implies(And(source_var, trans_var), target_var)
                        self.solver.add(constraint)
                        self.clauses.append(f"子DRTA {sub_idx} 的节点{source}有颜色{color1}且存在从{color1}到{color2}的符号{symbol}转移,则节点{target}有颜色{color2}: {constraint}")
            
            # 添加确定性约束：从同一颜色状态、同一符号、相同或相交区域出发不能到达多个不同颜色状态
            self._add_deterministic_constraints(sub_idx, n_colors)
        
        # 添加全局约束：每个符号/region组合在至少一个子DRTA中存在一条转移边
        # self._add_global_symbol_region_existence_constraints()

    def _add_deterministic_constraints(self, sub_idx, n_colors):
        """
        为指定子DRTA添加确定性约束，确保从同一颜色状态出发，对于同一符号和相同/相交的时间区域，
        不能有多个目标颜色状态
        
        参数:
        sub_idx: 子DRTA的索引
        n_colors: 子DRTA的颜色数
        """
        # 创建字典，按照(color1, symbol)分组所有转移变量
        transitions_by_source = {}
        
        # 收集所有转移变量
        for var_name, var in self.variables.items():
            if var_name.startswith(f"trans_{sub_idx}_"):
                # 解析变量名 trans_sub_idx_symbol_region_color1_color2
                parts = var_name.split('_')
                if len(parts) >= 6:  # 确保变量名格式正确
                    symbol = parts[2]
                    region_str = '_'.join(parts[3:-2])  # 区域可能包含下划线
                    color1 = int(parts[-2])
                    color2 = int(parts[-1])
                    
                    # 按(color1, symbol)分组
                    key = (color1, symbol)
                    if key not in transitions_by_source:
                        transitions_by_source[key] = []
                    
                    transitions_by_source[key].append((region_str, color2, var))
        
        # 对每组添加确定性约束
        for (color1, symbol), transitions in transitions_by_source.items():
            # 对每一对可能相交的区域添加约束
            for i in range(len(transitions)):
                region1, color2_i, var_i = transitions[i]
                
                for j in range(i+1, len(transitions)):
                    region2, color2_j, var_j = transitions[j]
                    
                    # 如果是不同的目标颜色且区域可能相交
                    if color2_i != color2_j and self._regions_may_intersect(region1, region2):
                        # 添加约束：这两个转移不能同时为真
                        constraint = Not(And(var_i, var_j))
                        self.solver.add(constraint)
                        self.clauses.append(f"子DRTA {sub_idx} 的确定性约束：从颜色{color1}通过符号{symbol}的转移{region1}到颜色{color2_i}和{region2}到颜色{color2_j}不能同时存在: {constraint}")
    
    def _regions_may_intersect(self, region1_str, region2_str):
        """
        判断两个时间区域是否可能相交
        
        参数:
        region1_str, region2_str: 表示时间区域的字符串
        
        返回:
        bool: 如果区域可能相交返回True，否则返回False
        """
        # 简单判断：如果区域字符串完全相同，则它们一定相交
        if region1_str == region2_str:
            return True
            
        # 解析区间字符串，同时保留区间的开闭性质
        def parse_region(region_str):
            # 移除空格
            region_str = region_str.replace(" ", "")
            
            # 解析区间的值和开闭性质
            lower_closed = region_str.startswith("[")
            upper_closed = region_str.endswith("]")
            
            # 提取区间值
            inner_str = region_str[1:-1]  # 移除两端的括号
            parts = inner_str.split(",")
            if len(parts) != 2:
                return None
                
            try:
                lower = float(parts[0]) if parts[0] != "∞" and parts[0] != "inf" else float('-inf')
                upper = float(parts[1]) if parts[1] != "∞" and parts[1] != "inf" else float('inf')
                return (lower, upper, lower_closed, upper_closed)
            except ValueError:
                return None
        
        # 尝试解析两个区域
        region1 = parse_region(region1_str)
        region2 = parse_region(region2_str)
        
        # 如果无法解析，保守地假设它们可能相交
        if region1 is None or region2 is None:
            return True
            
        # 检查区间是否相交，考虑开闭性质
        lower1, upper1, lower1_closed, upper1_closed = region1
        lower2, upper2, lower2_closed, upper2_closed = region2
        
        # 区间1完全在区间2的左侧
        if upper1 < lower2 or (upper1 == lower2 and (not upper1_closed or not lower2_closed)):
            return False
            
        # 区间1完全在区间2的右侧
        if lower1 > upper2 or (lower1 == upper2 and (not lower1_closed or not upper2_closed)):
            return False
            
        # 否则区间相交
        return True
    
    def _add_global_symbol_region_existence_constraints(self):
        """
        添加全局约束，确保每个符号/region组合在至少一个子DRTA中存在一条转移边
        """
        # 收集所有唯一的符号/region组合
        symbol_region_pairs = set()
        for (source, target, key), (symbol, region_str) in self.min3drta.edge_labels.items():
            symbol_region_pairs.add((symbol, region_str))
        
        # 为每个符号/region组合添加全局约束
        for symbol, region_str in symbol_region_pairs:
            # 收集所有子DRTA中该符号/region组合的转移变量
            all_transition_vars = []
            
            for sub_idx in range(self.n_sub_drtas):
                n_colors = self.sizes[sub_idx]
                for color1 in range(n_colors):
                    for color2 in range(n_colors):
                        trans_var = self.parent_relation(sub_idx, symbol, region_str, color1, color2)
                        all_transition_vars.append(trans_var)
            
            # 约束：在至少一个子DRTA中至少有一个转移变量为真
            if all_transition_vars:
                constraint = Or(*all_transition_vars)
                self.solver.add(constraint)
                self.clauses.append(f"符号{symbol}在区域{region_str}上在至少一个子DRTA中存在一条转移边: {constraint}")

    def generate_min_colors_used_clauses(self):
        """
        为每个子DRTA生成最小颜色使用约束，确保每个子DRTA都使用了指定数量的颜色
        
        返回:
        包含最小颜色使用约束的Z3约束列表
        """
        # 为每个子DRTA分别添加约束
        for sub_idx in range(self.n_sub_drtas):
            n_colors = self.sizes[sub_idx]  # 当前子DRTA的颜色数
            
            # 为每个颜色创建一个变量，表示该颜色是否被使用
            color_used_vars = []
            for c in range(n_colors):
                # 创建变量表示颜色c是否被至少一个节点使用
                vars_for_color = []
                for n in self.node_list:
                    vars_for_color.append(self.color_node(sub_idx, n, c))
                
                # 颜色c被使用，当且仅当至少有一个节点使用了该颜色
                color_used_var = Bool(f"color_{sub_idx}_{c}_used")
                self.variables[f"color_{sub_idx}_{c}_used"] = color_used_var
                
                # 添加约束: color_used_var <=> Or(node_0_color_c, node_1_color_c, ...)
                constraint = (color_used_var == Or(*vars_for_color))
                self.solver.add(constraint)
                self.clauses.append(f"子DRTA {sub_idx} 的颜色{c}被使用当且仅当至少有一个节点使用该颜色: {constraint}")
                
                color_used_vars.append(color_used_var)
            
            # 添加约束，确保至少使用了指定数量的颜色
            constraint = PbGe([(var, 1) for var in color_used_vars], n_colors)
            self.solver.add(constraint)
            self.clauses.append(f"子DRTA {sub_idx} 至少使用了{n_colors}种颜色: {constraint}")
            
            # 添加新约束：确保每个颜色至少参与一个转移关系（作为源状态或目标状态）
            self._add_color_transition_constraints(sub_idx, n_colors)
    
    def _add_color_transition_constraints(self, sub_idx, n_colors):
        """
        为指定子DRTA添加约束，确保每个颜色与其他颜色有连接
        
        参数:
        sub_idx: 子DRTA的索引
        n_colors: 子DRTA的颜色数
        """
        # 为每个颜色添加连通性约束
        for c in range(n_colors):
            if c == 0:  # 跳过初始颜色
                continue
            
            # 添加与其他颜色的连接约束
            other_colors_vars = []
            
            # 收集与其他颜色的连接变量
            for var_name, var in self.variables.items():
                if var_name.startswith(f"trans_{sub_idx}_"):
                    parts = var_name.split('_')
                    if len(parts) >= 6:
                        color1 = int(parts[-2])
                        color2 = int(parts[-1])
                        
                        # 如果是当前颜色与其他颜色的连接
                        if (color1 == c and color2 != c) or (color2 == c and color1 != c):
                            other_colors_vars.append(var)
            
            # 如果有可能的连接变量
            if other_colors_vars:
                # 颜色c被使用时，必须与至少一个其他颜色有连接
                color_used_var = self.variables[f"color_{sub_idx}_{c}_used"]
                connection_constraint = Implies(color_used_var, Or(*other_colors_vars))
                self.solver.add(connection_constraint)
                self.clauses.append(f"子DRTA {sub_idx} 的颜色{c}被使用时，必须与至少一个其他颜色有连接: {connection_constraint}")

    def generate_clauses(self):
        """
        生成用于SMT求解器的约束并进行求解
        
        返回:
        求解结果和模型
        """
        # 清空已有约束列表
        self.clauses = []
        
        # 1. 生成并添加OneHot颜色编码约束（对每个子DRTA）
        self.generate_onehot_color_clauses()
        
        # 2. 生成并添加接受/拒绝状态约束（对所有子DRTA）
        self.generate_accept_reject_clauses()
        
        # 3. 生成并添加转移约束（对每个子DRTA）
        self.generate_transition_clauses()
        
        # 4. 添加最小颜色使用约束（对每个子DRTA）
        self.generate_min_colors_used_clauses()
        
        # 返回求解结果
        print(f"已添加 {len(self.clauses)} 个约束到SMT求解器")
        for i, clause in enumerate(self.clauses):
            print(f"约束 {i+1}: {clause}")
        
        # 尝试求解
        result = self.solver.check()
        if result == sat:
            print("SMT求解器找到解")
            model = self.solver.model()
            return (result, model)
        else:
            print(f"SMT求解器结果: {result}")
            return (result, None) 