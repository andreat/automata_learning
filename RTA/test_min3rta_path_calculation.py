#!/usr/bin/env python3
"""
测试Min3RTA构建过程中的路径计算问题
"""

from Min3RTA import Min3RTA, Region, SampleType
from tAPTA import Region as TAPTARegion
import importlib.util
import sys

def load_samples_from_file(filepath):
    """从文件加载样本"""
    spec = importlib.util.spec_from_file_location("samples_module", filepath)
    samples_module = importlib.util.module_from_spec(spec)
    sys.modules["samples_module"] = samples_module
    spec.loader.exec_module(samples_module)
    
    positive_samples = getattr(samples_module, 'positive_samples', [])
    negative_samples = getattr(samples_module, 'negative_samples', [])
    
    return positive_samples, negative_samples

def test_region_contains():
    """测试Region.contains方法"""
    print("Testing Region.contains method...")
    
    # 测试不同的区域
    regions = [
        TAPTARegion(10, 11, False, False),  # (10, 11)
        TAPTARegion(38, 39, False, False),  # (38, 39)
        TAPTARegion(87, 87, True, True),    # [87, 87]
    ]
    
    test_values = [10.5, 38.4, 10.8, 87.0]
    
    for region in regions:
        print(f"\nRegion: {region}")
        for value in test_values:
            contains = region.contains(value)
            print(f"  {value}: {contains}")

def test_sample_25_path_calculation():
    """测试Sample 25的路径计算"""
    print("\nTesting Sample 25 path calculation...")
    
    # 加载样本
    positive_samples, negative_samples = load_samples_from_file("traces_output/5_3_3-75.py")
    
    # Sample 25
    sample_25 = positive_samples[24]
    print(f"Sample 25: {sample_25}")
    
    # 构建Min3RTA
    min3rta = Min3RTA()
    min3rta.build_from_samples(positive_samples, negative_samples)
    
    # 手动追踪路径计算
    print(f"\nManually tracing path calculation:")
    current_id = min3rta.root
    path = [current_id]
    
    for step_idx, (symbol, time_val) in enumerate(sample_25):
        current_node = min3rta.nodes[current_id]
        print(f"\nStep {step_idx + 1}: Processing ('{symbol}', {time_val})")
        print(f"  Current node: {current_id}")
        
        # 查找匹配的转换
        next_node = current_node.last_child_with_symbol(symbol, time_val)
        if next_node is None:
            print(f"  No matching transition found!")
            print(f"  Available transitions:")
            for (sym, region), target_node in current_node.transitions.items():
                if sym == symbol:
                    contains = region.contains(time_val)
                    print(f"    {sym}/{region} -> node {target_node.id} (contains {time_val}: {contains})")
            break
        else:
            print(f"  Found transition: {symbol}/{next_node} -> node {next_node.id}")
            current_id = next_node.id
            path.append(current_id)
    
    print(f"\nCalculated path: {path}")
    
    # 检查最终节点
    if path:
        final_node = min3rta.nodes[path[-1]]
        print(f"Final node: {path[-1]}")
        print(f"Final node transitions: {[(sym, str(region)) for (sym, region), _ in final_node.transitions.items()]}")

def test_region_matching():
    """测试区域匹配逻辑"""
    print("\nTesting region matching logic...")
    
    # 测试Sample 25的每个步骤
    sample_25 = [('a', 10.5), ('b', 38.4), ('a', 10.8), ('b', 87.0)]
    
    # 创建测试区域
    test_regions = [
        TAPTARegion(10, 11, False, False),  # (10, 11)
        TAPTARegion(38, 39, False, False),  # (38, 39)
        TAPTARegion(87, 87, True, True),    # [87, 87]
    ]
    
    for i, (symbol, time_val) in enumerate(sample_25):
        print(f"\nStep {i+1}: ('{symbol}', {time_val})")
        for region in test_regions:
            contains = region.contains(time_val)
            print(f"  {region}: {contains}")

if __name__ == "__main__":
    test_region_contains()
    test_sample_25_path_calculation()
    test_region_matching()
