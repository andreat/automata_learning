#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
DRTA.py
确定性实时自动机(Deterministic Real-Time Automaton)的实现
包含数据结构定义和相关功能函数
"""

import os
import copy
import xml.etree.ElementTree as ET
import xml.dom.minidom as minidom
from datetime import datetime
from typing import Dict, List, Set, Tuple, Optional, Union, Any

# 导入可视化相关模块
try:
    import graphviz
    GRAPHVIZ_AVAILABLE = True
except ImportError:
    GRAPHVIZ_AVAILABLE = False
    print("注意: graphviz库未安装或无法导入。")
    print("如需使用graphviz，请运行: pip install graphviz")
    print("并确保系统中安装了Graphviz软件: https://graphviz.org/download/")

# 导入networkx
try:
    import networkx as nx
    NETWORKX_AVAILABLE = True
except ImportError:
    NETWORKX_AVAILABLE = False
    print("注意: networkx库未安装或无法导入。")
    print("如需使用networkx，请运行: pip install networkx")

# 设置Graphviz可执行文件路径
GRAPHVIZ_DOT_PATH = "C:/Program Files/Graphviz/bin/dot.exe"
if os.path.exists(GRAPHVIZ_DOT_PATH) and GRAPHVIZ_AVAILABLE:
    # 如果存在，设置环境变量
    os.environ["PATH"] += os.pathsep + os.path.dirname(GRAPHVIZ_DOT_PATH)
    # 设置graphviz库的dot命令路径
    graphviz.backend.dot_command = GRAPHVIZ_DOT_PATH
    print(f"Graphviz路径已设置: {GRAPHVIZ_DOT_PATH}")
    print("已配置graphviz库使用系统安装的Graphviz")

class TimeRegion:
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
    
    def overlaps(self, other):
        """检查两个区域是否有重叠"""
        # 检查两个区域是否有重叠（一个区域的下界小于等于另一个区域的上界）
        has_overlap = (
            (self.lower <= other.upper and self.upper >= other.lower) or
            (other.lower <= self.upper and other.upper >= self.lower)
        )
        
        # 检查是否有相邻但不重叠的情况
        if not has_overlap:
            # 两个区间相邻的情况
            is_adjacent = (
                (self.upper == other.lower and (self.upper_inclusive or other.lower_inclusive)) or
                (other.upper == self.lower and (other.upper_inclusive or self.lower_inclusive))
            )
            return is_adjacent
        
        return has_overlap
    
    def __str__(self):
        # 字符串表示，根据包含关系显示为[x,y]、(x,y)、[x,y)或(x,y]
        left = '[' if self.lower_inclusive else '('
        right = ']' if self.upper_inclusive else ')'
        # 如果上界是无穷大，使用∞符号
        upper_str = str(self.upper) if self.upper != float('inf') else '∞'
        return f"{left}{self.lower}, {upper_str}{right}"
    
    def __eq__(self, other):
        # 判断两个区域是否相等
        if not isinstance(other, TimeRegion):
            return False
        # 比较所有属性是否完全相同
        return (self.lower == other.lower and 
                self.upper == other.upper and 
                self.lower_inclusive == other.lower_inclusive and 
                self.upper_inclusive == other.upper_inclusive)
    
    def __hash__(self):
        # 生成哈希值，用于作为字典键或集合元素
        return hash((self.lower, self.upper, self.lower_inclusive, self.upper_inclusive))

class DRTA:
    """
    确定性实时自动机(Deterministic Real-Time Automaton)
    """
    def __init__(self):
        # 使用networkx的MultiDiGraph作为基础数据结构
        if not NETWORKX_AVAILABLE:
            raise ImportError("需要安装networkx库才能创建DRTA")
        
        self.graph = nx.MultiDiGraph()
        self.root = None  # 初始状态
        self.accepting_states = set()  # 接受状态集合
        self.rejecting_states = set()  # 拒绝状态集合
        self.alphabet = {}  # 字母表映射: symbol -> id
        self.next_symbol_id = 0  # 下一个可用的符号ID
        self.next_state_id = 0  # 下一个可用的状态ID
    
    def add_state(self, is_accepting=False, is_rejecting=False, is_initial=False):
        """添加新状态并返回其ID"""
        state_id = self.next_state_id
        self.next_state_id += 1
        
        # 添加节点，初始化属性
        self.graph.add_node(state_id, 
                           sources=[], 
                           regions=[], 
                           from_states=[])
        
        # 设置状态类型
        if is_accepting:
            self.accepting_states.add(state_id)
        if is_rejecting:
            self.rejecting_states.add(state_id)
        if is_initial or self.root is None:
            self.root = state_id
        
        return state_id
    
    def get_symbol_id(self, symbol):
        """获取符号的ID，如果不存在则添加"""
        if symbol not in self.alphabet:
            self.alphabet[symbol] = self.next_symbol_id
            self.next_symbol_id += 1
        return self.alphabet[symbol]
    
    def add_transition(self, source_id, target_id, symbol, time_region):
        """
        添加一个转换
        
        参数:
        source_id: 源状态ID
        target_id: 目标状态ID
        symbol: 转换符号
        time_region: TimeRegion对象，表示时间约束
        """
        # 确保状态存在
        if source_id not in self.graph:
            raise ValueError(f"源状态ID {source_id} 不存在")
        if target_id not in self.graph:
            raise ValueError(f"目标状态ID {target_id} 不存在")
        
        # 获取符号ID
        symbol_id = self.get_symbol_id(symbol)
        
        # 检查是否已存在相同的转换
        if self.graph.has_edge(source_id, target_id):
            for edge_key, edge_data in self.graph.get_edge_data(source_id, target_id).items():
                if edge_data.get('symbol_id') == symbol_id and edge_data.get('region') == str(time_region):
                    # 已存在相同的转换，不重复添加
                    return edge_key
        
        # 添加新的转换
        key = self.graph.add_edge(source_id, target_id)
        self.graph.edges[source_id, target_id, key].update({
            'symbol': symbol,
            'symbol_id': symbol_id,
            'region': str(time_region),
            'region_obj': time_region
        })
        
        # 更新目标状态的源信息
        self.graph.nodes[target_id]['sources'].append(symbol)
        self.graph.nodes[target_id]['regions'].append(str(time_region))
        self.graph.nodes[target_id]['from_states'].append(source_id)
        
        return key

    def remove_transition(self, source_id, target_id, key=None):
        """
        移除一个转换
        
        参数:
        source_id: 源状态ID
        target_id: 目标状态ID
        key: 可选的边键，如果未提供则移除所有从source到target的转换
        """
        if key is not None:
            # 移除特定的转换
            if self.graph.has_edge(source_id, target_id, key):
                self.graph.remove_edge(source_id, target_id, key)
        else:
            # 移除所有从source到target的转换
            self.graph.remove_edges_from([(source_id, target_id, k) for k in self.graph[source_id][target_id]])
    
    def remove_state(self, state_id):
        """
        移除一个状态及其所有转换
        
        参数:
        state_id: 要移除的状态ID
        """
        if state_id not in self.graph:
            return
        
        # 移除状态
        self.graph.remove_node(state_id)
        
        # 更新接受/拒绝状态集合
        if state_id in self.accepting_states:
            self.accepting_states.remove(state_id)
        if state_id in self.rejecting_states:
            self.rejecting_states.remove(state_id)
        
        # 如果移除的是初始状态，将初始状态设置为None
        if state_id == self.root:
            if len(self.graph) > 0:
                self.root = list(self.graph.nodes)[0]  # 设置任意一个节点为新的初始状态
            else:
                self.root = None
    
    def set_state_accepting(self, state_id, is_accepting=True):
        """设置状态为接受状态"""
        if state_id not in self.graph:
            raise ValueError(f"状态ID {state_id} 不存在")
        
        if is_accepting:
            self.accepting_states.add(state_id)
            # 确保不同时是拒绝状态
            if state_id in self.rejecting_states:
                self.rejecting_states.remove(state_id)
        else:
            if state_id in self.accepting_states:
                self.accepting_states.remove(state_id)
    
    def set_state_rejecting(self, state_id, is_rejecting=True):
        """设置状态为拒绝状态"""
        if state_id not in self.graph:
            raise ValueError(f"状态ID {state_id} 不存在")
        
        if is_rejecting:
            self.rejecting_states.add(state_id)
            # 确保不同时是接受状态
            if state_id in self.accepting_states:
                self.accepting_states.remove(state_id)
        else:
            if state_id in self.rejecting_states:
                self.rejecting_states.remove(state_id)
    
    def set_initial_state(self, state_id):
        """设置初始状态"""
        if state_id not in self.graph:
            raise ValueError(f"状态ID {state_id} 不存在")
        self.root = state_id
    
    def print_automaton(self):
        """打印自动机结构"""
        print("确定性实时自动机(DRTA):")
        print(f"状态数量: {len(self.graph.nodes)}")
        print(f"接受状态数量: {len(self.accepting_states)}")
        print(f"拒绝状态数量: {len(self.rejecting_states)}")
        print(f"字母表: {self.alphabet}")
        
        # 打印所有状态
        print("\n状态:")
        for state_id in self.graph.nodes:
            state_type = []
            if state_id == self.root:
                state_type.append("初始状态")
            if state_id in self.accepting_states:
                state_type.append("接受状态")
            if state_id in self.rejecting_states:
                state_type.append("拒绝状态")
            
            state_type_str = " (".join(state_type) + ")" if state_type else ""
            print(f"  状态 {state_id}{state_type_str}")
        
        # 打印所有转换
        print("\n转换:")
        # 遍历所有节点对之间的边
        for source in self.graph.nodes:
            for target in self.graph.successors(source):
                # 获取source到target的所有边
                edge_data_dict = self.graph.get_edge_data(source, target)
                for key, data in edge_data_dict.items():
                    symbol = data.get('symbol', '?')
                    region = data.get('region', '?')
                    print(f"  {source} --({symbol}/{region})--> {target}")
    
    def visualize_as_graphviz(self, output_file="drta_automaton"):
        """
        使用Graphviz将DRTA自动机可视化为图片
        
        参数:
        output_file: 输出文件名（不含扩展名）
        
        返回:
        生成的图片文件路径
        """
        if not GRAPHVIZ_AVAILABLE:
            print("graphviz库不可用，无法生成可视化图像。")
            return None
        
        # 创建有向图
        dot = graphviz.Digraph('DRTA', filename=output_file, format='png', 
                              engine='dot', encoding='utf-8')
        dot.attr(rankdir='LR')  # 从左到右的布局
        
        # 为状态创建节点
        for state_id in self.graph.nodes:
            # 节点标签
            label = f"q{state_id}"
            
            # 节点属性
            attrs = {
                'shape': 'circle',
                'style': 'filled',
                'fillcolor': 'white',
                'fontname': 'SimSun'  # 使用中文字体
            }
            
            # 特殊状态的样式
            if state_id == self.root:
                attrs['penwidth'] = '2'  # 初始状态加粗轮廓
            
            if state_id in self.accepting_states:
                attrs['shape'] = 'doublecircle'  # 接受状态双圈
                attrs['fillcolor'] = '#e6ffcc'  # 淡绿色
            elif state_id in self.rejecting_states:
                attrs['fillcolor'] = '#ffcccc'  # 淡红色
            
            # 添加节点
            dot.node(str(state_id), label, **attrs)
        
        # 初始状态的指示箭头
        if self.root is not None:
            dot.node('start', label='', shape='none')
            dot.edge('start', str(self.root), arrowhead='normal')
        
        # 添加转换边
        processed_edges = set()  # 避免重复添加边
        
        # 遍历所有节点对之间的边
        for source in self.graph.nodes:
            for target in self.graph.successors(source):
                # 获取source到target的所有边
                edge_data_dict = self.graph.get_edge_data(source, target)
                for key, data in edge_data_dict.items():
                    symbol = data.get('symbol', '?')
                    region = data.get('region', '?')
                    
                    # 创建边标识，避免重复
                    edge_key = (source, target, symbol, region)
                    if edge_key in processed_edges:
                        continue
                    
                    # 边标签
                    edge_label = f"{symbol}/{region}"
                    
                    # 添加边
                    dot.edge(str(source), str(target), label=edge_label, fontname='SimSun')
                    processed_edges.add(edge_key)
        
        # 保存图片
        try:
            dot.render(cleanup=True)  # 生成图像并清理dot文件
            print(f"\n已保存DRTA图形到文件: {output_file}.png")
            
            # 显示绝对路径
            abs_path = os.path.abspath(f"{output_file}.png")
            print(f"绝对路径: {abs_path}")
            return abs_path
        except Exception as e:
            print(f"使用graphviz生成图片时出错: {e}")
            return None
    
    def export_to_uppaal(self, filename="drta_model.xml"):
        """
        将DRTA结构导出为UPPAAL XML格式
        
        参数:
        filename: 输出的XML文件名
        
        返回:
        生成的XML文件路径
        """
        # 创建UPPAAL XML根元素
        root = ET.Element("nta")
        
        # 添加声明部分
        declaration = ET.SubElement(root, "declaration")
        declaration.text = "// 时钟声明\nclock x;\n\n// 常量声明"
        
        # 创建模板元素
        template = ET.SubElement(root, "template")
        
        # 添加模板名称
        name = ET.SubElement(template, "name")
        name.text = "DRTA_Model"
        
        # 添加局部声明
        local_declaration = ET.SubElement(template, "declaration")
        local_declaration.text = "// 局部变量声明"
        
        # 添加所有位置(节点)
        for state_id in self.graph.nodes:
            location = ET.SubElement(template, "location")
            location.set("id", f"id{state_id}")
            
            # 添加名称标签
            name_label = ET.SubElement(location, "name")
            name_label.text = f"q{state_id}"
            
            # 设置位置坐标 (简单布局)
            coordinate_x = (state_id % 5) * 150 + 100
            coordinate_y = (state_id // 5) * 150 + 100
            name_label.set("x", str(coordinate_x))
            name_label.set("y", str(coordinate_y - 30))
            
            # 设置位置属性
            if state_id in self.accepting_states:
                # 接受状态使用提交位置
                ET.SubElement(location, "committed")
            
            # 设置不变式 (如果有时间约束)
            if state_id in self.rejecting_states:
                # 拒绝状态使用紧急位置
                ET.SubElement(location, "urgent")
        
        # 添加初始位置
        if self.root is not None:
            init = ET.SubElement(template, "init")
            init.set("ref", f"id{self.root}")
        
        # 添加所有转换(边)
        # 遍历所有节点对之间的边
        for source in self.graph.nodes:
            for target in self.graph.successors(source):
                # 获取source到target的所有边
                edge_data_dict = self.graph.get_edge_data(source, target)
                for key, data in edge_data_dict.items():
                    symbol = data.get('symbol', '?')
                    region_str = data.get('region', '(0, inf)')
                    
                    # 创建转换元素
                    transition = ET.SubElement(template, "transition")
                    
                    # 设置源和目标
                    source_elem = ET.SubElement(transition, "source")
                    source_elem.set("ref", f"id{source}")
                    
                    target_elem = ET.SubElement(transition, "target")
                    target_elem.set("ref", f"id{target}")
                    
                    # 设置标签 (同步、选择、保护、更新)
                    # 解析区域字符串，提取时间约束
                    region_text = region_str.replace("[", "").replace("]", "").replace("(", "").replace(")", "").replace(" ", "")
                    if ',' in region_text:
                        lower, upper = region_text.split(',')
                        if upper == "∞" or upper == "inf":
                            guard_text = f"x >= {lower}"
                        else:
                            if '[' in region_str:  # 闭区间下界
                                lower_op = ">="
                            else:  # 开区间下界
                                lower_op = ">"
                            
                            if ']' in region_str:  # 闭区间上界
                                upper_op = "<="
                            else:  # 开区间上界
                                upper_op = "<"
                            
                            guard_text = f"x {lower_op} {lower} && x {upper_op} {upper}"
                    else:
                        # 单点区间
                        guard_text = f"x == {region_text}"
                    
                    # 添加保护条件
                    guard = ET.SubElement(transition, "guard")
                    guard.text = guard_text
                    guard.set("x", str((source % 5) * 150 + 50))
                    guard.set("y", str((source // 5) * 150 + 50))
                    
                    # 添加同步标签
                    sync = ET.SubElement(transition, "synchronisation")
                    sync.text = f"{symbol}!"
                    sync.set("x", str((source % 5) * 150 + 50))
                    sync.set("y", str((source // 5) * 150 + 70))
                    
                    # 添加更新标签 (重置时钟)
                    update = ET.SubElement(transition, "assignment")
                    update.text = "x = 0"
                    update.set("x", str((source % 5) * 150 + 50))
                    update.set("y", str((source // 5) * 150 + 90))
                    
                    # 添加注释
                    nail = ET.SubElement(transition, "nail")
                    mid_x = ((source % 5) + (target % 5)) * 75 + 100
                    mid_y = ((source // 5) + (target // 5)) * 75 + 100
                    nail.set("x", str(mid_x))
                    nail.set("y", str(mid_y))
        
        # 添加系统声明
        system = ET.SubElement(root, "system")
        system.text = "// 进程实例化\nsystem DRTA_Model;"
        
        # 添加查询
        queries = ET.SubElement(root, "queries")
        query = ET.SubElement(queries, "query")
        formula = ET.SubElement(query, "formula")
        formula.text = "E<> true"  # 示例查询
        comment = ET.SubElement(query, "comment")
        comment.text = "验证模型的可达性"
        
        # 美化XML并写入文件
        xml_str = ET.tostring(root, encoding='utf-8')
        dom = minidom.parseString(xml_str)
        pretty_xml = dom.toprettyxml(indent="  ")
        
        with open(filename, "w", encoding="utf-8") as f:
            f.write(pretty_xml)
        
        print(f"\n已生成UPPAAL模型文件: {filename}")
        abs_path = os.path.abspath(filename)
        print(f"绝对路径: {abs_path}")
        
        return abs_path

def accepts(drta, word):
    """
    检查DRTA是否接受一个时间字(timed word)
    
    参数:
    drta: DRTA对象
    word: 时间字，格式为[(symbol1, time1), (symbol2, time2), ...]
    
    返回:
    布尔值，表示是否接受
    """
    if not word:
        # 空词的情况，检查初始状态是否是接受状态
        return drta.root in drta.accepting_states
    
    current_state = drta.root
    
    for symbol, time in word:
        # 查找匹配的转换
        found_transition = False
        
        # 检查从当前状态出发的所有边
        for target in drta.graph.successors(current_state):
            # 获取从current_state到target的所有边
            edge_data_dict = drta.graph.get_edge_data(current_state, target)
            for key, data in edge_data_dict.items():
                if data.get('symbol') == symbol:
                    region_obj = data.get('region_obj')
                    if region_obj and region_obj.contains(time):
                        current_state = target
                        found_transition = True
                        break
            if found_transition:
                break
        
        if not found_transition:
            # 没有找到匹配的转换，拒绝
            return False
    
    # 检查最终状态是否是接受状态
    return current_state in drta.accepting_states

def main():
    """示例代码，展示DRTA的使用"""
    # 创建一个DRTA对象
    drta = DRTA()
    
    # 添加状态
    q0 = drta.add_state(is_initial=True)
    q1 = drta.add_state()
    q2 = drta.add_state(is_accepting=True)
    q3 = drta.add_state()
    q4 = drta.add_state(is_rejecting=True)
    
    # 添加转换
    drta.add_transition(q0, q1, 'a', TimeRegion(1, 2, False, False))  # (1,2)
    drta.add_transition(q0, q3, 'b', TimeRegion(1, 1, True, True))    # [1,1]
    drta.add_transition(q1, q2, 'a', TimeRegion(2, 3, False, False))  # (2,3)
    drta.add_transition(q3, q4, 'a', TimeRegion(3, float('inf'), False, False))  # (3,∞)
    
    # 打印自动机结构
    drta.print_automaton()
    
    # 可视化自动机
    drta.visualize_as_graphviz("drta_example")
    
    # 导出为UPPAAL格式
    drta.export_to_uppaal("drta_example.xml")
    
    # 测试接受/拒绝样例
    test_words = [
        [('a', 1.5), ('a', 2.5)],  # 应该接受
        [('b', 1), ('a', 3.5)],    # 应该拒绝
        [('a', 0.5)]               # 应该拒绝(无匹配转换)
    ]
    
    print("\n接受/拒绝测试:")
    for word in test_words:
        result = "接受" if accepts(drta, word) else "拒绝"
        print(f"  {word}: {result}")

if __name__ == "__main__":
    main()
