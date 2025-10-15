import z3
from z3 import *
from Min3RTA import TDRTA
from typing import List, Any, Dict, Set, Tuple

class Encoding:
    def __init__(self, min3drta:TDRTA, sizes, sym_mode="bfs", extra_clauses=None):
        """
        初始化编码器
        
        参数:
        min3drta: 要编码的TDRTA实例
        sizes: 包含大小信息的字典（颜色数、节点数等）
        sym_mode: 对称模式
        extra_clauses: 额外的约束
        """
        self.min3drta = min3drta  # 存储TDRTA实例
        self.sizes = sizes  # 存储大小参数
        self.sym_mode = sym_mode  # 存储对称模式
        self.extra_clauses = extra_clauses  # 存储额外约束
        
        # 初始化Z3求解器
        self.solver = Solver()
        # 存储所有生成的变量
        self.variables = {}
        # 从sizes获取颜色数量
        self.n_colors = self.sizes
        # 获取节点列表，而不是节点数量
        self.node_list = list(self.min3drta.nodes)
        self.clauses = []

        # 生成时间区域编码
        self._generate_symbol_encoding()

    @classmethod
    def from_min3drta(cls, min3drta:TDRTA, sizes, sym_mode="bfs", extra_clauses=None):
        """
        类方法：从Min3RTA创建Encoding实例并返回clauses
        
        参数:
        min3drta: Min3RTA实例
        sizes: 大小参数
        sym_mode: 对称模式
        extra_clauses: 额外的clauses
        
        返回:
        编码后的clauses列表
        """
        # 创建Encoding实例
        encoding = cls(min3drta, sizes, sym_mode, extra_clauses)
        # 直接返回clauses
        return encoding.clauses()
    
    def _generate_symbol_encoding(self):
        print(f"生成编码")

    def color_accepting(self, color: int) -> int:
        """
        为接受状态创建颜色编码
        文献中称之为z变量
        
        参数:
        color: 颜色编号
        
        返回:
        对应的变量ID
        """
        var_name = f"accepting_{color}"
        if var_name not in self.variables:
            self.variables[var_name] = Bool(var_name)
        return self.variables[var_name]
    
    def color_node(self, node: int, color: int) -> int:
        """
        为自动机节点创建颜色编码
        文献中称之为x变量
        
        参数:
        node: 节点编号
        color: 颜色编号
        
        返回:
        对应的变量ID
        """
        var_name = f"node_{node}_color_{color}"
        if var_name not in self.variables:
            self.variables[var_name] = Bool(var_name)
        return self.variables[var_name]
    
    def parent_relation(self, token: Any, region: Any, color1: int, color2: int) -> int:
        """
        为转移关系创建编码
        文献中称之为y变量
        
        参数:
        token: 转移的符号或动作
        region: 时间区域约束
        color1: 源状态颜色
        color2: 目标状态颜色
        
        返回:
        对应的变量ID
        """
        # 变量名中包含时间区域信息
        var_name = f"trans_{token}_{region}_{color1}_{color2}"
        if var_name not in self.variables:
            self.variables[var_name] = Bool(var_name)
        return self.variables[var_name]
    
    def generate_onehot_color_clauses(self):
        """
        生成OneHot编码的颜色约束
        确保每个节点至少有一种颜色且最多有一种颜色
        
        返回:
        含有OneHot约束的Z3约束列表
        """
        # 使用SMT求解器添加约束
        for n in self.node_list:
            # 对于初始节点(节点0)，强制使用颜色0
            if n == 0:
                constraint = self.color_node(0, 0)
                self.solver.add(constraint)
                self.clauses.append(f"节点0必须使用颜色0: {constraint}")
            else:
                # 其他节点至少有一种颜色
                # 为节点创建布尔变量
                node_color_vars = []
                for c in range(self.n_colors):
                    node_color_vars.append(self.color_node(n, c))
                constraint = Or(*node_color_vars)
                self.solver.add(constraint)
                self.clauses.append(f"节点{n}至少有一种颜色: {constraint}")
            
            # 每个节点最多有一种颜色
            if n not in self.min3drta.registered_nodes:  # 跳过被忽略的拒绝节点
                for i in range(self.n_colors):
                    for j in range(i + 1, self.n_colors):  # i < j
                        # 两个变量不能同时为真
                        var_i = self.color_node(n, i)
                        var_j = self.color_node(n, j)
                        constraint = Not(And(var_i, var_j))
                        self.solver.add(constraint)
                        self.clauses.append(f"节点{n}的颜色{i}和{j}互斥: {constraint}")
    
    def generate_accept_reject_clauses(self):
        """
        生成接受状态和拒绝状态的约束
        
        返回:
        含有接受/拒绝状态约束的Z3约束列表
        """
        # 1. 接受节点的约束：如果节点n有颜色c，则颜色c必须是接受颜色
        for n in self.min3drta.accepting:
            for c in range(self.n_colors):
                color_var = self.color_node(n, c)
                accept_var = self.color_accepting(c)
                # 约束: 如果节点n有颜色c，则颜色c必须是接受颜色
                # 即 color_node(n, c) => color_accepting(c)
                # 等价于 Not(color_node(n, c)) OR color_accepting(c)
                constraint = Implies(color_var, accept_var)
                self.solver.add(constraint)
                self.clauses.append(f"接受节点{n}的颜色{c}必须是接受颜色: {constraint}")
        
        # 2. 拒绝节点的约束：如果节点n有颜色c，则颜色c不能是接受颜色
        for n in self.min3drta.rejecting:
            for c in range(self.n_colors):
                color_var = self.color_node(n, c)
                accept_var = self.color_accepting(c)
                # 约束: 如果节点n有颜色c，则颜色c不能是接受颜色
                # 即 color_node(n, c) => Not(color_accepting(c))
                # 等价于 Not(color_node(n, c)) OR Not(color_accepting(c))
                constraint = Implies(color_var, Not(accept_var))
                self.solver.add(constraint)
                self.clauses.append(f"拒绝节点{n}的颜色{c}不能是接受颜色: {constraint}")

    def generate_transition_clauses(self):
        """
        生成转移关系的约束
        确保对于树中的每条边，如果源节点有颜色c1且存在从c1经过特定时间区域到c2的转移，则目标节点有颜色c2
        
        返回:
        含有转移约束的Z3约束列表
        """
        # 遍历所有转移边标签
        for (source, target, key), (symbol, region_str) in self.min3drta.edge_labels.items():
            # 提取源节点和目标节点
            
            # 对所有可能的颜色组合添加约束
            for color1 in range(self.n_colors):
                for color2 in range(self.n_colors):
                    source_var = self.color_node(source, color1)
                    target_var = self.color_node(target, color2)
                    # 创建带时间区域的转移变量
                    trans_var = self.parent_relation(symbol, region_str, color1, color2)
                    
                    # 约束: 如果源节点颜色为color1且存在带区域约束的symbol转移到color2，
                    # 则目标节点必须具有颜色color2
                    # 即 (source_var AND trans_var) => target_var
                    constraint = Implies(And(source_var, trans_var), target_var)
                    self.solver.add(constraint)
                    self.clauses.append(f"节点{source}有颜色{color1}且存在从{color1}到{color2}的符号{symbol}转移,则节点{target}有颜色{color2}: {constraint}")
        
        # 添加确定性约束：从同一颜色状态、同一符号、相同或相交区域出发不能到达多个不同颜色状态
        self._add_deterministic_constraints()
        
        # 添加约束：每个符号/region组合至少存在一条转移边
        self._add_symbol_region_existence_constraints()
    
    def _add_deterministic_constraints(self):
        """
        添加确定性约束，确保从同一颜色状态出发，对于同一符号和相同/相交的时间区域，
        不能有多个目标颜色状态
        """
        # 创建字典，按照(color1, symbol)分组所有转移变量
        transitions_by_source = {}
        
        # 收集所有转移变量
        for var_name, var in self.variables.items():
            if var_name.startswith("trans_"):
                # 解析变量名 trans_symbol_region_color1_color2
                parts = var_name.split('_')
                if len(parts) >= 5:  # 确保变量名格式正确
                    symbol = parts[1]
                    region_str = '_'.join(parts[2:-2])  # 区域可能包含下划线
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
                        if symbol == "0":
                            print(f"确定性约束：从颜色{color1}通过符号{symbol}的转移{region1}到颜色{color2_i}和{region2}到颜色{color2_j}不能同时存在: {constraint}")
                        self.solver.add(constraint)
                        self.clauses.append(f"确定性约束：从颜色{color1}通过符号{symbol}的转移{region1}到颜色{color2_i}和{region2}到颜色{color2_j}不能同时存在: {constraint}")
    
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
    
    def _add_symbol_region_existence_constraints(self):
        """
        添加约束，确保每个符号/region组合至少存在一条转移边
        """
        # 收集所有唯一的符号/region组合
        symbol_region_pairs = set()
        for (source, target, key), (symbol, region_str) in self.min3drta.edge_labels.items():
            symbol_region_pairs.add((symbol, region_str))
        
        # 为每个符号/region组合添加约束
        for symbol, region_str in symbol_region_pairs:
            # 收集该符号/region组合的所有可能转移变量
            transition_vars = []
            for color1 in range(self.n_colors):
                for color2 in range(self.n_colors):
                    trans_var = self.parent_relation(symbol, region_str, color1, color2)
                    transition_vars.append(trans_var)
            
            # 约束：至少有一个转移变量为真
            if transition_vars:
                constraint = Or(*transition_vars)
                self.solver.add(constraint)
                self.clauses.append(f"符号{symbol}在区域{region_str}上至少存在一条转移边: {constraint}")
    
    def _add_complete_coverage_constraints(self):
        """
        添加新约束：对每个状态的每个符号/时间组合，都要有一条对应的转移路径
        
        这个约束确保：
        1. 对于原始TDRTA中的每条边(source, target, symbol, region)，在SMT编码中必须有对应的转移被激活
        2. 确保没有"孤立"的边，每个符号/时间组合都能找到转移路径
        """
        # 收集原始TDRTA中的所有边信息
        original_edges = []
        for (source, target, key), (symbol_id, region_str) in self.min3drta.edge_labels.items():
            original_edges.append({
                'source': source,
                'target': target, 
                'symbol_id': symbol_id,
                'region_str': region_str
            })
        
        print(f"原始TDRTA中共有 {len(original_edges)} 条边")
        
        # 为每条原始边添加约束：必须有对应的转移被激活
        for edge in original_edges:
            source = edge['source']
            target = edge['target']
            symbol_id = str(edge['symbol_id'])
            region_str = edge['region_str']
            
            # 找到所有可能匹配这条边的转移变量
            possible_transitions = []
            
            # 遍历所有颜色组合，找到可能实现这条边的转移
            for source_color in range(self.n_colors):
                for target_color in range(self.n_colors):
                    # 检查源节点是否可能有source_color颜色
                    source_color_var = self.color_node(source, source_color)
                    # 检查目标节点是否可能有target_color颜色  
                    target_color_var = self.color_node(target, target_color)
                    # 检查是否存在对应的转移变量
                    trans_var = self.parent_relation(symbol_id, region_str, source_color, target_color)
                    
                    # 添加三元组：(源节点颜色, 转移, 目标节点颜色)
                    possible_transitions.append(And(source_color_var, trans_var, target_color_var))
            
            if possible_transitions:
                # 约束：对于原始TDRTA中的每条边，必须至少有一种颜色组合能实现它
                edge_coverage = Or(*possible_transitions)
                self.solver.add(edge_coverage)
                self.clauses.append(f"原始边({source}->{target}, 符号{symbol_id}, 区域{region_str})必须有对应的转移路径: {edge_coverage}")
        
        # 额外约束：确保每个被使用的颜色状态在每个符号上都有完整的时间覆盖
        self._add_temporal_coverage_constraints()
        
        # 新增约束：确保每个状态对每个symbol_region组合都有转移
        self._add_state_symbol_region_coverage_constraints()
    
    def _add_state_symbol_region_coverage_constraints(self):
        """
        添加约束：确保每个状态对每个symbol_region组合都有转移
        
        例如，如果存在trans_4_(4, 5)，那么不仅要有从状态0和状态2出发的转移，
        还要有从状态1出发的转移
        """
        # 收集所有唯一的symbol_region组合
        symbol_region_pairs = set()
        for (source, target, key), (symbol_id, region_str) in self.min3drta.edge_labels.items():
            symbol_region_pairs.add((str(symbol_id), region_str))
        
        print(f"发现 {len(symbol_region_pairs)} 个symbol_region组合")
        
        # 对每个symbol_region组合和每个颜色状态添加约束
        for symbol_id, region_str in symbol_region_pairs:
            for source_color in range(self.n_colors):
                # 获取表示该颜色是否被使用的变量
                color_used_var = self.variables.get(f"color_{source_color}_used")
                if color_used_var is None:
                    continue
                
                # 收集从该颜色状态通过该symbol_region的所有可能转移
                transitions_from_color = []
                for target_color in range(self.n_colors):
                    trans_var = self.parent_relation(symbol_id, region_str, source_color, target_color)
                    transitions_from_color.append(trans_var)
                
                if transitions_from_color:
                    # 约束：如果颜色状态被使用，则必须有通过该symbol_region的转移
                    coverage_constraint = Implies(color_used_var, Or(*transitions_from_color))
                    self.solver.add(coverage_constraint)
                    self.clauses.append(f"颜色状态{source_color}被使用时，必须有通过符号{symbol_id}_区域{region_str}的转移: {coverage_constraint}")
    
    def _add_temporal_coverage_constraints(self):
        """
        添加时间覆盖约束：确保每个被使用的颜色状态对每个符号都有完整的时间轴覆盖
        """
        # 收集所有符号
        all_symbols = set()
        for (source, target, key), (symbol_id, region_str) in self.min3drta.edge_labels.items():
            all_symbols.add(str(symbol_id))
        
        # 为每个颜色状态和每个符号添加覆盖约束
        for color in range(self.n_colors):
            color_used_var = self.variables.get(f"color_{color}_used")
            if color_used_var is None:
                continue
                
            for symbol in all_symbols:
                # 收集从这个颜色状态通过这个符号的所有转移
                transitions_for_color_symbol = []
                
                for target_color in range(self.n_colors):
                    # 收集所有可能的区域
                    regions_for_symbol = set()
                    for (source, target, key), (sym_id, region_str) in self.min3drta.edge_labels.items():
                        if str(sym_id) == symbol:
                            regions_for_symbol.add(region_str)
                    
                    # 为每个区域创建转移变量
                    for region_str in regions_for_symbol:
                        trans_var = self.parent_relation(symbol, region_str, color, target_color)
                        transitions_for_color_symbol.append(trans_var)
                
                if transitions_for_color_symbol:
                    # 约束：如果颜色被使用，则通过该符号必须至少有一个转移
                    coverage_constraint = Implies(color_used_var, Or(*transitions_for_color_symbol))
                    # self.solver.add(coverage_constraint)
                    # self.clauses.append(f"颜色{color}被使用时，通过符号{symbol}必须至少有一个转移: {coverage_constraint}")

    def generate_min_colors_used_clauses(self):
        """
        生成约束，确保至少使用指定数量的颜色，并且每个颜色都至少参与一个转移关系
        
        返回:
        包含最小颜色使用约束的Z3约束列表
        """
        # 为每个颜色创建一个变量，表示该颜色是否被使用
        color_used_vars = []
        for c in range(self.n_colors):
            # 创建变量表示颜色c是否被至少一个节点使用
            vars_for_color = []
            for n in self.node_list:
                vars_for_color.append(self.color_node(n, c))
            
            # 颜色c被使用，当且仅当至少有一个节点使用了该颜色
            color_used_var = Bool(f"color_{c}_used")
            self.variables[f"color_{c}_used"] = color_used_var
            
            # 添加约束: color_used_var <=> Or(node_0_color_c, node_1_color_c, ...)
            constraint = (color_used_var == Or(*vars_for_color))
            self.solver.add(constraint)
            self.clauses.append(f"颜色{c}被使用当且仅当至少有一个节点使用该颜色: {constraint}")
            
            color_used_vars.append(color_used_var)
        
        # 添加约束，确保至少使用了指定数量的颜色
        # 从 PbGe(color_used_vars, 1) 可以获取到一个判断至少1个颜色被使用的约束
        # 我们需要 PbGe(color_used_vars, self.n_colors) 来确保所有颜色都被使用
        constraint = PbGe([(var, 1) for var in color_used_vars], self.n_colors)
        # self.solver.add(constraint)
        # self.clauses.append(f"至少使用了{self.n_colors}种颜色: {constraint}")
        
        # 添加新约束：确保每个颜色至少参与一个转移关系（作为源状态或目标状态）
        # self._add_color_transition_constraints()

    def _add_color_transition_constraints(self):
        """
        添加约束，确保每个颜色至少参与一个转移关系（作为源状态或目标状态）
        """
        # 收集所有转移变量
        transition_vars_by_color = {}
        for c in range(self.n_colors):
            transition_vars_by_color[c] = {
                'as_source': [],  # 作为源状态的转移变量
                'as_target': []   # 作为目标状态的转移变量
            }
        
        # 遍历所有可能的转移变量
        for var_name, var in self.variables.items():
            if var_name.startswith("trans_"):
                # 解析变量名，格式为：trans_symbol_region_color1_color2
                parts = var_name.split('_')
                if len(parts) >= 5:
                    color1 = int(parts[-2])  # 源状态颜色
                    color2 = int(parts[-1])  # 目标状态颜色
                    
                    # 添加到对应颜色的列表中
                    if color1 < self.n_colors:
                        transition_vars_by_color[color1]['as_source'].append(var)
                    if color2 < self.n_colors:
                        transition_vars_by_color[color2]['as_target'].append(var)
        
        # 添加约束：每个颜色至少参与一个转移关系
        for c in range(self.n_colors):
            # if c == 0:
            #     continue
            # 获取颜色c作为源状态的所有转移变量
            source_vars = transition_vars_by_color[c]['as_source']
            # 获取颜色c作为目标状态的所有转移变量
            target_vars = transition_vars_by_color[c]['as_target']
            
            # # 收集所有与颜色c相关的转移变量
            # all_transition_vars = source_vars + target_vars
            
            # # 如果没有与该颜色相关的转移变量，则直接跳过（理论上不应该发生）
            # if not all_transition_vars:
            #     continue
            
            # 添加约束：如果颜色c被使用，则至少有一个与之相关的转移变量为真
            color_used_var = self.variables[f"color_{c}_used"]
            
            # # 颜色c被使用 => 至少有一个与之相关的转移变量为真
            # # 即：Not(color_used_var) OR Or(transition_vars)
            # constraint = Implies(color_used_var, Or(*all_transition_vars))
            # self.solver.add(constraint)
            # self.clauses.append(f"颜色{c}被使用时，至少参与一个转移关系: {constraint}")
            
        #     # 为了进一步加强约束，确保每个颜色至少作为一个转移的源状态
        #     if source_vars:
        #         # 为颜色c创建一个变量，表示其是否作为源状态
        #         color_as_source_var = Bool(f"color_{c}_as_source")
        #         self.variables[f"color_{c}_as_source"] = color_as_source_var
                
        #         # color_as_source_var <=> Or(source_vars)
        #         source_constraint = (color_as_source_var == Or(*source_vars))
        #         self.solver.add(source_constraint)
                
        #         # 如果颜色c被使用，则它应该作为至少一个转移的源状态
        #         source_implication = Implies(color_used_var, color_as_source_var)
        #         self.solver.add(source_implication)
        #         self.clauses.append(f"颜色{c}被使用时，至少作为一个转移的源状态: {source_implication}")
            
            # 确保每个颜色至少作为一个转移的目标状态
            if target_vars:
                if c == 0:
                    continue
                # 为颜色c创建一个变量，表示其是否作为目标状态
                color_as_target_var = Bool(f"color_{c}_as_target")
                self.variables[f"color_{c}_as_target"] = color_as_target_var
                
                # color_as_target_var <=> Or(target_vars)
                target_constraint = (color_as_target_var == Or(*target_vars))
                self.solver.add(target_constraint)
                
                # 如果颜色c被使用，则它应该作为至少一个转移的目标状态
                target_implication = Implies(color_used_var, color_as_target_var)
                # self.solver.add(target_implication)
                # self.clauses.append(f"颜色{c}被使用时，至少作为一个转移的目标状态: {target_implication}")

        # 为每个颜色添加连通性约束
        for c in range(self.n_colors):
            # if c == 0:  # 跳过初始颜色
            #     continue
            
            # 添加与其他颜色的连接约束
            other_colors_vars = []
            
            # 收集与其他颜色的连接变量
            for var_name, var in self.variables.items():
                if var_name.startswith("trans_"):
                    parts = var_name.split('_')
                    if len(parts) >= 5:
                        color1 = int(parts[-2])
                        color2 = int(parts[-1])
                        
                        # 如果是当前颜色与其他颜色的连接
                        if (color1 == c and color2 != c) or (color2 == c and color1 != c):
                            other_colors_vars.append(var)
            
            # 如果有可能的连接变量
            if other_colors_vars:
                # 颜色c被使用时，必须与至少一个其他颜色有连接
                connection_constraint = Implies(self.variables[f"color_{c}_used"], Or(*other_colors_vars))
                # self.solver.add(connection_constraint)
                # self.clauses.append(f"颜色{c}被使用时，必须与至少一个其他颜色有连接: {connection_constraint}")

    def generate_clauses(self):
        """
        生成用于SMT求解器的约束并进行求解
        
        返回:
        求解结果和模型
        """
        # 清空已有约束列表
        self.clauses = []
        
        # 1. 生成并添加OneHot颜色编码约束
        self.generate_onehot_color_clauses()
        
        # 2. 生成并添加接受/拒绝状态约束
        self.generate_accept_reject_clauses()
        
        # 3. 生成并添加转移约束
        self.generate_transition_clauses()
        
        # 4. 添加最小颜色使用约束
        self.generate_min_colors_used_clauses()
        
        # 5. 添加完整覆盖约束（必须在color_used变量创建后调用）
        self._add_complete_coverage_constraints()
        
        # 6. 添加调试约束
        # debug_trans_var = self.parent_relation(0, "(4, 5)", 1, 0)
        # debug_constraint = debug_trans_var
        # self.solver.add(debug_constraint)
        # self.clauses.append(f"调试约束：强制trans_0_(4, 5)_1_0 = True: {debug_constraint}")
        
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
    
    