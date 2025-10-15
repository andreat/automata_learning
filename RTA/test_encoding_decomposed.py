import z3
from Min3RTA import TDRTA
from Encoding_decomposed import EncodingDecomposed
import networkx as nx
import matplotlib.pyplot as plt
from Min3RTA import TDRTA, build_min_3rta
from itertools import product

def parse_region(region_str):
    """
    解析区域字符串
    
    参数:
    region_str: 表示时间区域的字符串
    
    返回:
    解析后的区域列表
    """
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
        return [(lower, upper, lower_closed, upper_closed)]
    except ValueError:
        return None

def get_region_overlap(r1, r2):
    """
    计算两个区域的交集
    
    参数:
    r1, r2: 区域元组 (lower, upper, lower_closed, upper_closed)
    
    返回:
    交集区域或None
    """
    # 计算交集的下界和上界
    lower = max(r1[0], r2[0])
    upper = min(r1[1], r2[1])
    
    # 确定边界是否闭合
    lower_closed = (r1[2] if lower == r1[0] else False) and (r2[2] if lower == r2[0] else False)
    upper_closed = (r1[3] if upper == r1[1] else False) and (r2[3] if upper == r2[1] else False)
    
    # 检查区间是否有效
    if lower < upper or (lower == upper and lower_closed and upper_closed):
        return (lower, upper, lower_closed, upper_closed)
    else:
        return None

def format_region(region):
    """
    格式化区域，使其易于阅读
    
    参数:
    region: 区域元组 (lower, upper, lower_closed, upper_closed)
    
    返回:
    格式化后的区域字符串
    """
    lower, upper, lower_closed, upper_closed = region
    if lower == 0:
        lower_closed = False  # 确保0是开区间
    
    # 处理单点区间
    if lower == upper:
        return f"[{lower}]" if lower_closed and upper_closed else "∅"
    
    # 处理下界
    if lower == 0:
        lower_str = "0"
    elif lower == float('-inf'):
        lower_str = "-∞"
    else:
        lower_str = str(lower)
    
    # 处理上界
    if upper == float('inf'):
        upper_str = "∞"
    else:
        upper_str = str(upper)
    
    # 构建区间字符串
    left_bracket = "[" if lower_closed else "("
    right_bracket = "]" if upper_closed else ")"
    
    return f"{left_bracket}{lower_str}, {upper_str}{right_bracket}"

def format_region_for_trans(region):
    """
    格式化区域为trans变量中的格式
    
    参数:
    region: 区域元组 (lower, upper, lower_closed, upper_closed)
    
    返回:
    格式化后的字符串，适用于trans变量名
    """
    lower, upper, lower_closed, upper_closed = region
    if lower == 0:
        lower_closed = False  # 确保0是开区间
    
    # 处理单点区间
    if lower == upper and lower_closed and upper_closed:
        return f"[{lower}]"
    
    # 构造区间字符串
    left_bracket = "[" if lower_closed else "("
    right_bracket = "]" if upper_closed else ")"
    
    lower_str = str(lower) if lower != float('-inf') else "-inf"
    upper_str = str(upper) if upper != float('inf') else "inf"
    
    return f"{left_bracket}{lower_str}, {upper_str}{right_bracket}"

def format_regions(regions):
    """
    格式化区域列表为可读字符串
    
    参数:
    regions: 区域列表
    
    返回:
    格式化后的字符串
    """
    if not regions:
        return "∅"
    
    return " ∪ ".join(format_region(r) for r in regions)

def find_gaps(regions):
    """
    查找区域列表中的空隙
    
    参数:
    regions: 已排序的区域列表
    
    返回:
    空隙区域列表
    """
    if not regions:
        return [(0, float('inf'), True, False)]  # 整个正实数轴
    
    gaps = []
    
    # 检查是否从0开始
    if regions[0][0] > 0:
        gaps.append((0, regions[0][0], True, not regions[0][2]))
    
    # 检查中间的空隙
    for i in range(len(regions) - 1):
        current_upper = regions[i][1]
        next_lower = regions[i+1][0]
        
        if current_upper < next_lower or (current_upper == next_lower and not (regions[i][3] and regions[i+1][2])):
            gaps.append((current_upper, next_lower, not regions[i][3], not regions[i+1][2]))
    
    # 检查是否到无穷大
    if regions[-1][1] != float('inf'):
        gaps.append((regions[-1][1], float('inf'), not regions[-1][3], False))
    
    return gaps

def fill_gaps_in_regions(optimized_regions, gaps):
    """
    填补区域中的空隙，确保覆盖整个正实数轴
    
    参数:
    optimized_regions: 按目标颜色分组的区域字典
    gaps: 需要填补的空隙列表
    """
    if not gaps:
        return  # 没有空隙需要填补
    
    if not optimized_regions:
        return  # 没有区域可以填补
    
    # 按区域数量排序的目标颜色列表（备用）
    target_colors = sorted(optimized_regions.keys(), key=lambda c: len(optimized_regions[c]))
    
    # 为每个空隙找到最合适的目标颜色
    for gap in gaps:
        gap_lower, gap_upper = gap[0], gap[1]
        gap_lower_closed, gap_upper_closed = gap[2], gap[3]
        
        # 跳过真正的空集（开区间且上下界相同）
        if gap_lower == gap_upper and not gap_lower_closed and not gap_upper_closed:
            continue
            
        # 存储每个颜色对应的最佳匹配信息
        color_matches = {}
        
        # 寻找与空隙边界相邻的区域
        for color, regions in optimized_regions.items():
            for region in regions:
                region_lower, region_upper = region[0], region[1]
                region_lower_closed, region_upper_closed = region[2], region[3]
                
                # 检查下边界相邻
                lower_match = False
                if region_upper == gap_lower:
                    # 区域上边界与空隙下边界相同，检查边界点是否能连接
                    if region_upper_closed or gap_lower_closed:
                        lower_match = True
                
                # 检查上边界相邻
                upper_match = False
                if region_lower == gap_upper:
                    # 区域下边界与空隙上边界相同，检查边界点是否能连接
                    if region_lower_closed or gap_upper_closed:
                        upper_match = True
                
                # 计算匹配分数
                match_score = 0
                if lower_match:
                    match_score += 2  # 下边界匹配权重更高
                if upper_match:
                    match_score += 1
                
                # 如果当前区域与空隙有边界相邻，记录最高分
                if match_score > 0:
                    if color not in color_matches or match_score > color_matches[color]:
                        color_matches[color] = match_score
        
        # 选择最佳匹配的颜色
        best_color = None
        best_score = -1
        
        for color, score in color_matches.items():
            if score > best_score:
                best_score = score
                best_color = color
            # 如果得分相同，选择区域数量较少的颜色
            elif score == best_score and len(optimized_regions[color]) < len(optimized_regions[best_color]):
                best_color = color
        
        # 如果没有找到相邻区域，退化为计算距离最近的区域
        if best_color is None:
            min_distance = float('inf')
            
            for color, regions in optimized_regions.items():
                for region in regions:
                    region_lower, region_upper = region[0], region[1]
                    
                    # 计算区域与空隙的距离
                    if gap_upper <= region_lower:
                        # 空隙在区域左侧
                        distance = region_lower - gap_upper
                    elif gap_lower >= region_upper:
                        # 空隙在区域右侧
                        distance = gap_lower - region_upper
                    else:
                        # 空隙与区域有交集（理论上不应该发生）
                        distance = 0
                    
                    if distance < min_distance:
                        min_distance = distance
                        best_color = color
            
            # 如果仍未找到合适的颜色，使用区域数量最少的颜色
            if best_color is None:
                best_color = target_colors[0]
        
        # 将空隙添加到选定的目标颜色
        print(f"    将空隙 {format_region(gap)} 分配给目标颜色 {best_color}")
        optimized_regions[best_color].append(gap)
        
        # 对该颜色的区域重新排序
        optimized_regions[best_color] = sorted(optimized_regions[best_color], 
                                              key=lambda r: (r[0], 0 if r[2] else 1))
        
        # 尝试合并相邻区域
        merge_adjacent_regions(optimized_regions[best_color])

def merge_adjacent_regions(regions):
    """
    合并区域列表中相邻的区域
    
    参数:
    regions: 要合并的区域列表，按下界排序
    
    返回值:
    无，直接修改传入的列表
    """
    if len(regions) <= 1:
        return
    
    i = 0
    while i < len(regions) - 1:
        r1 = regions[i]
        r2 = regions[i + 1]
        
        # 解构区域信息
        lower1, upper1, lower1_closed, upper1_closed = r1
        lower2, upper2, lower2_closed, upper2_closed = r2
        
        # 检查两个区域是否可以合并
        can_merge = False
        
        # 情况1: 存在重叠
        if lower2 < upper1:
            can_merge = True
        # 情况2: 边界点相同且至少有一个是闭的
        elif lower2 == upper1 and (upper1_closed or lower2_closed):
            can_merge = True
        # 情况3: 虽然没有重叠，但距离极小（数值误差）
        elif abs(lower2 - upper1) < 1e-10:
            can_merge = True
        
        if can_merge:
            # 合并区域
            new_lower = min(lower1, lower2)
            new_upper = max(upper1, upper2)
            
            # 确定新区域边界的闭合性
            new_lower_closed = lower1_closed if new_lower == lower1 else lower2_closed
            new_upper_closed = upper1_closed if new_upper == upper1 else upper2_closed
            
            # 如果两个区域的下界相同，则合并后的下界是闭的，只要有一个是闭的
            if lower1 == lower2:
                new_lower_closed = lower1_closed or lower2_closed
            
            # 如果两个区域的上界相同，则合并后的上界是闭的，只要有一个是闭的
            if upper1 == upper2:
                new_upper_closed = upper1_closed or upper2_closed
            
            # 用合并后的区域替换原来的两个区域
            merged = (new_lower, new_upper, new_lower_closed, new_upper_closed)
            regions[i] = merged
            regions.pop(i + 1)
        else:
            i += 1

def optimize_transitions_for_sub_drta(transitions, sub_idx):
    """
    为指定子DRTA优化转移关系：合并相同起点、符号和目标的转移，确保不同目标的区域不相交且覆盖整个正实数轴
    
    参数:
    transitions: 转移变量名列表
    sub_idx: 子DRTA的索引
    
    返回:
    优化后的转移关系字典
    """
    print(f"\n优化子DRTA {sub_idx} 的转移关系:")
    
    # 解析转移变量
    parsed_transitions = []
    for trans in transitions:
        parts = trans.split('_')
        if len(parts) >= 6:  # trans_sub_idx_symbol_region_color1_color2
            symbol = parts[2]
            # 区域可能包含下划线，需要特殊处理
            region_str = '_'.join(parts[3:-2])
            color_from = int(parts[-2])
            color_to = int(parts[-1])
            
            # 解析区域
            region = parse_region(region_str)
            if region:
                parsed_transitions.append({
                    'symbol': symbol,
                    'region': region[0],  # 取第一个元组，因为parse_region返回列表
                    'region_str': region_str,
                    'color_from': color_from,
                    'color_to': color_to,
                    'orig_trans': trans
                })
    
    # 按(color_from, symbol)分组
    transitions_by_source = {}
    for trans in parsed_transitions:
        key = (trans['color_from'], trans['symbol'])
        if key not in transitions_by_source:
            transitions_by_source[key] = []
        transitions_by_source[key].append(trans)
    
    # 用于存储所有优化后的转移关系
    all_optimized_transitions = {}
    
    # 处理每个分组
    for (color_from, symbol), trans_group in transitions_by_source.items():
        print(f"\n从颜色{color_from}通过符号{symbol}的转移:")
        
        # 打印原始转移
        for trans in trans_group:
            print(f"  原始: {trans['orig_trans']}: 区域 = {trans['region_str']}")
        
        # 按目标颜色分组
        by_target = {}
        for trans in trans_group:
            color_to = trans['color_to']
            if color_to not in by_target:
                by_target[color_to] = []
            by_target[color_to].append(trans)
        
        # 规则1和规则2: 处理最大区域和单条转移的情况
        if len(by_target) == 1:
            # 只有一个目标颜色，直接扩展到(0, ∞)
            color_to = list(by_target.keys())[0]
            
            # 创建扩展到(0, ∞)的区域
            extended_region = (0, float('inf'), False, False)
            print(f"  规则2: 单个目标颜色，将区域扩展到(0, ∞): {format_region(extended_region)}")
            
            # 保存结果
            optimized_regions = {color_to: [extended_region]}
        else:
            # 规则3: 使用求解器找到最佳合并方案
            print("  规则3: 使用求解器找到最佳合并方案")
            
            # 先将各个目标颜色的区域排序
            for color_to in by_target:
                by_target[color_to] = sorted([t['region'] for t in by_target[color_to]], 
                                            key=lambda r: (r[0], 0 if r[2] else 1))
            
            # 使用求解器找到最佳区域划分
            optimized_regions = optimize_regions_with_solver(by_target)
            
            # 输出优化结果
            for color_to, regions in optimized_regions.items():
                print(f"  目标颜色 {color_to} 优化后的区域: {format_regions(regions)}")
        
        # 检查是否满足要求：区域不相交且覆盖整个正实数轴
        all_regions = []
        for regions in optimized_regions.values():
            all_regions.extend(regions)
        
        # 检查区域是否相交
        has_overlap = False
        for i in range(len(all_regions)):
            for j in range(i+1, len(all_regions)):
                overlap = get_region_overlap(all_regions[i], all_regions[j])
                if overlap:
                    has_overlap = True
                    print(f"  警告: 区域 {format_region(all_regions[i])} 和 {format_region(all_regions[j])} 相交: {format_region(overlap)}")
        
        if not has_overlap:
            print("  不同区域不相交，满足确定性要求")
        
        # 检查区域间是否有空隙
        all_regions.sort(key=lambda r: (r[0], 0 if r[2] else 1))
        gaps = find_gaps(all_regions)
        
        # 过滤掉空集空隙
        valid_gaps = [gap for gap in gaps if not (gap[0] == gap[1] and (not gap[2] or not gap[3]))]
        
        if valid_gaps:
            print("  区域的并集不覆盖整个正实数轴，存在以下空隙:")
            for gap in valid_gaps:
                print(f"    {format_region(gap)}")
            
            # 新增: 填补检测到的空隙
            print("  正在填补空隙以覆盖整个正实数轴...")
            fill_gaps_in_regions(optimized_regions, valid_gaps)
            
            # 再次检查空隙是否已被填补
            all_regions = []
            for regions in optimized_regions.values():
                all_regions.extend(regions)
            all_regions.sort(key=lambda r: (r[0], 0 if r[2] else 1))
            remaining_gaps = find_gaps(all_regions)
            
            # 过滤掉空集空隙
            valid_remaining_gaps = [gap for gap in remaining_gaps if not (gap[0] == gap[1] and (not gap[2] or not gap[3]))]
            
            if valid_remaining_gaps:
                print("  警告: 空隙填补后仍有未覆盖区域:")
                for gap in valid_remaining_gaps:
                    print(f"    {format_region(gap)}")
            else:
                print("  空隙已成功填补，区域的并集覆盖整个正实数轴")
        else:
            print("  区域的并集覆盖整个正实数轴，满足完备性要求")
        
        # 存储优化后的转移关系
        key = (color_from, symbol)
        all_optimized_transitions[key] = optimized_regions
    
    # 输出最终的优化转移关系
    print(f"\n子DRTA {sub_idx} 最终优化后的转移关系:")
    for (color_from, symbol), target_regions in all_optimized_transitions.items():
        print(f"\n颜色{color_from}通过符号{symbol}的转移:")
        for color_to, regions in target_regions.items():
            print(f"  到颜色{color_to}: {format_regions(regions)}")
    
    return all_optimized_transitions

def optimize_regions_with_solver(by_target):
    """
    使用Z3求解器找到区域数量最少的最佳合并方案
    
    参数:
    by_target: 按目标颜色分组的区域字典
    
    返回:
    优化后的区域字典
    """
    # 创建一个副本，避免修改原始数据
    optimized = {}
    
    # 先从region数量最少的目标颜色开始优化
    target_colors = sorted(by_target.keys(), key=lambda c: len(by_target[c]))
    
    # 已经处理过的区域（用于确保不相交）
    processed_regions = []
    
    for color_to in target_colors:
        regions = by_target[color_to]
        
        # 如果只有一个区域，直接添加
        if len(regions) <= 1:
            optimized[color_to] = regions
            processed_regions.extend(regions)
            continue
        
        # 尝试进行区域合并
        merged = try_merge_regions(regions, processed_regions)
        optimized[color_to] = merged
        processed_regions.extend(merged)
    
    return optimized

def try_merge_regions(regions, processed_regions):
    """
    尝试合并区域，使区域数量最少
    
    参数:
    regions: 要合并的区域列表
    processed_regions: 已处理过的区域（需要保证不相交）
    
    返回:
    合并后的区域列表
    """
    # 如果只有一个区域，无需合并
    if len(regions) <= 1:
        return regions
    
    # 按下界排序
    sorted_regions = sorted(regions, key=lambda r: (r[0], 0 if r[2] else 1))
    
    # 使用Z3求解器
    solver = z3.Optimize()
    
    # 定义布尔变量表示是否保留每个相邻区域对之间的边界
    boundaries = []
    for i in range(len(sorted_regions) - 1):
        r1 = sorted_regions[i]
        r2 = sorted_regions[i+1]
        
        # 检查是否可以合并
        if r1[1] == r2[0] and (r1[3] or r2[2]):  # 相邻且可合并
            var = z3.Bool(f"boundary_{i}")
            boundaries.append(var)
            # True表示保留边界，False表示合并
        else:
            # 不能合并的边界强制保留
            boundaries.append(True)
    
    # 添加与已处理区域不相交的约束
    for i, r1 in enumerate(sorted_regions):
        for r2 in processed_regions:
            # 如果区域可能相交，添加约束防止合并
            overlap = get_region_overlap(r1, r2)
            if overlap:
                # 找到包含这个区域的所有可能合并边界
                for j in range(len(boundaries)):
                    if j < i and not isinstance(boundaries[j], bool):
                        # 保留这个边界（防止向左合并）
                        solver.add(boundaries[j])
                    if j >= i and j < len(boundaries) and not isinstance(boundaries[j], bool):
                        # 保留这个边界（防止向右合并）
                        solver.add(boundaries[j])
    
    # 目标：最小化保留的边界数（最大化合并）
    for var in boundaries:
        if not isinstance(var, bool):
            solver.add_soft(z3.Not(var))  # 软约束：尽量不保留边界
    
    # 求解
    if solver.check() == z3.sat:
        model = solver.model()
        
        # 根据求解结果合并区域
        result = []
        start_idx = 0
        
        for i, var in enumerate(boundaries):
            keep_boundary = True
            if isinstance(var, bool):
                keep_boundary = var
            else:
                keep_boundary = z3.is_true(model[var])
            
            if keep_boundary:
                # 保留边界，合并之前的区域
                if start_idx <= i:
                    merged_region = merge_region_sequence(sorted_regions[start_idx:i+1])
                    result.append(merged_region)
                start_idx = i + 1
        
        # 处理最后一组
        if start_idx < len(sorted_regions):
            merged_region = merge_region_sequence(sorted_regions[start_idx:])
            result.append(merged_region)
        
        return result
    else:
        # 求解失败，返回原始区域
        return regions

def merge_region_sequence(regions):
    """
    合并一个连续的区域序列
    
    参数:
    regions: 要合并的区域序列，已按下界排序
    
    返回:
    合并后的单个区域
    """
    if not regions:
        return None
    
    if len(regions) == 1:
        return regions[0]
    
    # 合并区域：取第一个区域的下界和最后一个区域的上界
    lower, _, lower_closed, _ = regions[0]
    _, upper, _, upper_closed = regions[-1]
    
    return (lower, upper, lower_closed, upper_closed)

def visualize_transitions_with_graphviz(optimized_transitions, accepting_colors, output_file, alphabet=None, sub_idx=None):
    """
    使用Graphviz可视化优化后的转移关系
    
    参数:
    optimized_transitions: 优化后的转移关系字典，格式为 {(color_from, symbol): {color_to: [regions]}}
    accepting_colors: 接受颜色的列表
    output_file: 输出文件名（不含扩展名）
    alphabet: 字母表映射，用于将数字转为符号
    sub_idx: 子DRTA的索引
    
    返回:
    无，直接生成图像文件
    """
    try:
        import graphviz
    except ImportError:
        print("请先安装graphviz库: pip install graphviz")
        return
    
    # 创建有向图
    title = f'子DRTA {sub_idx} 优化后的转移关系' if sub_idx is not None else '优化后的转移关系'
    dot = graphviz.Digraph(comment=title, format='png')
    dot.attr(rankdir='LR')  # 从左到右的布局
    
    # 收集所有状态（颜色）
    all_states = set()
    for (color_from, _), target_dict in optimized_transitions.items():
        all_states.add(color_from)
        for color_to in target_dict.keys():
            all_states.add(color_to)
    
    # 添加节点
    for state in sorted(all_states):
        # 设置节点属性
        node_attrs = {
            'shape': 'circle',
            'style': 'filled',
            'fillcolor': 'white',
            'fontname': 'SimHei'  # 使用黑体显示中文
        }
        
        # 接受状态使用双圆圈
        if state in accepting_colors:
            node_attrs['shape'] = 'doublecircle'
            node_attrs['fillcolor'] = 'lightgreen'
        
        dot.node(f'q{state}', f'q{state}', **node_attrs)
    
    # 添加边
    for (color_from, symbol), target_dict in sorted(optimized_transitions.items()):
        # 将数字转为符号（如果提供了字母表）
        symbol_str = symbol
        if alphabet is not None:
            # 反向查找字母表，获取与symbol对应的符号
            for sym, sym_id in alphabet.items():
                if str(sym_id) == str(symbol):
                    symbol_str = sym
                    break
        
        for color_to, regions in sorted(target_dict.items()):
            # 格式化区域
            region_strs = []
            for region in regions:
                region_str = format_region(region)
                region_strs.append(region_str)
            
            # 多个区域使用并集符号连接
            region_label = " ∪ ".join(region_strs)
            
            # 边的标签
            edge_label = f"{symbol_str}/{region_label}"
            
            # 添加边
            dot.edge(f'q{color_from}', f'q{color_to}', label=edge_label, fontname='SimHei')
    
    # 渲染图像
    try:
        dot.render(output_file, view=True)
        print(f"可视化图像已保存到 {output_file}.png")
    except Exception as e:
        print(f"生成图像时出错: {e}")
        # 尝试保存为DOT文件
        try:
            dot.save(f"{output_file}.dot")
            print(f"由于无法渲染图像，已保存DOT文件到 {output_file}.dot")
        except:
            print("无法保存DOT文件")

def visualize_raw_transitions(transitions, accepting_colors, alphabet, output_file, sub_idx=None):
    """
    使用Graphviz可视化优化前的原始转移关系
    
    参数:
    transitions: 转移关系列表，每个元素是转移变量名称
    accepting_colors: 接受颜色的列表
    alphabet: 字母表映射，用于将数字转为符号
    output_file: 输出文件名（不含扩展名）
    sub_idx: 子DRTA的索引
    
    返回:
    无，直接生成图像文件
    """
    try:
        import graphviz
    except ImportError:
        print("请先安装graphviz库: pip install graphviz")
        return
    
    # 创建有向图
    title = f'子DRTA {sub_idx} 原始转移关系' if sub_idx is not None else '原始转移关系'
    dot = graphviz.Digraph(comment=title, format='png')
    dot.attr(rankdir='LR')  # 从左到右的布局
    
    # 解析转移关系
    parsed_transitions = []
    for trans in transitions:
        parts = trans.split('_')
        if len(parts) >= 6:  # trans_sub_idx_symbol_region_color1_color2
            symbol_id = parts[2]
            # 区域可能包含下划线，需要特殊处理
            region_str = '_'.join(parts[3:-2])
            color_from = int(parts[-2])
            color_to = int(parts[-1])
            
            # 将数字转为符号（如果可能）
            symbol_str = symbol_id
            for sym, sym_id in alphabet.items():
                if str(sym_id) == str(symbol_id):
                    symbol_str = sym
                    break
            
            parsed_transitions.append({
                'symbol': symbol_str,
                'region_str': region_str,
                'color_from': color_from,
                'color_to': color_to,
                'orig_trans': trans
            })
    
    # 收集所有状态（颜色）
    all_states = set()
    for trans in parsed_transitions:
        all_states.add(trans['color_from'])
        all_states.add(trans['color_to'])
    
    # 添加节点
    for state in sorted(all_states):
        # 设置节点属性
        node_attrs = {
            'shape': 'circle',
            'style': 'filled',
            'fillcolor': 'white',
            'fontname': 'SimHei'  # 使用黑体显示中文
        }
        
        # 接受状态使用双圆圈
        if state in accepting_colors:
            node_attrs['shape'] = 'doublecircle'
            node_attrs['fillcolor'] = 'lightgreen'
        
        dot.node(f'q{state}', f'q{state}', **node_attrs)
    
    # 添加边
    # 为同一对起点和终点的多个转移创建字典
    edge_labels = {}
    for trans in parsed_transitions:
        key = (trans['color_from'], trans['color_to'])
        if key not in edge_labels:
            edge_labels[key] = []
        
        edge_label = f"{trans['symbol']}/{trans['region_str']}"
        edge_labels[key].append(edge_label)
    
    # 添加边，合并同一对起点和终点的多个标签
    for (from_state, to_state), labels in edge_labels.items():
        combined_label = "\n".join(labels)
        dot.edge(f'q{from_state}', f'q{to_state}', label=combined_label, fontname='SimHei')
    
    # 渲染图像
    try:
        dot.render(output_file, view=True)
        print(f"原始转移关系可视化图像已保存到 {output_file}.png")
    except Exception as e:
        print(f"生成原始转移关系图像时出错: {e}")
        # 尝试保存为DOT文件
        try:
            dot.save(f"{output_file}.dot")
            print(f"由于无法渲染图像，已保存DOT文件到 {output_file}.dot")
        except:
            print("无法保存DOT文件")

def create_simple_tdrta():
    """
    创建一个简单的TDRTA用于测试
    
    返回:
    一个简单的TDRTA实例
    """
    print("创建简单的TDRTA实例...")
    
    # 创建一个简单的正例和负例集合
    # positive_samples = [
    #     [('a', 1)],                     # 接受a/1
    #     [('a', 2.5), ('b', 2)]          # 接受a/1.5 -> b/2
    # ]
    
    # negative_samples = [
    #     [('b', 1)],                     # 拒绝b/1
    #     [('a', 3)]                      # 拒绝a/3
    # ]
        # 示例正例集合
    positive_samples = [
        [('a', 1)],
        [('a', 1.3), ('b', 5.2), ('b', 1)],
        [('a', 2.7), ('c', 2.4)],
    ]
    
    # 示例负例集合
    negative_samples = [
        [('a', 2.2), ('a', 2.4)],
        [('b', 1), ('a', 3.6)]
    ]
    # positive_samples = [
    #     [('a', 1.1)],
    #     [('a', 1.3), ('b', 8.2), ('b', 1)]
    # ]
    
    # negative_samples = [
    #     [('a', 1.9), ('a', 2.4)],
    #     [('b', 1), ('a', 3.6)]
    # ]
    # 使用build_min_3rta创建TDRTA
    min_3rta, drta = build_min_3rta(positive_samples, negative_samples)
    
    # 打印TDRTA信息
    print("\n创建的TDRTA信息:")
    print(f"节点数量: {len(drta.nodes)}")
    print(f"接受状态: {drta.accepting}")
    print(f"拒绝状态: {drta.rejecting}")
    print(f"字母表: {drta.alphabet}")
    
    # 打印边信息
    print("\n边信息:")
    for (source, target, key), (symbol_id, region_str) in drta.edge_labels.items():
        symbol = [k for k, v in drta.alphabet.items() if v == symbol_id][0]
        print(f"边 ({source} -> {target}): 符号={symbol}, 区域={region_str}")
    
    return drta

def main():
    tdrta = create_simple_tdrta()
    
    # 分解参数: 2个子DRTA，状态数分别为2和3
    sizes = (2,)
    
    # 创建分解编码器
    encoding = EncodingDecomposed(tdrta, sizes)
    
    # 生成约束并求解
    result, model = encoding.generate_clauses()
    
    if result == z3.sat:
        print("\n求解成功！找到满足约束的解:")
        
        # 处理各个子DRTA
        for sub_idx in range(encoding.n_sub_drtas):
            n_colors = sizes[sub_idx]
            
            print(f"\n===== 子DRTA {sub_idx} (状态数 = {n_colors}) =====")
            
            # 收集节点颜色分配
            node_colors = {}
            for n in tdrta.nodes:
                colors = []
                for c in range(n_colors):
                    var_name = f"node_{sub_idx}_{n}_color_{c}"
                    if var_name in encoding.variables and model[encoding.variables[var_name]]:
                        colors.append(c)
                if colors:
                    node_colors[n] = colors
            
            print("\n节点颜色分配:")
            for n, colors in node_colors.items():
                node_type = ""
                if n in tdrta.accepting:
                    node_type = " (接受状态)"
                elif n in tdrta.rejecting:
                    node_type = " (拒绝状态)"
                elif n == 0:
                    node_type = " (根节点)"
                print(f"节点 {n}{node_type}: 颜色 = {colors}")
            
            # 收集颜色接受状态
            accepting_colors = set()
            for c in range(n_colors):
                var_name = f"accepting_{sub_idx}_{c}"
                if var_name in encoding.variables and model[encoding.variables[var_name]]:
                    accepting_colors.add(c)
            
            print("\n颜色接受状态:")
            for c in range(n_colors):
                status = "接受" if c in accepting_colors else "拒绝"
                print(f"颜色 {c}: {status}")
            
            # 收集转移关系
            transitions = []
            for var_name, var in encoding.variables.items():
                if var_name.startswith(f"trans_{sub_idx}_") and model[var]:
                    transitions.append(var_name)
            
            print("\n转移关系:")
            if transitions:
                for trans in transitions:
                    print(f"{trans} = True")
                
                # 可视化优化前的转移关系
                print(f"\n正在生成子DRTA {sub_idx} 优化前的转移关系可视化图像...")
                visualize_raw_transitions(transitions, accepting_colors, tdrta.alphabet, 
                                        f"sub_drta_{sub_idx}_raw_visualization", sub_idx)
                
                # 优化转移关系
                optimized_transitions = optimize_transitions_for_sub_drta(transitions, sub_idx)
                
                # 总结优化结果
                print(f"\n子DRTA {sub_idx} 优化后的自动机规模:")
                state_count = n_colors
                transition_count = 0
                
                for (color_from, symbol), target_regions in optimized_transitions.items():
                    for color_to, regions in target_regions.items():
                        transition_count += len(regions)
                
                print(f"状态数: {state_count}")
                print(f"转移数: {transition_count}")
                
                # 可视化优化后的转移关系
                print(f"\n正在生成子DRTA {sub_idx} 优化后的转移关系可视化图像...")
                visualize_transitions_with_graphviz(optimized_transitions, accepting_colors, 
                                                  f"sub_drta_{sub_idx}_optimized_visualization", 
                                                  tdrta.alphabet, sub_idx)
                
                # 以trans_symbol_region_from_to = True的形式输出优化后的转移关系
                print(f"\n子DRTA {sub_idx} 优化后的转移关系（以trans_symbol_region_from_to形式表示）:")
                for (color_from, symbol), target_regions in optimized_transitions.items():
                    for color_to, regions in target_regions.items():
                        for region in regions:
                            # 确保0作为下界时使用开区间
                            lower, upper, lower_closed, upper_closed = region
                            if lower == 0:
                                lower_closed = False  # 确保0是开区间
                            
                            # 构造区域字符串
                            region_str = format_region_for_trans((lower, upper, lower_closed, upper_closed))
                            
                            # 输出转移
                            trans_str = f"trans_{sub_idx}_{symbol}_{region_str}_{color_from}_{color_to}"
                            print(f"  {trans_str} = True")
            else:
                print("没有找到为True的转移变量")
    else:
        print("未能找到满足所有约束的解。")

if __name__ == "__main__":
    main() 