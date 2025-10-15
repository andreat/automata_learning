from itertools import chain, combinations
from typing import Any, Callable, Iterable, Literal, Optional, Union
from functools import partial
import attr
import networkx as nx
import funcy as fn
from bidict import bidict
from DRTA import DRTA
import time
from Min3RTA import Min3RTA, build_min_3rta, TDRTA
import z3
from z3 import *
import heapq
from Encoding import Encoding
from Encoding_decomposed import EncodingDecomposed
import math

Bounds = tuple[Optional[int], Optional[int]]
Word = list[Any]

# 添加结果类定义来保存TDRTA和字母表
@attr.s
class ModelResult:
    codec = attr.ib()
    model = attr.ib()
    tdrta = attr.ib(default=None)
    alphabet = attr.ib(default=None)
    min_3rta = attr.ib(default=None)  # 保存Min3RTA对象，用于可视化

# ====== 依赖函数（从test_encoding_decomposed.py复制） ======
def parse_region(region_str):
    region_str = region_str.replace(" ", "")
    lower_closed = region_str.startswith("[")
    upper_closed = region_str.endswith("]")
    inner_str = region_str[1:-1]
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
    lower = max(r1[0], r2[0])
    upper = min(r1[1], r2[1])
    lower_closed = (r1[2] if lower == r1[0] else False) and (r2[2] if lower == r2[0] else False)
    upper_closed = (r1[3] if upper == r1[1] else False) and (r2[3] if upper == r2[1] else False)
    if lower < upper or (lower == upper and lower_closed and upper_closed):
        return (lower, upper, lower_closed, upper_closed)
    else:
        return None

def format_region(region):
    lower, upper, lower_closed, upper_closed = region
    if lower == 0:
        lower_closed = False
    if lower == upper:
        return f"[{lower}]" if lower_closed and upper_closed else "∅"
    if lower == 0:
        lower_str = "0"
    elif lower == float('-inf'):
        lower_str = "-∞"
    else:
        lower_str = str(lower)
    if upper == float('inf'):
        upper_str = "∞"
    else:
        upper_str = str(upper)
    left_bracket = "[" if lower_closed else "("
    right_bracket = "]" if upper_closed else ")"
    return f"{left_bracket}{lower_str}, {upper_str}{right_bracket}"

def format_region_for_trans(region):
    lower, upper, lower_closed, upper_closed = region
    if lower == 0:
        lower_closed = False
    if lower == upper and lower_closed and upper_closed:
        return f"[{lower}]"
    left_bracket = "[" if lower_closed else "("
    right_bracket = "]" if upper_closed else ")"
    lower_str = str(lower) if lower != float('-inf') else "-inf"
    upper_str = str(upper) if upper != float('inf') else "inf"
    return f"{left_bracket}{lower_str}, {upper_str}{right_bracket}"

def format_regions(regions):
    if not regions:
        return "∅"
    return " ∪ ".join(format_region(r) for r in regions)

def find_gaps(regions):
    if not regions:
        return [(0, float('inf'), True, False)]
    gaps = []
    if regions[0][0] > 0:
        gaps.append((0, regions[0][0], True, not regions[0][2]))
    for i in range(len(regions) - 1):
        current_upper = regions[i][1]
        next_lower = regions[i+1][0]
        if current_upper < next_lower or (current_upper == next_lower and not (regions[i][3] and regions[i+1][2])):
            gaps.append((current_upper, next_lower, not regions[i][3], not regions[i+1][2]))
    if regions[-1][1] != float('inf'):
        gaps.append((regions[-1][1], float('inf'), not regions[-1][3], False))
    return gaps

def fill_gaps_in_regions(optimized_regions, gaps):
    if not gaps:
        return
    if not optimized_regions:
        return
    target_colors = sorted(optimized_regions.keys(), key=lambda c: len(optimized_regions[c]))
    for gap in gaps:
        gap_lower, gap_upper = gap[0], gap[1]
        gap_lower_closed, gap_upper_closed = gap[2], gap[3]
        if gap_lower == gap_upper and not gap_lower_closed and not gap_upper_closed:
            continue
        color_matches = {}
        for color, regions in optimized_regions.items():
            for region in regions:
                region_lower, region_upper = region[0], region[1]
                region_lower_closed, region_upper_closed = region[2], region[3]
                lower_match = False
                if region_upper == gap_lower:
                    if region_upper_closed or gap_lower_closed:
                        lower_match = True
                upper_match = False
                if region_lower == gap_upper:
                    if region_lower_closed or gap_upper_closed:
                        upper_match = True
                match_score = 0
                if lower_match:
                    match_score += 2
                if upper_match:
                    match_score += 1
                if match_score > 0:
                    if color not in color_matches or match_score > color_matches[color]:
                        color_matches[color] = match_score
        best_color = None
        best_score = -1
        for color, score in color_matches.items():
            if score > best_score:
                best_score = score
                best_color = color
            elif score == best_score and len(optimized_regions[color]) < len(optimized_regions[best_color]):
                best_color = color
        if best_color is None:
            min_distance = float('inf')
            for color, regions in optimized_regions.items():
                for region in regions:
                    region_lower, region_upper = region[0], region[1]
                    if gap_upper <= region_lower:
                        distance = region_lower - gap_upper
                    elif gap_lower >= region_upper:
                        distance = gap_lower - region_upper
                    else:
                        distance = 0
                    if distance < min_distance:
                        min_distance = distance
                        best_color = color
            if best_color is None:
                best_color = target_colors[0]
        print(f"    将空隙 {format_region(gap)} 分配给目标颜色 {best_color}")
        optimized_regions[best_color].append(gap)
        optimized_regions[best_color] = sorted(optimized_regions[best_color], key=lambda r: (r[0], 0 if r[2] else 1))
        merge_adjacent_regions(optimized_regions[best_color])

def merge_adjacent_regions(regions):
    if len(regions) <= 1:
        return
    i = 0
    while i < len(regions) - 1:
        r1 = regions[i]
        r2 = regions[i + 1]
        lower1, upper1, lower1_closed, upper1_closed = r1
        lower2, upper2, lower2_closed, upper2_closed = r2
        can_merge = False
        if lower2 < upper1:
            can_merge = True
        elif lower2 == upper1 and (upper1_closed or lower2_closed):
            can_merge = True
        elif abs(lower2 - upper1) < 1e-10:
            can_merge = True
        if can_merge:
            new_lower = min(lower1, lower2)
            new_upper = max(upper1, upper2)
            new_lower_closed = lower1_closed if new_lower == lower1 else lower2_closed
            new_upper_closed = upper1_closed if new_upper == upper1 else upper2_closed
            if lower1 == lower2:
                new_lower_closed = lower1_closed or lower2_closed
            if upper1 == upper2:
                new_upper_closed = upper1_closed or upper2_closed
            merged = (new_lower, new_upper, new_lower_closed, new_upper_closed)
            regions[i] = merged
            regions.pop(i + 1)
        else:
            i += 1

def optimize_transitions_for_sub_drta(transitions, sub_idx):
    print(f"\n优化子DRTA {sub_idx} 的转移关系:")
    parsed_transitions = []
    for trans in transitions:
        parts = trans.split('_')
        if len(parts) >= 6:
            symbol = parts[2]
            region_str = '_'.join(parts[3:-2])
            color_from = int(parts[-2])
            color_to = int(parts[-1])
            region = parse_region(region_str)
            if region:
                parsed_transitions.append({
                    'symbol': symbol,
                    'region': region[0],
                    'region_str': region_str,
                    'color_from': color_from,
                    'color_to': color_to,
                    'orig_trans': trans
                })
    transitions_by_source = {}
    for trans in parsed_transitions:
        key = (trans['color_from'], trans['symbol'])
        if key not in transitions_by_source:
            transitions_by_source[key] = []
        transitions_by_source[key].append(trans)
    all_optimized_transitions = {}
    for (color_from, symbol), trans_group in transitions_by_source.items():
        print(f"\n从颜色{color_from}通过符号{symbol}的转移:")
        for trans in trans_group:
            print(f"  原始: {trans['orig_trans']}: 区域 = {trans['region_str']}")
        by_target = {}
        for trans in trans_group:
            color_to = trans['color_to']
            if color_to not in by_target:
                by_target[color_to] = []
            by_target[color_to].append(trans)
        if len(by_target) == 1:
            color_to = list(by_target.keys())[0]
            extended_region = (0, float('inf'), False, False)
            print(f"  规则2: 单个目标颜色，将区域扩展到(0, ∞): {format_region(extended_region)}")
            optimized_regions = {color_to: [extended_region]}
        else:
            print("  规则3: 使用求解器找到最佳合并方案")
            for color_to in by_target:
                by_target[color_to] = sorted([t['region'] for t in by_target[color_to]], key=lambda r: (r[0], 0 if r[2] else 1))
            optimized_regions = optimize_regions_with_solver(by_target)
            for color_to, regions in optimized_regions.items():
                print(f"  目标颜色 {color_to} 优化后的区域: {format_regions(regions)}")
        all_regions = []
        for regions in optimized_regions.values():
            all_regions.extend(regions)
        has_overlap = False
        for i in range(len(all_regions)):
            for j in range(i+1, len(all_regions)):
                overlap = get_region_overlap(all_regions[i], all_regions[j])
                if overlap:
                    has_overlap = True
                    print(f"  警告: 区域 {format_region(all_regions[i])} 和 {format_region(all_regions[j])} 相交: {format_region(overlap)}")
        if not has_overlap:
            print("  不同区域不相交，满足确定性要求")
        all_regions.sort(key=lambda r: (r[0], 0 if r[2] else 1))
        gaps = find_gaps(all_regions)
        valid_gaps = [gap for gap in gaps if not (gap[0] == gap[1] and (not gap[2] or not gap[3]))]
        if valid_gaps:
            print("  区域的并集不覆盖整个正实数轴，存在以下空隙:")
            for gap in valid_gaps:
                print(f"    {format_region(gap)}")
            print("  正在填补空隙以覆盖整个正实数轴...")
            fill_gaps_in_regions(optimized_regions, valid_gaps)
            all_regions = []
            for regions in optimized_regions.values():
                all_regions.extend(regions)
            all_regions.sort(key=lambda r: (r[0], 0 if r[2] else 1))
            remaining_gaps = find_gaps(all_regions)
            valid_remaining_gaps = [gap for gap in remaining_gaps if not (gap[0] == gap[1] and (not gap[2] or not gap[3]))]
            if valid_remaining_gaps:
                print("  警告: 空隙填补后仍有未覆盖区域:")
                for gap in valid_remaining_gaps:
                    print(f"    {format_region(gap)}")
            else:
                print("  空隙已成功填补，区域的并集覆盖整个正实数轴")
        else:
            print("  区域的并集覆盖整个正实数轴，满足完备性要求")
        key = (color_from, symbol)
        all_optimized_transitions[key] = optimized_regions
    print(f"\n子DRTA {sub_idx} 最终优化后的转移关系:")
    for (color_from, symbol), target_regions in all_optimized_transitions.items():
        print(f"\n颜色{color_from}通过符号{symbol}的转移:")
        for color_to, regions in target_regions.items():
            print(f"  到颜色{color_to}: {format_regions(regions)}")
    return all_optimized_transitions

def optimize_regions_with_solver(by_target):
    optimized = {}
    target_colors = sorted(by_target.keys(), key=lambda c: len(by_target[c]))
    processed_regions = []
    for color_to in target_colors:
        regions = by_target[color_to]
        if len(regions) <= 1:
            optimized[color_to] = regions
            processed_regions.extend(regions)
            continue
        merged = try_merge_regions(regions, processed_regions)
        optimized[color_to] = merged
        processed_regions.extend(merged)
    return optimized

def try_merge_regions(regions, processed_regions):
    if len(regions) <= 1:
        return regions
    sorted_regions = sorted(regions, key=lambda r: (r[0], 0 if r[2] else 1))
    solver = z3.Optimize()
    boundaries = []
    for i in range(len(sorted_regions) - 1):
        r1 = sorted_regions[i]
        r2 = sorted_regions[i+1]
        if r1[1] == r2[0] and (r1[3] or r2[2]):
            var = z3.Bool(f"boundary_{i}")
            boundaries.append(var)
        else:
            boundaries.append(True)
    for i, r1 in enumerate(sorted_regions):
        for r2 in processed_regions:
            overlap = get_region_overlap(r1, r2)
            if overlap:
                for j in range(len(boundaries)):
                    if j < i and not isinstance(boundaries[j], bool):
                        solver.add(boundaries[j])
                    if j >= i and j < len(boundaries) and not isinstance(boundaries[j], bool):
                        solver.add(boundaries[j])
    for var in boundaries:
        if not isinstance(var, bool):
            solver.add_soft(z3.Not(var))
    if solver.check() == z3.sat:
        model = solver.model()
        result = []
        start_idx = 0
        for i, var in enumerate(boundaries):
            keep_boundary = True
            if isinstance(var, bool):
                keep_boundary = var
            else:
                keep_boundary = z3.is_true(model[var])
            if keep_boundary:
                if start_idx <= i:
                    merged_region = merge_region_sequence(sorted_regions[start_idx:i+1])
                    result.append(merged_region)
                start_idx = i + 1
        if start_idx < len(sorted_regions):
            merged_region = merge_region_sequence(sorted_regions[start_idx:])
            result.append(merged_region)
        return result
    else:
        return regions

def merge_region_sequence(regions):
    if not regions:
        return None
    if len(regions) == 1:
        return regions[0]
    lower, _, lower_closed, _ = regions[0]
    _, upper, _, upper_closed = regions[-1]
    return (lower, upper, lower_closed, upper_closed)

def visualize_transitions_with_graphviz(optimized_transitions, accepting_colors, output_file, alphabet=None, sub_idx=None):
    try:
        import graphviz
    except ImportError:
        print("请先安装graphviz库: pip install graphviz")
        return
    title = f'子DRTA {sub_idx} 优化后的转移关系' if sub_idx is not None else '优化后的转移关系'
    dot = graphviz.Digraph(comment=title, format='png')
    dot.attr(rankdir='LR')
    all_states = set()
    for (color_from, _), target_dict in optimized_transitions.items():
        all_states.add(color_from)
        for color_to in target_dict.keys():
            all_states.add(color_to)
    for state in sorted(all_states):
        node_attrs = {
            'shape': 'circle',
            'style': 'filled',
            'fillcolor': 'white',
            'fontname': 'SimHei'
        }
        if state in accepting_colors:
            node_attrs['shape'] = 'doublecircle'
            node_attrs['fillcolor'] = 'lightgreen'
        dot.node(f'q{state}', f'q{state}', **node_attrs)
    for (color_from, symbol), target_dict in sorted(optimized_transitions.items()):
        symbol_str = symbol
        if alphabet is not None:
            for sym, sym_id in alphabet.items():
                if str(sym_id) == str(symbol):
                    symbol_str = sym
                    break
        for color_to, regions in sorted(target_dict.items()):
            region_strs = []
            for region in regions:
                region_str = format_region(region)
                region_strs.append(region_str)
            region_label = " ∪ ".join(region_strs)
            edge_label = f"{symbol_str}/{region_label}"
            dot.edge(f'q{color_from}', f'q{color_to}', label=edge_label, fontname='SimHei')
    try:
        dot.render(output_file, view=True)
        print(f"可视化图像已保存到 {output_file}.png")
    except Exception as e:
        print(f"生成图像时出错: {e}")
        try:
            dot.save(f"{output_file}.dot")
            print(f"由于无法渲染图像，已保存DOT文件到 {output_file}.dot")
        except:
            print("无法保存DOT文件")

def visualize_raw_transitions(transitions, accepting_colors, alphabet, output_file, sub_idx=None):
    try:
        import graphviz
    except ImportError:
        print("请先安装graphviz库: pip install graphviz")
        return
    title = f'子DRTA {sub_idx} 原始转移关系' if sub_idx is not None else '原始转移关系'
    dot = graphviz.Digraph(comment=title, format='png')
    dot.attr(rankdir='LR')
    parsed_transitions = []
    for trans in transitions:
        parts = trans.split('_')
        if len(parts) >= 6:
            symbol_id = parts[2]
            region_str = '_'.join(parts[3:-2])
            color_from = int(parts[-2])
            color_to = int(parts[-1])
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
    all_states = set()
    for trans in parsed_transitions:
        all_states.add(trans['color_from'])
        all_states.add(trans['color_to'])
    for state in sorted(all_states):
        node_attrs = {
            'shape': 'circle',
            'style': 'filled',
            'fillcolor': 'white',
            'fontname': 'SimHei'
        }
        if state in accepting_colors:
            node_attrs['shape'] = 'doublecircle'
            node_attrs['fillcolor'] = 'lightgreen'
        dot.node(f'q{state}', f'q{state}', **node_attrs)
    edge_labels = {}
    for trans in parsed_transitions:
        key = (trans['color_from'], trans['color_to'])
        if key not in edge_labels:
            edge_labels[key] = []
        edge_label = f"{trans['symbol']}/{trans['region_str']}"
        edge_labels[key].append(edge_label)
    for (from_state, to_state), labels in edge_labels.items():
        combined_label = "\n".join(labels)
        dot.edge(f'q{from_state}', f'q{to_state}', label=combined_label, fontname='SimHei')
    try:
        dot.render(output_file, view=True)
        print(f"原始转移关系可视化图像已保存到 {output_file}.png")
    except Exception as e:
        print(f"生成原始转移关系图像时出错: {e}")
        try:
            dot.save(f"{output_file}.dot")
            print(f"由于无法渲染图像，已保存DOT文件到 {output_file}.dot")
        except:
            print("无法保存DOT文件")

# ====== 主流程分析与可视化函数 ======
def analyze_decomposed_model(tdrta, sizes):
    encoding = EncodingDecomposed(tdrta, sizes)
    result, model = encoding.generate_clauses()
    if result == z3.sat:
        print("\n求解成功！找到满足约束的解:")
        for sub_idx in range(encoding.n_sub_drtas):
            n_colors = sizes[sub_idx]
            print(f"\n===== 子DRTA {sub_idx} (状态数 = {n_colors}) =====")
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
            accepting_colors = set()
            for c in range(n_colors):
                var_name = f"accepting_{sub_idx}_{c}"
                if var_name in encoding.variables and model[encoding.variables[var_name]]:
                    accepting_colors.add(c)
            print("\n颜色接受状态:")
            for c in range(n_colors):
                status = "接受" if c in accepting_colors else "拒绝"
                print(f"颜色 {c}: {status}")
            transitions = []
            for var_name, var in encoding.variables.items():
                if var_name.startswith(f"trans_{sub_idx}_") and model[var]:
                    transitions.append(var_name)
            print("\n转移关系:")
            if transitions:
                for trans in transitions:
                    print(f"{trans} = True")
                print(f"\n正在生成子DRTA {sub_idx} 优化前的转移关系可视化图像...")
                visualize_raw_transitions(transitions, accepting_colors, tdrta.alphabet, \
                                         f"sub_drta_{sub_idx}_raw_visualization", sub_idx)
                optimized_transitions = optimize_transitions_for_sub_drta(transitions, sub_idx)
                print(f"\n子DRTA {sub_idx} 优化后的自动机规模:")
                state_count = n_colors
                transition_count = 0
                for (color_from, symbol), target_regions in optimized_transitions.items():
                    for color_to, regions in target_regions.items():
                        transition_count += len(regions)
                print(f"状态数: {state_count}")
                print(f"转移数: {transition_count}")
                print(f"\n正在生成子DRTA {sub_idx} 优化后的转移关系可视化图像...")
                visualize_transitions_with_graphviz(optimized_transitions, accepting_colors, \
                                                    f"sub_drta_{sub_idx}_optimized_visualization", \
                                                    tdrta.alphabet, sub_idx)
                print(f"\n子DRTA {sub_idx} 优化后的转移关系（以trans_symbol_region_from_to形式表示）:")
                for (color_from, symbol), target_regions in optimized_transitions.items():
                    for color_to, regions in target_regions.items():
                        for region in regions:
                            lower, upper, lower_closed, upper_closed = region
                            if lower == 0:
                                lower_closed = False
                            region_str = format_region_for_trans((lower, upper, lower_closed, upper_closed))
                            trans_str = f"trans_{sub_idx}_{symbol}_{region_str}_{color_from}_{color_to}"
                            print(f"  {trans_str} = True")
            else:
                print("没有找到为True的转移变量")
        return True
    else:
        print("未能找到满足所有约束的解。")
        return False

# ====== 修改min_state_min_3drta，动态调用分析流程 ======
def min_state_min_3drta(gen_models,
                        tdrta,
                        num_drtas: int,
                        min_size: int = 1,
                        max_size: int | None = None,
                        upperbound: int | None = None,
                        allow_unminimized: bool = False):
    n_states = 2
    while True:
        drta_combinations = compute_drta_sizes_optimized(n_states, 2, num_drtas)
        sizes_list = [tuple(combo) for combo in drta_combinations]
        for sizes in sizes_list:
            print(f'尝试sizes: {sizes}')
            found = analyze_decomposed_model(tdrta, sizes)
            if found:
                print(f'找到可行解，sizes={sizes}')
                return sizes
        n_states += 1

def find_decomposed_drtas(
        accepting: list[Word],
        rejecting: list[Word],
        n_drtas: int,
        solver_fact: Any,
        extra_clauses: Any,
        bounds: Bounds = (None, None),
        alphabet: frozenset = None,
        allow_unminimized: bool = False,
        decompose_via: str = "conjunction") -> Iterable[DRTA]:
    """Finds all decomposed drta combinations that are consistent with the
    labeled examples.

    Here decomposed means that the language is represented by a tuple of
    drtas. By default, the type of decomposition is via "conjunction", i.e.,
    all drtas needing accept accepting words and at least one rejecting a
    rejecting word. Setting decompose_via = "disjunction" results means
    that at least one drta needs to accept accepting worlds and all need to
    reject rejecting words.

    Inputs:
      - accepting: A sequence of "words" to be accepted.
      - rejecting: A sequence of "words" to be rejected.
      - n_drtas: Number of drtas to search conjunction over.
      - solver: A py-sat API compatible object for solving CNF SAT queries.
      - bounds: drta size range (inclusive) to restrict search to, e.g.,
                - (None, 10): drta can have as most 10 states.
                - (2, None): drta must have at least 2 states.
                - (2, 10):  drta must have between 2 and 10 states.
                - (None, None): No constraints (default).
      - extra_clauses: Optional user defined additional clauses to add
          for a given codec (encoding of size k drta).
      - order_by_stutter: Order drta by number of self loop transitions.
      - alphabet: Optionally specify the alphabet the drta should be over.
      - allow_unminimized: Continue after all minimized (equiv
          states merges) have been enumerated.
      - decompose_via: How to interpret decomposition. Either
        "conjunction" (intersection) or "disjunction" (union).

    Returns:
      An iterable of decomposed drtas consistent with accepting and rejecting.
    """
    if decompose_via == "disjunction":
        # Disjunctions implemented via de morgan's law.
        # Swap accepting/rejecting to learn conjunction of negated drtas.
        accepting, rejecting = rejecting, accepting
    elif decompose_via != "conjunction":
        raise NotImplementedError("Unsupported decomposition_type")
    print(solver_fact)
    model_results = find_models(accepting=accepting,
                          rejecting=rejecting,
                          n_drtas=n_drtas,
                          solver_fact=solver_fact,
                          extra_clauses=extra_clauses,
                          bounds=bounds,
                          alphabet=alphabet)
    
    # 从ModelResult对象中提取数据并解释模型
    gen_drtas_with_data = []
    for result in model_results:
        # 解释模型
        drtas = result.codec.interpret_model(result.model)
        
        # 应用DeMorgan变换（如果需要）
        if decompose_via == "disjunction":
            drtas = tuple(~d for d in drtas)
        
        # 将TDRTA和字母表与解释后的DRTA一起返回
        enriched_result = (drtas, result.tdrta, result.alphabet)
        gen_drtas_with_data.append(enriched_result)
    
    return gen_drtas_with_data

def find_models(
        accepting: list[Word],
        rejecting: list[Word],
        n_drtas: int,
        solver_fact,
        extra_clauses: Any,
        bounds: Bounds = (None, None),
        alphabet: frozenset = None,
        allow_unminimized: bool = False
        , sym_mode=None, num_drtas=None):
    # Convert to hashable words.
    accepting = list(map(tuple, accepting))
    rejecting = list(map(tuple, rejecting))

    if set(accepting) & set(rejecting):
        return
    elif len(accepting) == len(rejecting) == 0:
        if not alphabet:
            raise ValueError('Need examples or an alphabet!')
        return

    # 调用Min3RTA.py中的函数生成TDRTA
    # 将元组格式转换回Min3RTA期望的样本格式
    positive_samples = [list(sample) for sample in accepting]
    negative_samples = [list(sample) for sample in rejecting]
    
    print(f"正例样本数量: {len(positive_samples)}")
    print(f"负例样本数量: {len(negative_samples)}")
    
    # 构建Min3RTA和TDRTA
    min_3rta, tdrta = build_min_3rta(positive_samples, negative_samples)
    
    min_3rta.print_automaton()
    
    # 可视化最小化3RTA
    print("\n开始可视化最小化3RTA自动机...")
    min_3rta.visualize_as_graphviz("min_3rta_automaton")
    
    # 提取字母表
    extracted_alphabet = bidict(tdrta.alphabet)
    print(f"从样本中提取的字母表: {extracted_alphabet}")
    
    
    low, high = bounds
    if (low is not None) and (high is not None) and (high < low):
        raise ValueError('Empty bound range!')

    # Tighten lower bound.
    if low is None: low = 1

    gen_models = partial(_gen_models,
                         Min3drta=tdrta,
                         solver_fact=solver_fact,
                         extra_clauses=extra_clauses)

    start_time = time.perf_counter()

    # 使用 list() 强制执行生成器并消费结果
    results = list(min_state_min_3drta(
        gen_models,
        tdrta,
        num_drtas=n_drtas,
        min_size=low,
        max_size=high,
        upperbound=len(tdrta.nodes),
        allow_unminimized=allow_unminimized
    ))
    # 记录 pareto_search 执行后的时间
    end_time = time.perf_counter()

    # 计算并输出 pareto_search 执行时间
    elapsed_time = end_time - start_time
    print(f"pareto_search executed in {elapsed_time:.6f} seconds")

    # 将原始结果转换为ModelResult对象，包含TDRTA和字母表
    enriched_results = []
    # for codec, model in results:
    #     result = ModelResult(codec=codec, model=model, tdrta=tdrta, alphabet=alphabet, min_3rta=min_3rta)
    #     enriched_results.append(result)

    # 返回带有TDRTA和字母表的结果
    return enriched_results


def _gen_models(sizes, Min3drta:TDRTA, extra_clauses, solver_fact):
    """
    使用给定的参数生成模型
    
    参数:
    sizes: 状态数量
    Min3drta: Min3RTA实例
    extra_clauses: 额外的clauses
    solver_fact: SAT求解器工厂函数
    
    返回:
    求解器模型或None（如果无解）
    """
    
    print("开始生成模型，状态数量:", sizes)
    print("----------------------------")
    
    # 使用Encoding.from_min3drta类方法直接获取clauses
    clauses = Encoding.from_min3drta(Min3drta, 
                                     sizes,
                                     sym_mode="bfs",
                                     extra_clauses=extra_clauses)
    
    print(f"生成了 {len(clauses)} 个clauses")
    
    # 使用求解器求解
    with solver_fact(bootstrap_with=clauses) as solver:
        print(f"使用求解器: {solver_fact}")
        
        # 尝试求解
        if not solver.solve():
            print("无解!")
            return None
        
        # 获取模型
        model = solver.get_model()
        print(f"找到解，模型大小: {len(model) if model else 0}")

        return model


def calculate_entropy(combo, total):
    """
    计算给定组合的信息熵。
    """
    entropy = 0.0
    for num in combo:
        p = num / total
        if p == 0:
            continue
        entropy -= p * math.log2(p)
    return entropy


def compute_drta_sizes_optimized(max_states, min_states, num_drtas):
    """
    使用优先级队列生成所有可能的drta状态数组合，按信息熵降序排序。
    每个drta至少有min_states个状态，总和等于max_states。
    """
    heap = []  # 优先级队列，按熵的降序排列（存储负熵）

    start_time = time.perf_counter()
    def dfs(remaining, path, start):
        """
        递归生成所有可能的组合。
        - remaining: 剩余的总状态数。
        - path: 当前组合路径。
        - start: 当前drta的最小状态数。
        """
        if remaining == 0:
            # if len(path) == 1:
            #     return
            # if len(path) != num_drtas and num_drtas:
            #     return
            entropy = calculate_entropy(path, max_states)
            heapq.heappush(heap, (-entropy, path.copy()))
            return
        for n in range(start, remaining + 1):
            if n < min_states:
                continue
            if path and n < path[-1]:
                continue  # 确保组合非递减
            if remaining - n < min_states and remaining - n != 0:
                continue  # 剩余状态不足以生成下一个drta
            dfs(remaining - n, path + [n], n)

    dfs(max_states, [], min_states)
    # 按熵降序提取组合
    # 记录 pareto_search 执行后的时间
    end_time = time.perf_counter()

    # 计算并输出 pareto_search 执行时间
    elapsed_time = end_time - start_time
    print(f"min_state executed in {elapsed_time:.6f} seconds")
    return [combo for (neg_entropy, combo) in heapq.nsmallest(len(heap), heap)]

# 使用示例
def example():
    """示例代码：使用decomposed.py生成TDRTA"""
    # 定义样本
    accepting = [
        [('a', 1.1)],
        [('a', 1.3), ('b', 8.2), ('b', 1)]
    ]
    
    rejecting = [
        [('a', 1.9), ('a', 2.4)],
        [('b', 1), ('a', 3.6)]
    ]

    # 查找分解的DRTA
    results = find_decomposed_drtas(
        accepting=accepting,
        rejecting=rejecting,
        n_drtas=9,  # 寻找单个DRTA
        solver_fact=z3,
        extra_clauses=None,
        bounds=(1, 10),  # 状态数量范围
    )

if __name__ == "__main__":
    example()