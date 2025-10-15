#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Min-3RTA.py
最小化3RTA（带时间的区域树自动机）的实现
使用增量构造的方式实现算法1的功能
"""

from tAPTA import Region, State
import copy
# 导入可视化相关模块
import os
import matplotlib.pyplot as plt
try:
    import graphviz
    GRAPHVIZ_AVAILABLE = True
except ImportError:
    GRAPHVIZ_AVAILABLE = False
    print("注意: graphviz库未安装或无法导入。")
    print("如需使用graphviz，请运行: pip install graphviz")
    print("并确保系统中安装了Graphviz软件: https://graphviz.org/download/")

# 设置Graphviz可执行文件路径
GRAPHVIZ_DOT_PATH = "C:/Program Files/Graphviz/bin/dot.exe"
if os.path.exists(GRAPHVIZ_DOT_PATH) and GRAPHVIZ_AVAILABLE:
    # 如果存在，设置环境变量
    os.environ["PATH"] += os.pathsep + os.path.dirname(GRAPHVIZ_DOT_PATH)
    # 设置graphviz库的dot命令路径
    graphviz.backend.dot_command = GRAPHVIZ_DOT_PATH

class RegionTreeNode:
    """区域树节点，表示Min-3RTA中的一个状态"""
    def __init__(self, state_id, is_accepting=False, is_rejecting=False):
        # 节点标识符
        self.id = state_id
        # 接受状态标记
        self.is_accepting = is_accepting
        # 拒绝状态标记
        self.is_rejecting = is_rejecting
        # 转换字典，格式为 {(symbol, region): target_node_id}
        self.transitions = {}
        # 记录已注册的等价节点
        self.registered_equivalent = None
    
    def add_transition(self, symbol, region, target_node_id):
        """添加从当前节点到目标节点的转换"""
        # 检查是否存在相同字母但不同时间区域的转换
        for (sym, reg), target in list(self.transitions.items()):
            if sym == symbol and target == target_node_id:
                # 合并时间区域
                merged_region = self._merge_regions(reg, region)
                # 删除旧转换
                del self.transitions[(sym, reg)]
                # 添加合并后的新转换
                self.transitions[(sym, merged_region)] = target_node_id
                return
        
        # 如果没有需要合并的，直接添加新转换
        self.transitions[(symbol, region)] = target_node_id
    
    def _merge_regions(self, region1, region2):
        """合并两个时间区域"""
        # 获取两个区域的下界和上界
        lower = min(region1.lower, region2.lower)
        upper = max(region1.upper, region2.upper)
        
        # 确定合并后的包含关系
        lower_inclusive = (region1.lower == lower and region1.lower_inclusive) or \
                          (region2.lower == lower and region2.lower_inclusive)
        
        upper_inclusive = (region1.upper == upper and region1.upper_inclusive) or \
                          (region2.upper == upper and region2.upper_inclusive)
        
        # 创建新的合并区域
        return Region(lower, upper, lower_inclusive, upper_inclusive)
    
    def has_children(self):
        """检查节点是否有子节点"""
        return len(self.transitions) > 0
    
    def get_last_child(self):
        """获取字典序最大的子节点ID"""
        if not self.has_children():
            return None
        
        # 按字母和区域排序，返回字典序最大的子节点
        # 这里我们优先考虑字母，然后考虑区域
        sorted_transitions = sorted(self.transitions.items(), 
                                   key=lambda x: (x[0][0], x[0][1].lower, x[0][1].upper))
        
        # 返回最后一个转换的目标节点ID
        return sorted_transitions[-1][1]
    
    def is_equivalent_to(self, other_node, node_map):
        """检查当前节点是否与另一个节点等价"""
        # 条件1：接受/拒绝状态必须相同
        if self.is_accepting != other_node.is_accepting or \
           self.is_rejecting != other_node.is_rejecting:
            return False
        
        # 获取两个节点的所有字母集合
        self_symbols = {sym for (sym, _) in self.transitions.keys()}
        other_symbols = {sym for (sym, _) in other_node.transitions.keys()}
        
        # 合并字母集合
        all_symbols = self_symbols.union(other_symbols)
        
        # 条件2：对于每个字母，要么都没有后继，要么后继等价
        for symbol in all_symbols:
            # 获取当前节点对应符号的所有区域和目标
            self_regions_targets = [(reg, target) for (sym, reg), target in self.transitions.items() 
                                   if sym == symbol]
            
            # 获取另一节点对应符号的所有区域和目标
            other_regions_targets = [(reg, target) for (sym, reg), target in other_node.transitions.items() 
                                    if sym == symbol]
            
            # 如果一个有后继而另一个没有，则不等价
            if bool(self_regions_targets) != bool(other_regions_targets):
                return False
            
            # 如果都有后继，检查后继是否等价
            if self_regions_targets and other_regions_targets:
                # 为简化比较，我们检查每个目标节点是否等价或是同一个已注册节点
                for _, self_target in self_regions_targets:
                    self_target_node = node_map[self_target]
                    equivalent_found = False
                    
                    for _, other_target in other_regions_targets:
                        other_target_node = node_map[other_target]
                        
                        # 如果目标节点相同或者等价，标记为已找到等价
                        if self_target == other_target or \
                           (self_target_node.registered_equivalent is not None and 
                            self_target_node.registered_equivalent == other_target_node.registered_equivalent) or \
                           (other_target_node.registered_equivalent is not None and
                            other_target_node.registered_equivalent == self_target_node.registered_equivalent):
                            equivalent_found = True
                            break
                    
                    # 如果没有找到等价的目标节点，则不等价
                    if not equivalent_found:
                        return False
        
        # 通过所有检查，节点等价
        return True

class Min3RTA:
    """最小化3RTA（带时间的区域树自动机）"""
    def __init__(self):
        # 节点映射，从ID到节点对象
        self.nodes = {}
        # 注册表，存储每个等价类的代表节点
        self.register = set()
        # 初始状态ID
        self.initial_node_id = 0
        # 下一个可用节点ID
        self.next_node_id = 0
        # 用于跟踪最后添加的样本的路径
        self.last_path = []
    
    def create_node(self, is_accepting=False, is_rejecting=False):
        """创建新节点并返回ID"""
        node_id = self.next_node_id
        self.nodes[node_id] = RegionTreeNode(node_id, is_accepting, is_rejecting)
        self.next_node_id += 1
        return node_id
    
    def process_sample(self, sample, is_positive):
        """处理单个样本"""
        if not sample:
            # 如果是空样本，只标记初始状态
            if is_positive:
                self.nodes[self.initial_node_id].is_accepting = True
            else:
                self.nodes[self.initial_node_id].is_rejecting = True
            return
        
        # 如果是第一个样本，需要创建初始节点
        if not self.nodes:
            self.initial_node_id = self.create_node()
        
        # 当前节点从初始节点开始
        current_id = self.initial_node_id
        path = [current_id]  # 跟踪路径
        
        # 找到共同前缀
        i = 0
        while i < len(sample):
            symbol, time = sample[i]
            # 查找是否有对应的转换
            found = False
            
            for (sym, region), target_id in list(self.nodes[current_id].transitions.items()):
                if sym == symbol and region.contains(time):
                    current_id = target_id
                    path.append(current_id)
                    found = True
                    i += 1
                    break
            
            if not found:
                break
        
        # 添加剩余后缀
        for j in range(i, len(sample)):
            symbol, time = sample[j]
            # 将时间值映射到整数区间，如1.3映射到[1,2]
            lower_bound = int(time)
            upper_bound = lower_bound + 1
            region = Region(lower_bound, upper_bound, True, False)  # [lower, upper)区间
            print(f"将时间值 {time} 映射到区间 {region}")
            
            # 创建新节点
            new_id = self.create_node()
            
            # 添加转换
            self.nodes[current_id].add_transition(symbol, region, new_id)
            
            current_id = new_id
            path.append(current_id)
        
        # 标记最后的状态
        if is_positive:
            self.nodes[current_id].is_accepting = True
        else:
            self.nodes[current_id].is_rejecting = True
        
        # 保存路径用于后续处理
        self.last_path = path
        
        # 从当前节点开始执行replace_or_register
        self.replace_or_register(current_id)
    
    def replace_or_register(self, node_id):
        """执行replace_or_register算法"""
        # 如果节点没有子节点，无需处理
        if not self.nodes[node_id].has_children():
            # 检查是否有等价节点已在注册表中
            self._check_and_register(node_id)
            return
        
        # 获取字典序最大的子节点
        r_id = self.nodes[node_id].get_last_child()
        
        # 递归处理子节点
        if self.nodes[r_id].has_children():
            self.replace_or_register(r_id)
        
        # 检查是否有等价节点已在注册表中
        self._check_and_register(r_id)
    
    def _check_and_register(self, node_id):
        """检查节点是否有等价节点在注册表中，如有则合并，否则注册"""
        node = self.nodes[node_id]
        
        # 检查注册表中是否有等价节点
        for reg_id in self.register:
            reg_node = self.nodes[reg_id]
            
            if node.is_equivalent_to(reg_node, self.nodes):
                # 找到等价节点，更新引用
                node.registered_equivalent = reg_id
                
                # 更新所有指向该节点的转换
                self._update_transitions(node_id, reg_id)
                
                return
        
        # 如果没有等价节点，将该节点添加到注册表
        self.register.add(node_id)
    
    def _update_transitions(self, old_id, new_id):
        """更新所有指向old_id的转换为指向new_id"""
        for node in self.nodes.values():
            for (symbol, region), target_id in list(node.transitions.items()):
                if target_id == old_id:
                    # 更新转换
                    node.transitions[(symbol, region)] = new_id
    
    def build_from_samples(self, positive_samples, negative_samples):
        """从样本集合构建最小化自动机"""
        # 对所有样本按字典序排序
        all_samples = [(sample, True) for sample in positive_samples] + \
                     [(sample, False) for sample in negative_samples]
        
        # 按字典序排序（忽略时间值）
        all_samples.sort(key=lambda x: [sym for sym, _ in x[0]])
        
        # 逐一处理样本
        for sample, is_positive in all_samples:
            self.process_sample(sample, is_positive)
        
        # 最终处理，确保所有节点都经过了replace_or_register
        if self.last_path:
            for node_id in reversed(self.last_path):
                if node_id in self.nodes:  # 确保节点未被删除
                    self.replace_or_register(node_id)
    
    def print_automaton(self):
        """打印自动机结构"""
        print("最小化3RTA自动机:")
        print(f"节点数量: {len(self.nodes)}")
        print(f"注册节点数量: {len(self.register)}")
        
        # 打印所有节点
        for node_id, node in self.nodes.items():
            state_type = "初始状态" if node_id == self.initial_node_id else f"状态{node_id}"
            
            if node.is_accepting:
                state_type += " (接受状态)"
            if node.is_rejecting:
                state_type += " (拒绝状态)"
            
            registered = " [已注册]" if node_id in self.register else ""
            equivalent = f" -> {node.registered_equivalent}" if node.registered_equivalent is not None else ""
            
            print(f"{state_type}{registered}{equivalent}")
            
            # 打印转换
            for (symbol, region), target_id in node.transitions.items():
                # 获取目标节点的真实ID（考虑等价关系）
                real_target_id = target_id
                target_node = self.nodes[target_id]
                if target_node.registered_equivalent is not None:
                    real_target_id = target_node.registered_equivalent
                
                print(f"  --({symbol}/{region})--> {real_target_id}")
    
    def visualize_as_graphviz(self, output_file="min_3rta"):
        """使用Graphviz将最小化3RTA自动机可视化为图片，只展示合并后的节点"""
        if not GRAPHVIZ_AVAILABLE:
            print("graphviz库不可用，无法生成可视化图像。")
            return None
        
        # 创建有向图
        dot = graphviz.Digraph('Min3RTA', filename=output_file, format='png', 
                              engine='dot', encoding='utf-8')
        dot.attr(rankdir='LR')  # 从左到右的布局
        
        # 找出实际需要保留的节点（注册表中的节点和无等价节点的节点）
        active_nodes = set()
        for node_id, node in self.nodes.items():
            if node_id in self.register or node.registered_equivalent is None:
                active_nodes.add(node_id)
        
        # 为状态创建节点
        for node_id in active_nodes:
            node = self.nodes[node_id]
            
            # 如果节点有等价节点但不在注册表中，跳过
            if node.registered_equivalent is not None and node_id not in self.register:
                continue
            
            # 节点标签
            label = f"q{node_id}"
            
            # 节点属性
            attrs = {
                'shape': 'circle',
                'style': 'filled',
                'fillcolor': 'white',
                'fontname': 'SimSun'  # 使用中文字体
            }
            
            # 特殊状态的样式
            if node_id == self.initial_node_id:
                attrs['penwidth'] = '2'  # 初始状态加粗轮廓
            
            if node.is_accepting:
                attrs['shape'] = 'doublecircle'  # 接受状态双圈
                attrs['fillcolor'] = '#e6ffcc'  # 淡绿色
            elif node.is_rejecting:
                attrs['fillcolor'] = '#ffcccc'  # 淡红色
            
            # 添加节点
            dot.node(str(node_id), label, **attrs)
        
        # 初始状态的指示箭头
        dot.node('start', label='', shape='none')
        dot.edge('start', str(self.initial_node_id), arrowhead='normal')
        
        # 添加转换边，这里仅考虑合并后的等价节点
        processed_edges = set()  # 避免重复添加边
        for node_id in active_nodes:
            node = self.nodes[node_id]
            
            # 如果有等价节点但不在注册表中，跳过
            if node.registered_equivalent is not None and node_id not in self.register:
                continue
            
            # 处理节点的所有转换
            for (symbol, region), target_id in node.transitions.items():
                # 获取目标节点的真实ID（考虑等价关系）
                real_target_id = target_id
                target_node = self.nodes[target_id]
                if target_node.registered_equivalent is not None:
                    real_target_id = target_node.registered_equivalent
                
                # 创建边标识，避免重复
                edge_key = (node_id, real_target_id, symbol, str(region))
                if edge_key in processed_edges:
                    continue
                
                # 边标签
                edge_label = f"{symbol}/{region}"
                
                # 添加边
                dot.edge(str(node_id), str(real_target_id), label=edge_label, fontname='SimSun')
                processed_edges.add(edge_key)
        
        # 保存图片
        try:
            dot.render(cleanup=True)  # 生成图像并清理dot文件
            print(f"\n已保存Min-3RTA图形到文件: {output_file}.png")
            
            # 显示绝对路径
            abs_path = os.path.abspath(f"{output_file}.png")
            print(f"绝对路径: {abs_path}")
            return abs_path
        except Exception as e:
            print(f"使用graphviz生成图片时出错: {e}")
            return None

def build_min_3rta(positive_samples, negative_samples):
    """构建并返回最小化的3RTA"""
    min_3rta = Min3RTA()
    min_3rta.build_from_samples(positive_samples, negative_samples)
    return min_3rta

def main():
    """主函数，演示Min-3RTA的使用"""
    from tAPTA import BuildTimedAPTA
    from drawFig import visualize_tapta
    
    # 示例正例集合
    S_positive = [
        [('a', 1)],
        [('a', 1.3), ('b', 5.2), ('b', 1)]
    ]
    
    # 示例负例集合
    S_negative = [
        [('a', 2.2), ('a', 1)],
        [('b', 1), ('a', 1.2)]
    ]
    
    # 构建原始TAPTA自动机
    print("开始构建原始TAPTA自动机...")
    tapta = BuildTimedAPTA(S_positive, S_negative)
    visualize_tapta(tapta, S_positive, S_negative, "original_tapta")
    
    # 构建最小化的3RTA
    print("\n开始构建最小化3RTA自动机...")
    min_3rta = build_min_3rta(S_positive, S_negative)
    min_3rta.print_automaton()
    
    # 可视化最小化3RTA
    print("\n开始可视化最小化3RTA自动机...")
    min_3rta.visualize_as_graphviz("min_3rta_automaton")
    
    print("\n最小化自动机构建完成！")

if __name__ == "__main__":
    main()
