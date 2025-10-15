#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
generate_traces.py
解析JSON自动机文件并生成符合该自动机的正负例轨迹
"""

import json
import random
import re
import argparse
import csv
from typing import List, Tuple, Dict, Any, Optional
from collections import deque

class TimeInterval:
    """时间区间类"""
    def __init__(self, interval_str: str):
        self.interval_str = interval_str
        self.parse_interval(interval_str)
    
    def parse_interval(self, interval_str: str):
        """解析时间区间字符串"""
        # 移除空格
        interval_str = interval_str.replace(" ", "")
        
        # 解析左括号
        if interval_str.startswith('['):
            self.left_closed = True
            left_bracket = '['
        elif interval_str.startswith('('):
            self.left_closed = False
            left_bracket = '('
        else:
            raise ValueError(f"Invalid interval format: {interval_str}")
        
        # 解析右括号
        if interval_str.endswith(']'):
            self.right_closed = True
            right_bracket = ']'
        elif interval_str.endswith(')'):
            self.right_closed = False
            right_bracket = ')'
        else:
            raise ValueError(f"Invalid interval format: {interval_str}")
        
        # 提取区间内容
        inner = interval_str[1:-1]
        parts = inner.split(',')
        if len(parts) != 2:
            raise ValueError(f"Invalid interval format: {interval_str}")
        
        # 解析左边界
        left_str = parts[0].strip()
        if left_str == '-∞' or left_str == '-inf':
            self.left = float('-inf')
        else:
            self.left = float(left_str)
        
        # 解析右边界
        right_str = parts[1].strip()
        if right_str == '∞' or right_str == 'inf' or right_str == '+' or right_str == '+)'.replace(')', ''):
            self.right = float('inf')
        else:
            self.right = float(right_str)
    
    def contains(self, value: float) -> bool:
        """检查值是否在区间内"""
        if self.left_closed:
            left_ok = value >= self.left
        else:
            left_ok = value > self.left
        
        if self.right_closed:
            right_ok = value <= self.right
        else:
            right_ok = value < self.right
        
        return left_ok and right_ok
    
    def get_random_value(self) -> float:
        """在区间内生成随机值"""
        if self.left == float('-inf') and self.right == float('inf'):
            return random.uniform(0, 100)  # 默认范围
        elif self.left == float('-inf'):
            return random.uniform(0, self.right - (0.1 if not self.right_closed else 0))
        elif self.right == float('inf'):
            return random.uniform(self.left + (0.1 if not self.left_closed else 0), self.left + 100)
        else:
            # 有限区间
            min_val = self.left + (0.1 if not self.left_closed else 0)
            max_val = self.right - (0.1 if not self.right_closed else 0)
            if min_val >= max_val:
                # 如果是点区间
                if self.left == self.right and self.left_closed and self.right_closed:
                    return self.left
                else:
                    raise ValueError(f"Invalid interval for random generation: {self.interval_str}")
            return random.uniform(min_val, max_val)

class Automaton:
    """自动机类"""
    def __init__(self, json_data: Dict[str, Any]):
        self.name = json_data['name']
        self.states = json_data['s']
        self.alphabet = json_data['sigma']
        self.initial_state = json_data['init']
        self.accepting_states = set(json_data['accept'])
        self.rejecting_states = set(self.states) - self.accepting_states
        
        # 解析转移关系
        self.transitions = {}
        for trans_id, trans_data in json_data['tran'].items():
            source, symbol, interval_str, target = trans_data
            interval = TimeInterval(interval_str)
            
            if source not in self.transitions:
                self.transitions[source] = {}
            if symbol not in self.transitions[source]:
                self.transitions[source][symbol] = []
            
            self.transitions[source][symbol].append((interval, target))
    
    def get_possible_transitions(self, state: str, symbol: str, timestamp: float) -> List[str]:
        """获取在给定时间戳下可能的转移目标"""
        if state not in self.transitions or symbol not in self.transitions[state]:
            return []
        
        possible_targets = []
        for interval, target in self.transitions[state][symbol]:
            if interval.contains(timestamp):
                possible_targets.append(target)
        
        return possible_targets
    
    def get_random_transition(self, state: str) -> Optional[Tuple[str, float, str]]:
        """从当前状态随机选择一个转移"""
        if state not in self.transitions:
            return None
        
        # 随机选择符号
        available_symbols = list(self.transitions[state].keys())
        if not available_symbols:
            return None
        
        symbol = random.choice(available_symbols)
        
        # 随机选择该符号下的一个转移
        available_transitions = self.transitions[state][symbol]
        interval, target = random.choice(available_transitions)
        
        # 在时间区间内生成随机时间戳
        try:
            timestamp = interval.get_random_value()
            return symbol, timestamp, target
        except ValueError:
            return None

    def find_path_to_rejecting_state(self, max_depth: int = 10) -> Optional[List[Tuple[str, str]]]:
        """使用BFS查找从初始状态到任一拒绝状态的路径"""
        if not self.rejecting_states:
            return None
            
        queue = deque([(self.initial_state, [])])
        visited = set()
        
        for _ in range(max_depth * len(self.states)):  # 限制搜索次数
            if not queue:
                break
                
            current_state, path = queue.popleft()
            
            if current_state in visited:
                continue
            visited.add(current_state)
            
            # 如果到达拒绝状态，返回路径
            if current_state in self.rejecting_states:
                return path
            
            # 如果路径长度已达上限，跳过
            if len(path) >= max_depth:
                continue
            
            # 探索所有可能的转移
            if current_state in self.transitions:
                for symbol in self.transitions[current_state]:
                    for interval, target in self.transitions[current_state][symbol]:
                        new_path = path + [(symbol, target)]
                        queue.append((target, new_path))
        
        return None

    def get_all_transitions_to_rejecting(self) -> List[Tuple[str, str, str]]:
        """获取所有指向拒绝状态的转移 (source, symbol, target)"""
        rejecting_transitions = []
        
        for source_state in self.transitions:
            for symbol in self.transitions[source_state]:
                for interval, target in self.transitions[source_state][symbol]:
                    if target in self.rejecting_states:
                        rejecting_transitions.append((source_state, symbol, target))
        
        return rejecting_transitions

def generate_trace(automaton: Automaton, target_type: str, max_length: int = 20) -> List[Tuple[str, float]]:
    """生成一条轨迹"""
    trace = []
    current_state = automaton.initial_state
    min_steps = random.randint(1, 5)  # 至少执行1-5步
    
    for step in range(max_length):
        # 在前几步强制继续，之后才检查是否到达目标状态类型
        if step >= min_steps:
            if target_type == "accepting" and current_state in automaton.accepting_states:
                break
            elif target_type == "rejecting" and current_state in automaton.rejecting_states:
                break
        
        # 尝试进行转移
        transition = automaton.get_random_transition(current_state)
        if transition is None:
            break
        
        symbol, timestamp, next_state = transition
        trace.append((symbol, timestamp))
        current_state = next_state
    
    # 检查最终状态是否符合要求
    if target_type == "accepting" and current_state in automaton.accepting_states:
        return trace
    elif target_type == "rejecting" and current_state in automaton.rejecting_states:
        return trace
    else:
        return None

def generate_guided_rejecting_trace(automaton: Automaton, max_length: int = 20) -> Optional[List[Tuple[str, float]]]:
    """使用引导策略生成拒绝轨迹"""
    # 策略1：找到一条到拒绝状态的路径
    path = automaton.find_path_to_rejecting_state(max_depth=max_length)
    if path:
        trace = []
        current_state = automaton.initial_state
        
        for symbol, target_state in path:
            # 在当前状态下找到通过指定符号到目标状态的转移
            if (current_state in automaton.transitions and 
                symbol in automaton.transitions[current_state]):
                
                # 找到正确的转移
                for interval, trans_target in automaton.transitions[current_state][symbol]:
                    if trans_target == target_state:
                        try:
                            timestamp = interval.get_random_value()
                            trace.append((symbol, timestamp))
                            current_state = target_state
                            break
                        except ValueError:
                            continue
                else:
                    # 如果没找到有效转移，回退到随机策略
                    return None
            else:
                return None
        
        return trace
    
    # 策略2：偏向拒绝状态的随机游走
    trace = []
    current_state = automaton.initial_state
    
    for step in range(max_length):
        if current_state in automaton.rejecting_states:
            break
            
        if current_state not in automaton.transitions:
            break
            
        # 优先选择指向拒绝状态的转移
        rejecting_transitions = []
        other_transitions = []
        
        for symbol in automaton.transitions[current_state]:
            for interval, target in automaton.transitions[current_state][symbol]:
                if target in automaton.rejecting_states:
                    rejecting_transitions.append((symbol, interval, target))
                else:
                    other_transitions.append((symbol, interval, target))
        
        # 70%概率选择指向拒绝状态的转移（如果存在）
        if rejecting_transitions and random.random() < 0.7:
            symbol, interval, target = random.choice(rejecting_transitions)
        elif other_transitions:
            symbol, interval, target = random.choice(other_transitions)
        else:
            break
            
        try:
            timestamp = interval.get_random_value()
            trace.append((symbol, timestamp))
            current_state = target
        except ValueError:
            break
    
    # 检查是否成功到达拒绝状态
    if current_state in automaton.rejecting_states:
        return trace
    else:
        return None

def generate_traces(automaton: Automaton, num_traces: int) -> Tuple[List[List[Tuple[str, float]]], List[List[Tuple[str, float]]]]:
    """生成指定数量的正负例轨迹"""
    positive_samples = []
    negative_samples = []
    
    num_positive = num_traces // 2
    num_negative = num_traces - num_positive
    
    print(f"自动机信息:")
    print(f"  状态总数: {len(automaton.states)}")
    print(f"  接受状态: {automaton.accepting_states}")
    print(f"  拒绝状态: {automaton.rejecting_states}")
    print(f"  初始状态: {automaton.initial_state}")
    
    # 检查拒绝状态可达性
    if not automaton.rejecting_states:
        print("警告: 没有拒绝状态，无法生成负例")
    else:
        path_to_rejecting = automaton.find_path_to_rejecting_state()
        if path_to_rejecting:
            print(f"  发现到拒绝状态的路径: {path_to_rejecting}")
        else:
            print("  警告: 从初始状态无法到达任何拒绝状态")
    
    # 生成正例
    print(f"\n生成 {num_positive} 条正例轨迹...")
    attempts = 0
    max_attempts = num_positive * 20  # 增加尝试次数
    
    while len(positive_samples) < num_positive and attempts < max_attempts:
        trace = generate_trace(automaton, "accepting", max_length=random.randint(3, 15))
        if trace is not None and len(trace) > 0:
            positive_samples.append(trace)
        attempts += 1
    
    print(f"  成功生成 {len(positive_samples)} 条正例轨迹")
    
    # 生成负例 - 使用改进的策略
    print(f"\n生成 {num_negative} 条负例轨迹...")
    attempts = 0
    max_attempts = num_negative * 50  # 大幅增加尝试次数
    guided_attempts = 0
    random_attempts = 0
    
    while len(negative_samples) < num_negative and attempts < max_attempts:
        # 前50%尝试使用引导策略，后50%使用随机策略
        if attempts < max_attempts // 2:
            trace = generate_guided_rejecting_trace(automaton, max_length=random.randint(3, 15))
            guided_attempts += 1
        else:
            trace = generate_trace(automaton, "rejecting", max_length=random.randint(3, 15))
            random_attempts += 1
            
        if trace is not None and len(trace) > 0:
            negative_samples.append(trace)
        attempts += 1
    
    print(f"  成功生成 {len(negative_samples)} 条负例轨迹")
    print(f"  引导策略尝试: {guided_attempts}, 随机策略尝试: {random_attempts}")
    
    if len(negative_samples) == 0:
        print("  警告: 未能生成任何负例，可能原因:")
        print("    1. 拒绝状态不可达")
        print("    2. 到拒绝状态的路径过于复杂")
        print("    3. 时间约束过于严格")
    
    return positive_samples, negative_samples

def format_csv_output(positive_samples: List[List[Tuple[str, float]]], 
                     negative_samples: List[List[Tuple[str, float]]],
                     automaton: Automaton,
                     output_file: str) -> str:
    """格式化CSV输出"""
    # 创建符号到数字的映射
    symbol_to_num = {symbol: i for i, symbol in enumerate(automaton.alphabet)}
    
    csv_rows = []
    trace_counter = 1
    
    # 处理正例轨迹
    for trace in positive_samples:
        trace_id = f"trace{trace_counter:03d}"
        for symbol, timestamp in trace:
            symbol_num = symbol_to_num[symbol]
            csv_rows.append([trace_id, symbol_num, f"{timestamp:.1f}", 1])
        trace_counter += 1
    
    # 处理负例轨迹
    for trace in negative_samples:
        trace_id = f"trace{trace_counter:03d}"
        for symbol, timestamp in trace:
            symbol_num = symbol_to_num[symbol]
            csv_rows.append([trace_id, symbol_num, f"{timestamp:.1f}", 0])
        trace_counter += 1
    
    # 写入CSV文件
    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        # 写入表头
        writer.writerow(['id', 'symb', 'attr/f:duration', 'label'])
        # 写入数据
        writer.writerows(csv_rows)
    
    print(f"CSV结果已保存到: {output_file}")
    return f"CSV文件包含 {len(csv_rows)} 行数据"

def format_output(positive_samples: List[List[Tuple[str, float]]], 
                 negative_samples: List[List[Tuple[str, float]]],
                 output_file: str = None,
                 csv_output_file: str = None,
                 automaton: Automaton = None) -> str:
    """格式化输出"""
    output_lines = []
    
    # 格式化正例
    output_lines.append("positive_samples = [")
    for i, trace in enumerate(positive_samples):
        trace_str = "[" + ", ".join([f"('{symbol}', {timestamp:.1f})" for symbol, timestamp in trace]) + "]"
        if i < len(positive_samples) - 1:
            output_lines.append(f"    {trace_str},")
        else:
            output_lines.append(f"    {trace_str}")
    output_lines.append("]")
    output_lines.append("")
    
    # 格式化负例
    output_lines.append("negative_samples = [")
    for i, trace in enumerate(negative_samples):
        trace_str = "[" + ", ".join([f"('{symbol}', {timestamp:.1f})" for symbol, timestamp in trace]) + "]"
        if i < len(negative_samples) - 1:
            output_lines.append(f"    {trace_str},")
        else:
            output_lines.append(f"    {trace_str}")
    output_lines.append("]")
    
    result = "\n".join(output_lines)
    
    # 如果指定了Python输出文件，写入文件
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(result)
        print(f"Python格式结果已保存到: {output_file}")
    
    # 如果指定了CSV输出文件，生成CSV
    if csv_output_file and automaton:
        format_csv_output(positive_samples, negative_samples, automaton, csv_output_file)
    
    return result

def main():
    parser = argparse.ArgumentParser(description='从JSON自动机文件生成轨迹')
    parser.add_argument('json_file', help='JSON自动机文件路径')
    parser.add_argument('--num-traces', '-n', type=int, default=100, 
                       help='生成的轨迹总数 (默认: 100)')
    parser.add_argument('--output', '-o', type=str, 
                       help='Python格式输出文件路径 (可选)')
    parser.add_argument('--csv-output', '-c', type=str,
                       help='CSV格式输出文件路径 (可选)')
    parser.add_argument('--seed', type=int, default=None,
                       help='随机种子 (默认: 每次运行都不同)')
    
    args = parser.parse_args()
    
    # 设置随机种子（仅当用户指定时）
    if args.seed is not None:
        random.seed(args.seed)
        print(f"使用固定随机种子: {args.seed}")
    else:
        print("使用随机种子，每次运行结果都不同")
    
    # 读取JSON文件
    try:
        with open(args.json_file, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
    except FileNotFoundError:
        print(f"错误: 找不到文件 {args.json_file}")
        return
    except json.JSONDecodeError:
        print(f"错误: 无法解析JSON文件 {args.json_file}")
        return
    
    # 创建自动机
    try:
        automaton = Automaton(json_data)
        print(f"成功加载自动机: {automaton.name}")
        print(f"状态: {automaton.states}")
        print(f"字母表: {automaton.alphabet}")
        print(f"初始状态: {automaton.initial_state}")
        print(f"接受状态: {list(automaton.accepting_states)}")
        print(f"拒绝状态: {list(automaton.rejecting_states)}")
        print()
    except Exception as e:
        print(f"错误: 解析自动机失败 - {e}")
        return
    
    # 生成轨迹
    positive_samples, negative_samples = generate_traces(automaton, args.num_traces)
    
    print(f"\n生成完成:")
    print(f"正例数量: {len(positive_samples)}")
    print(f"负例数量: {len(negative_samples)}")
    print(f"总数量: {len(positive_samples) + len(negative_samples)}")
    
    # 格式化并输出结果
    result = format_output(positive_samples, negative_samples, args.output, args.csv_output, automaton)
    
    if not args.output and not args.csv_output:
        print("\n生成的轨迹:")
        print("=" * 50)
        print(result)

if __name__ == "__main__":
    main() 