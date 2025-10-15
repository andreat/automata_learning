#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据格式转换脚本
将advanced_test.dat格式转换为test_encoding.py中使用的格式

输入格式：
- 第一行：总样本数 符号数量
- 每行：标签(0/1) 事件数量 符号:时间戳 ...

输出格式：
- positive_samples = [[('symbol', timestamp), ...], ...]
- negative_samples = [[('symbol', timestamp), ...], ...]
"""

import sys
import argparse
from typing import List, Tuple, Dict

def parse_data_file(filename: str, symbol_mapping: Dict[int, str] = None) -> Tuple[List[List[Tuple[str, float]]], List[List[Tuple[str, float]]]]:
    """
    解析数据文件
    
    Args:
        filename: 输入文件名
        symbol_mapping: 自定义符号映射
        
    Returns:
        (positive_samples, negative_samples): 正样本和负样本列表
    """
    positive_samples = []
    negative_samples = []
    
    # 默认符号映射：数字->字母
    if symbol_mapping is None:
        # 使用26个英文字母作为符号映射
        symbol_mapping = {i: chr(ord('a') + i) for i in range(26)}
        # 如果超过26个符号，使用数字后缀
        for i in range(26, 100):
            symbol_mapping[i] = f'sym_{i}'
    
    with open(filename, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # 跳过第一行（元数据）
    for line_num, line in enumerate(lines[1:], 2):
        parts = line.strip().split()
        if len(parts) < 3:
            continue
            
        try:
            label = int(parts[0])  # 0=负样本, 1=正样本
            event_count = int(parts[1])  # 事件数量
            
            # 解析事件序列
            trace = []
            for i in range(2, min(2 + event_count, len(parts))):
                symbol_time = parts[i].split(':')
                if len(symbol_time) == 2:
                    symbol_id = int(symbol_time[0])
                    timestamp = float(symbol_time[1])
                    symbol = symbol_mapping.get(symbol_id, f'sym_{symbol_id}')
                    trace.append((symbol, timestamp))
            
            # 按时间戳排序
            trace.sort(key=lambda x: x[1])
            
            # 添加到对应的样本集合
            if label == 1:
                positive_samples.append(trace)
            else:
                negative_samples.append(trace)
                
        except (ValueError, IndexError) as e:
            print(f"警告: 第{line_num}行格式错误，跳过: {e}")
            continue
    
    return positive_samples, negative_samples

def format_output(positive_samples: List[List[Tuple[str, float]]], 
                 negative_samples: List[List[Tuple[str, float]]], 
                 max_samples: int = None,
                 compact: bool = False) -> str:
    """
    格式化输出为Python代码格式
    
    Args:
        positive_samples: 正样本列表
        negative_samples: 负样本列表
        max_samples: 最大样本数量限制
        compact: 是否使用紧凑格式
        
    Returns:
        格式化的Python代码字符串
    """
    # 限制样本数量
    if max_samples:
        positive_samples = positive_samples[:max_samples]
        negative_samples = negative_samples[:max_samples]
    
    output = []
    
    # 正样本
    output.append("positive_samples = [")
    for i, trace in enumerate(positive_samples):
        if compact:
            trace_str = str(trace)
        else:
            trace_str = "[" + ", ".join([f"('{symbol}', {timestamp})" for symbol, timestamp in trace]) + "]"
        
        if not compact:
            time_range = f"{trace[0][1]:.1f}-{trace[-1][1]:.1f}秒" if trace else "空"
            comment = f"  # trace{i+1}: {time_range}, {len(trace)}个事件"
            output.append(f"    {trace_str},{comment}")
        else:
            output.append(f"    {trace_str},")
    output.append("]")
    output.append("")
    
    # 负样本
    output.append("negative_samples = [")
    for i, trace in enumerate(negative_samples):
        if compact:
            trace_str = str(trace)
        else:
            trace_str = "[" + ", ".join([f"('{symbol}', {timestamp})" for symbol, timestamp in trace]) + "]"
        
        if not compact:
            time_range = f"{trace[0][1]:.1f}-{trace[-1][1]:.1f}秒" if trace else "空"
            comment = f"  # trace{i+1}: {time_range}, {len(trace)}个事件"
            output.append(f"    {trace_str},{comment}")
        else:
            output.append(f"    {trace_str},")
    output.append("]")
    
    return "\n".join(output)

def print_statistics(positive_samples: List[List[Tuple[str, float]]], 
                    negative_samples: List[List[Tuple[str, float]]]):
    """打印数据统计信息"""
    print(f"数据统计信息：")
    print(f"  正样本数量: {len(positive_samples)}")
    print(f"  负样本数量: {len(negative_samples)}")
    print(f"  总样本数量: {len(positive_samples) + len(negative_samples)}")
    
    # 统计符号使用情况
    all_symbols = set()
    total_events = 0
    
    for trace in positive_samples + negative_samples:
        total_events += len(trace)
        for symbol, _ in trace:
            all_symbols.add(symbol)
    
    print(f"  总事件数量: {total_events}")
    print(f"  使用的符号: {sorted(all_symbols)}")
    
    # 统计时间范围
    all_timestamps = []
    for trace in positive_samples + negative_samples:
        for _, timestamp in trace:
            all_timestamps.append(timestamp)
    
    if all_timestamps:
        print(f"  时间范围: {min(all_timestamps):.1f} - {max(all_timestamps):.1f}")
    
    # 统计轨迹长度
    pos_lengths = [len(trace) for trace in positive_samples]
    neg_lengths = [len(trace) for trace in negative_samples]
    
    if pos_lengths:
        print(f"  正样本轨迹长度: {min(pos_lengths)}-{max(pos_lengths)}, 平均{sum(pos_lengths)/len(pos_lengths):.1f}")
    if neg_lengths:
        print(f"  负样本轨迹长度: {min(neg_lengths)}-{max(neg_lengths)}, 平均{sum(neg_lengths)/len(neg_lengths):.1f}")

def create_symbol_mapping(mapping_str: str) -> Dict[int, str]:
    """
    创建自定义符号映射
    
    Args:
        mapping_str: 格式如 "0:a,1:b,2:c"
        
    Returns:
        符号映射字典
    """
    mapping = {}
    for pair in mapping_str.split(','):
        if ':' in pair:
            num, symbol = pair.split(':', 1)
            mapping[int(num)] = symbol
    return mapping

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='将advanced_test.dat格式转换为test_encoding.py格式')
    parser.add_argument('input_file', help='输入文件路径')
    parser.add_argument('-n', '--max-samples', type=int, help='最大样本数量限制')
    parser.add_argument('-o', '--output', help='输出文件路径（默认为输入文件名_formatted.py）')
    parser.add_argument('-c', '--compact', action='store_true', help='使用紧凑格式输出')
    parser.add_argument('-s', '--symbols', help='自定义符号映射，格式：0:a,1:b,2:c')
    parser.add_argument('-p', '--preview', type=int, default=3, help='预览样本数量（默认3）')
    parser.add_argument('--no-stats', action='store_true', help='不显示统计信息')
    
    args = parser.parse_args()
    
    try:
        # 创建符号映射
        symbol_mapping = None
        if args.symbols:
            symbol_mapping = create_symbol_mapping(args.symbols)
        
        # 解析数据
        positive_samples, negative_samples = parse_data_file(args.input_file, symbol_mapping)
        
        # 打印统计信息
        if not args.no_stats:
            print_statistics(positive_samples, negative_samples)
            print()
        
        # 格式化输出
        formatted_output = format_output(positive_samples, negative_samples, args.max_samples, args.compact)
        
        # 确定输出文件名
        if args.output:
            output_file = args.output
        else:
            output_file = args.input_file.replace('.dat', '_formatted.py')
            if output_file == args.input_file:  # 如果没有.dat扩展名
                output_file = args.input_file + '_formatted.py'
        
        # 输出到文件
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("# -*- coding: utf-8 -*-\n")
            f.write(f"# 从 {args.input_file} 转换而来\n")
            if args.symbols:
                f.write(f"# 符号映射: {args.symbols}\n")
            f.write("\n")
            f.write(formatted_output)
        
        print(f"转换完成！输出文件: {output_file}")
        
        # 预览输出
        if args.preview > 0:
            print(f"\n预览前{args.preview}个样本：")
            print("=" * 50)
            
            preview_positive = positive_samples[:args.preview] if len(positive_samples) >= args.preview else positive_samples
            preview_negative = negative_samples[:args.preview] if len(negative_samples) >= args.preview else negative_samples
            
            preview_output = format_output(preview_positive, preview_negative, compact=args.compact)
            print(preview_output)
        
    except Exception as e:
        print(f"转换过程中出现错误: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 