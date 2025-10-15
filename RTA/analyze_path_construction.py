#!/usr/bin/env python3
"""
深入分析Min3RTA构建过程中的路径问题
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

def analyze_path_construction():
    """分析路径构建问题"""
    print("Analyzing path construction problem...")
    
    # 加载样本
    positive_samples, negative_samples = load_samples_from_file("traces_output/5_3_3-75.py")
    
    # Sample 25
    sample_25 = positive_samples[24]
    print(f"Sample 25: {sample_25}")
    
    # 检查是否有其他样本使用了相同的前缀
    prefix_3_steps = sample_25[:3]  # [('a', 10.5), ('b', 38.4), ('a', 10.8)]
    print(f"Prefix (3 steps): {prefix_3_steps}")
    
    similar_samples = []
    for i, sample in enumerate(positive_samples):
        if len(sample) >= 3 and sample[:3] == prefix_3_steps:
            similar_samples.append((i+1, sample))
    
    print(f"Samples with same 3-step prefix: {len(similar_samples)}")
    for i, sample in similar_samples:
        print(f"  Sample {i}: {sample}")
    
    # 检查第4步的b转换
    print(f"\nChecking 4th step b transitions...")
    b_transitions = []
    for i, sample in enumerate(positive_samples):
        if len(sample) >= 4 and sample[:3] == prefix_3_steps:
            symbol, time = sample[3]
            if symbol == 'b':
                b_transitions.append((i+1, sample, time))
    
    print(f"Samples with b at 4th step: {len(b_transitions)}")
    for i, sample, time in b_transitions:
        print(f"  Sample {i}: {sample} (time: {time})")
    
    # 构建Min3RTA并检查节点27和28
    print(f"\nBuilding Min3RTA...")
    min3rta = Min3RTA()
    min3rta.build_from_samples(positive_samples, negative_samples)
    
    # 检查节点27
    if 27 in min3rta.nodes:
        node27 = min3rta.nodes[27]
        print(f"\nNode 27 transitions:")
        for (symbol, region), target_node in node27.transitions.items():
            print(f"  {symbol}/{region} -> node {target_node.id}")
        
        # 检查a/(10, 11)转换
        a_10_11_found = False
        for (symbol, region), target_node in node27.transitions.items():
            if symbol == 'a' and str(region) == '(10, 11)':
                print(f"  ✓ Found a/(10, 11) -> node {target_node.id}")
                a_10_11_found = True
                break
        
        if not a_10_11_found:
            print(f"  ✗ No a/(10, 11) found in node 27")
    else:
        print(f"\nNode 27 does not exist!")
    
    # 检查节点28
    if 28 in min3rta.nodes:
        node28 = min3rta.nodes[28]
        print(f"\nNode 28 transitions:")
        for (symbol, region), target_node in node28.transitions.items():
            print(f"  {symbol}/{region} -> node {target_node.id}")
        
        # 检查a/(10, 11)转换
        a_10_11_found = False
        for (symbol, region), target_node in node28.transitions.items():
            if symbol == 'a' and str(region) == '(10, 11)':
                print(f"  ✓ Found a/(10, 11) -> node {target_node.id}")
                a_10_11_found = True
                break
        
        if not a_10_11_found:
            print(f"  ✗ No a/(10, 11) found in node 28")
        
        # 检查b/[87, 87]转换
        b_87_found = False
        for (symbol, region), target_node in node28.transitions.items():
            if symbol == 'b' and str(region) == '[87, 87]':
                print(f"  ✓ Found b/[87, 87] -> node {target_node.id}")
                b_87_found = True
                break
        
        if not b_87_found:
            print(f"  ✗ No b/[87, 87] found in node 28")
    else:
        print(f"\nNode 28 does not exist!")
    
    # 检查节点12
    if 12 in min3rta.nodes:
        node12 = min3rta.nodes[12]
        print(f"\nNode 12 transitions:")
        for (symbol, region), target_node in node12.transitions.items():
            print(f"  {symbol}/{region} -> node {target_node.id}")
        
        # 检查b/[87, 87]转换
        b_87_found = False
        for (symbol, region), target_node in node12.transitions.items():
            if symbol == 'b' and str(region) == '[87, 87]':
                print(f"  ✓ Found b/[87, 87] -> node {target_node.id}")
                b_87_found = True
                break
        
        if not b_87_found:
            print(f"  ✗ No b/[87, 87] found in node 12")
    else:
        print(f"\nNode 12 does not exist!")
    
    # 搜索所有包含b/[87, 87]的节点
    print(f"\nSearching for b/[87, 87] transitions in all nodes:")
    found_nodes = []
    for node_id, node in min3rta.nodes.items():
        for (symbol, region), target_node in node.transitions.items():
            if symbol == 'b' and str(region) == '[87, 87]':
                found_nodes.append((node_id, target_node.id))
                print(f"  Node {node_id} -> b/[87, 87] -> node {target_node.id}")
    
    if not found_nodes:
        print(f"  No b/[87, 87] transitions found in any node!")
    
    # 检查节点27和28的关系
    print(f"\nChecking relationship between nodes 27 and 28:")
    if 27 in min3rta.nodes and 28 in min3rta.nodes:
        node27 = min3rta.nodes[27]
        node28 = min3rta.nodes[28]
        
        # 检查是否节点27被注册为节点28的等价节点
        if 27 in min3rta.register:
            print(f"  Node 27 is registered as: {min3rta.register[27]}")
        else:
            print(f"  Node 27 is not registered")
        
        if 28 in min3rta.register:
            print(f"  Node 28 is registered as: {min3rta.register[28]}")
        else:
            print(f"  Node 28 is not registered")
        
        # 检查节点27和28的转换是否相同
        print(f"  Node 27 transitions: {len(node27.transitions)}")
        print(f"  Node 28 transitions: {len(node28.transitions)}")
        
        # 检查是否有相同的转换
        common_transitions = 0
        for (sym, reg), target in node27.transitions.items():
            if (sym, reg) in node28.transitions:
                common_transitions += 1
        
        print(f"  Common transitions: {common_transitions}")

if __name__ == "__main__":
    analyze_path_construction()
