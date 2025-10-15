#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
batch_generate.py
批量生成不同数量的轨迹
"""

import os
import sys
import argparse
from generate_traces import *

def batch_generate_traces(json_file: str, trace_counts: List[int], output_dir: str = None):
    """批量生成不同数量的轨迹"""
    
    # 读取JSON文件
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
    except FileNotFoundError:
        print(f"错误: 找不到文件 {json_file}")
        return
    except json.JSONDecodeError:
        print(f"错误: 无法解析JSON文件 {json_file}")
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
        print("=" * 60)
    except Exception as e:
        print(f"错误: 解析自动机失败 - {e}")
        return
    
    # 创建输出目录
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    
    base_name = os.path.splitext(os.path.basename(json_file))[0]
    
    # 为每个数量生成轨迹
    for count in trace_counts:
        print(f"\n正在生成 {count} 条轨迹...")
        
        # 设置随机种子确保可重现性
        random.seed(42 + count)
        
        # 生成轨迹
        positive_samples, negative_samples = generate_traces(automaton, count)
        
        print(f"生成完成: 正例 {len(positive_samples)} 条, 负例 {len(negative_samples)} 条")
        
        # 确定输出文件名
        if output_dir:
            output_file = os.path.join(output_dir, f"{base_name}_{count}_traces.py")
        else:
            output_file = f"{base_name}_{count}_traces.py"
        
        # 生成输出内容
        result = format_output(positive_samples, negative_samples)
        
        # 添加注释信息
        header = f'''#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
自动生成的轨迹文件
源自动机: {json_file}
自动机名称: {automaton.name}
轨迹总数: {len(positive_samples) + len(negative_samples)}
正例数量: {len(positive_samples)}
负例数量: {len(negative_samples)}
生成时间: {time.strftime("%Y-%m-%d %H:%M:%S")}
"""

'''
        
        # 写入文件
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(header + result)
        
        print(f"结果已保存到: {output_file}")

def main():
    parser = argparse.ArgumentParser(description='批量生成不同数量的轨迹')
    parser.add_argument('json_file', help='JSON自动机文件路径')
    parser.add_argument('--counts', '-c', nargs='+', type=int, 
                       default=[50, 100, 200, 250, 500],
                       help='生成的轨迹数量列表 (默认: 50 100 200 250 500)')
    parser.add_argument('--output-dir', '-o', type=str, 
                       help='输出目录 (可选)')
    
    args = parser.parse_args()
    
    print(f"将为 {args.json_file} 生成以下数量的轨迹: {args.counts}")
    
    batch_generate_traces(args.json_file, args.counts, args.output_dir)
    
    print(f"\n批量生成完成!")

if __name__ == "__main__":
    import time
    main() 