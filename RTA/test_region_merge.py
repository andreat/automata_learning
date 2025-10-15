#!/usr/bin/env python3
"""
测试时间区域合并逻辑
"""

from Min3RTA import Min3RTA, Region, SampleType

def test_region_merge():
    """测试区域合并逻辑"""
    print("Testing region merge logic...")
    
    # 创建Min3RTA实例
    min3rta = Min3RTA()
    
    # 测试样本：包含86.2, 87.0, 88.0
    test_samples = [
        [('a', 10.0), ('b', 86.2)],  # 应该创建 b/(86, 87)
        [('a', 10.0), ('b', 87.0)],  # 应该创建 b/[87, 87]
        [('a', 10.0), ('b', 88.0)],  # 应该创建 b/(87, 88)
    ]
    
    print("Test samples:")
    for i, sample in enumerate(test_samples):
        print(f"  {i+1}: {sample}")
    
    # 构建Min3RTA
    min3rta.build_from_samples(test_samples, [])
    
    print(f"\nMin3RTA nodes: {len(min3rta.nodes)}")
    
    # 检查根节点的转换
    root_node = min3rta.nodes[min3rta.root]
    print(f"\nRoot node transitions:")
    for (symbol, region), target_node in root_node.transitions.items():
        print(f"  {symbol}/{region} -> node {target_node.id}")
    
    # 检查节点1的转换
    if 1 in min3rta.nodes:
        node1 = min3rta.nodes[1]
        print(f"\nNode 1 transitions:")
        for (symbol, region), target_node in node1.transitions.items():
            print(f"  {symbol}/{region} -> node {target_node.id}")
    
    # 检查所有节点的转换
    print(f"\nAll node transitions:")
    for node_id, node in min3rta.nodes.items():
        if node.transitions:
            print(f"Node {node_id}:")
            for (symbol, region), target_node in node.transitions.items():
                print(f"  {symbol}/{region} -> node {target_node.id}")
    
    # 检查是否有b符号的转换
    b_transitions = [(symbol, region) for (symbol, region), _ in root_node.transitions.items() if symbol == 'b']
    print(f"\nB transitions: {b_transitions}")
    
    # 检查87.0应该匹配哪个区域
    print(f"\nTesting 87.0 matching:")
    node1 = min3rta.nodes[1]
    for (symbol, region), target_node in node1.transitions.items():
        if symbol == 'b':
            print(f"  b/{region} -> node {target_node.id}")
            print(f"    Region string: '{str(region)}'")
            print(f"    Region details: lower={region.lower}, upper={region.upper}, lower_inclusive={region.lower_inclusive}, upper_inclusive={region.upper_inclusive}")
            
            # 检查87.0是否在这个区域内
            if region.lower <= 87.0 <= region.upper:
                if region.lower == 87.0 and region.upper == 87.0:
                    print(f"    ✓ 87.0 matches exact point [87, 87]")
                elif region.lower < 87.0 < region.upper:
                    print(f"    ✓ 87.0 matches open interval ({region.lower}, {region.upper})")
                elif region.lower == 87.0 and region.upper_inclusive:
                    print(f"    ✓ 87.0 matches left-closed interval [{region.lower}, {region.upper})")
                elif region.upper == 87.0 and region.upper_inclusive:
                    print(f"    ✓ 87.0 matches right-closed interval ({region.lower}, {region.upper}]")
                else:
                    print(f"    ✓ 87.0 matches region {region}")
            else:
                print(f"    ✗ 87.0 does not match {region}")
    
    # 测试验证逻辑
    print(f"\nTesting verification logic:")
    time_val = 87.0
    is_integer = time_val == int(time_val)
    max_time = 88.0
    is_max_time = abs(time_val - max_time) < 0.001
    
    if is_integer:
        if is_max_time:
            region_str = f"[{int(time_val)}, ∞)"
        else:
            region_str = f"[{int(time_val)}, {int(time_val)}]"
    elif is_max_time:
        region_str = f"({int(time_val)}, ∞)"
    else:
        lower_bound = int(time_val)
        upper_bound = lower_bound + 1
        region_str = f"({lower_bound}, {upper_bound})"
    
    print(f"  Verification expects region: '{region_str}'")
    
    # 检查是否匹配
    for (symbol, region), target_node in node1.transitions.items():
        if symbol == 'b' and str(region) == region_str:
            print(f"  ✓ Found matching transition: b/{region} -> node {target_node.id}")
            break
    else:
        print(f"  ✗ No matching transition found!")
        print(f"  Available b transitions:")
        for (symbol, region), target_node in node1.transitions.items():
            if symbol == 'b':
                print(f"    b/{region} (string: '{str(region)}') -> node {target_node.id}")

if __name__ == "__main__":
    test_region_merge()
