# -*- coding: utf-8 -*-
"""
TAPTA自动机可视化模块
提供了多种可视化TAPTA自动机的方法
"""

# 导入 anytree 库，用于树形图可视化
from anytree import Node, RenderTree
from anytree.exporter import DotExporter
# 导入matplotlib用于绘制图形
import matplotlib.pyplot as plt
# 导入networkx用于图形网络处理
import networkx as nx
# 导入操作系统接口
import os

# 尝试导入graphviz库（用于高质量图形绘制）
try:
    import graphviz
    # 如果成功导入，设置标志位为True
    GRAPHVIZ_AVAILABLE = True
except ImportError:
    # 如果导入失败，设置标志位为False
    GRAPHVIZ_AVAILABLE = False
    # 打印提示信息
    print("注意: graphviz库未安装或无法导入。将使用NetworkX作为备选方案。")
    print("如需使用graphviz，请运行: pip install graphviz")
    print("并确保系统中安装了Graphviz软件: https://graphviz.org/download/")

# 设置Graphviz可执行文件路径（Windows系统下的默认位置）
GRAPHVIZ_DOT_PATH = "C:/Program Files/Graphviz/bin/dot.exe"
# 检查文件是否存在
if os.path.exists(GRAPHVIZ_DOT_PATH):
    # 如果存在，将Graphviz目录添加到系统PATH环境变量
    os.environ["PATH"] += os.pathsep + os.path.dirname(GRAPHVIZ_DOT_PATH)
    # 输出路径设置成功的信息
    print(f"Graphviz路径已设置: {GRAPHVIZ_DOT_PATH}")
    # 如果graphviz库也已导入成功
    if GRAPHVIZ_AVAILABLE:
        # 设置graphviz库的dot命令路径
        graphviz.backend.dot_command = GRAPHVIZ_DOT_PATH
        # 输出配置成功的信息
        print("已配置graphviz库使用系统安装的Graphviz")

def visualize_tapta_as_tree(tapta):
    """将TAPTA自动机以树形结构可视化"""
    # 创建节点映射，保存状态ID到树节点的映射
    node_map = {}
    
    # 创建根节点（初始状态）
    # 获取初始状态的ID
    root_id = tapta.initial_state.id
    # 设置初始状态的标签为"q₀"
    state_label = "q₀"
    # 如果初始状态是接受状态，添加✓标记
    if tapta.initial_state.is_accepting:
        state_label += "✓"  # 接受状态标记
    # 如果初始状态是拒绝状态，添加✗标记
    elif tapta.initial_state.is_rejecting:
        state_label += "✗"  # 拒绝状态标记
    
    # 创建根节点
    root = Node(state_label)
    # 将根节点添加到映射中
    node_map[root_id] = root
    
    # 构建全部节点（没有父子关系）
    for state_id, state in tapta.states.items():
        # 跳过根节点，因为已经创建过了
        if state_id == root_id:
            continue
        
        # 设置状态标签
        state_label = f"q{state_id}"
        # 如果是接受状态，添加✓标记
        if state.is_accepting:
            state_label += "✓"  # 接受状态标记
        # 如果是拒绝状态，添加✗标记
        elif state.is_rejecting:
            state_label += "✗"  # 拒绝状态标记
        
        # 创建节点
        node = Node(state_label)
        # 将节点添加到映射中
        node_map[state_id] = node
    
    # 记录已添加的边，避免环形连接导致的无限递归
    added_edges = set()
    
    # 定义构建边（转换）的递归函数
    def add_transitions(parent_state_id):
        # 获取父状态对象
        parent_state = tapta.states[parent_state_id]
        # 获取父节点对象
        parent_node = node_map[parent_state_id]
        
        # 处理父状态的所有转换
        for (symbol, region), target_state in parent_state.transitions.items():
            # 获取目标状态ID
            target_id = target_state.id
            # 创建边的唯一标识
            edge_key = (parent_state_id, target_id, symbol, str(region))
            
            # 避免重复添加边
            if edge_key in added_edges:
                continue
            
            # 获取目标节点
            target_node = node_map[target_id]
            # 创建边标签（符号/区域格式）
            edge_label = f"{symbol}/{region}"
            
            # 如果目标已经是其他节点的子节点，创建参考节点
            if target_node.parent is not None and target_node.parent != parent_node:
                # 创建一个指向目标节点的引用节点
                ref_label = f"→{target_node.name}"
                Node(ref_label, parent=parent_node)
            else:
                # 设置父子关系
                target_node.parent = parent_node
            
            # 将边添加到已添加集合中
            added_edges.add(edge_key)
            
            # 递归处理目标状态
            add_transitions(target_id)
    
    # 从根节点开始添加所有转换
    add_transitions(root_id)
    
    # 打印树形结构
    print("\nTAPTA 自动机树形图:")
    # 遍历树并打印每个节点
    for pre, _, node in RenderTree(root):
        print(f"{pre}{node.name}")
    
    # 返回根节点，可用于进一步处理
    return root

def visualize_tapta_as_graphviz(tapta, output_file="tapta_graph"):
    """使用Graphviz将TAPTA自动机可视化为图片
    
    Args:
        tapta: TAPTA对象
        output_file: 输出文件名（不含扩展名）
    """
    # 检查graphviz库是否可用
    if not GRAPHVIZ_AVAILABLE:
        # 如果不可用，输出提示信息
        print("graphviz库不可用，无法使用此功能。将使用NetworkX替代。")
        # 使用NetworkX作为备选方案
        return visualize_tapta_as_networkx(tapta, output_file + ".png")
    
    # 创建有向图对象
    dot = graphviz.Digraph('TAPTA', filename=output_file, format='png', 
                          engine='dot', encoding='utf-8')
    # 设置图形布局方向为从左到右
    dot.attr(rankdir='LR')  # 从左到右的布局
    
    # 为状态创建节点
    for state_id, state in tapta.states.items():
        # 设置节点标签
        label = f"q{state_id}" if state_id > 0 else "q₀"
        
        # 设置节点属性
        attrs = {
            'shape': 'circle',  # 圆形节点
            'style': 'filled',  # 填充样式
            'fillcolor': 'white',  # 默认填充颜色为白色
            'fontname': 'SimSun'  # 使用中文字体
        }
        
        # 特殊状态的样式
        if state_id == tapta.initial_state.id:
            attrs['penwidth'] = '2'  # 初始状态加粗轮廓
        
        # 设置接受状态样式（双圈，淡绿色）
        if state.is_accepting:
            attrs['shape'] = 'doublecircle'  # 接受状态双圈
            attrs['fillcolor'] = '#e6ffcc'  # 淡绿色
        # 设置拒绝状态样式（淡红色）
        elif state.is_rejecting:
            attrs['fillcolor'] = '#ffcccc'  # 淡红色
        
        # 添加节点到图中
        dot.node(str(state_id), label, **attrs)
    
    # 添加初始状态的指示箭头
    dot.node('start', label='', shape='none')  # 创建空节点作为起点
    dot.edge('start', '0', arrowhead='normal')  # 连接到初始状态
    
    # 添加转换边
    for state_id, state in tapta.states.items():
        # 遍历状态的所有转换
        for (symbol, region), target in state.transitions.items():
            # 设置边标签（符号/区域格式）
            edge_label = f"{symbol}/{region}"
            
            # 添加边到图中
            dot.edge(str(state_id), str(target.id), label=edge_label, fontname='SimSun')
    
    # 保存图片
    try:
        # 输出使用的DOT命令路径
        print(f"正在使用DOT命令: {GRAPHVIZ_DOT_PATH}")
        # 渲染图像，生成PNG文件
        dot.render(cleanup=True, quiet=False)  # 生成图像并清理dot文件
        # 输出保存成功信息
        print(f"\n已保存TAPTA图形到文件: {output_file}.png")
        
        # 获取并显示绝对路径
        abs_path = os.path.abspath(f"{output_file}.png")
        print(f"绝对路径: {abs_path}")
        # 返回图像路径
        return abs_path
    except Exception as e:
        # 如果生成过程出错，输出错误信息
        print(f"使用graphviz生成图片时出错: {e}")
        print("尝试使用NetworkX作为备选方案...")
        # 使用NetworkX作为备选方案
        return visualize_tapta_as_networkx(tapta, output_file + ".png")

def visualize_tapta_as_networkx(tapta, output_file="tapta_automaton.png"):
    """使用NetworkX和Matplotlib将TAPTA自动机可视化为图片
    
    Args:
        tapta: TAPTA对象
        output_file: 输出文件名
    """
    # 创建有向图对象
    G = nx.DiGraph()
    
    # 为状态创建节点
    for state_id, state in tapta.states.items():
        # 设置节点标签
        label = f"q{state_id}" if state_id > 0 else "q₀"
        
        # 设置节点属性
        attrs = {
            'label': label,  # 节点标签
            'is_initial': state_id == tapta.initial_state.id,  # 是否为初始状态
            'is_accepting': state.is_accepting,  # 是否为接受状态
            'is_rejecting': state.is_rejecting  # 是否为拒绝状态
        }
        
        # 添加节点到图中
        G.add_node(state_id, **attrs)
    
    # 添加转换边
    for state_id, state in tapta.states.items():
        # 遍历状态的所有转换
        for (symbol, region), target in state.transitions.items():
            # 设置边标签（符号/区域格式）
            edge_label = f"{symbol}/{region}"
            
            # 添加边到图中
            G.add_edge(state_id, target.id, label=edge_label)
    
    # 创建图形布局
    pos = nx.spring_layout(G, seed=42)  # 使用固定随机种子以保持一致
    
    # 创建图形，设置大小
    plt.figure(figsize=(10, 8))
    
    # 定义节点颜色和大小
    node_colors = []
    node_sizes = []
    # 遍历所有节点，设置颜色和大小
    for node, attrs in G.nodes(data=True):
        # 接受状态设为淡绿色
        if attrs.get('is_accepting'):
            node_colors.append('lightgreen')
        # 拒绝状态设为淡红色
        elif attrs.get('is_rejecting'):
            node_colors.append('lightcoral')
        # 其他状态设为淡蓝色
        else:
            node_colors.append('lightblue')
        
        # 初始状态设置为大一点
        if attrs.get('is_initial'):
            node_sizes.append(700)  # 初始状态大一点
        # 其他状态保持正常大小
        else:
            node_sizes.append(500)
    
    # 绘制节点
    nx.draw_networkx_nodes(G, pos, node_color=node_colors, node_size=node_sizes)
    
    # 绘制边
    nx.draw_networkx_edges(G, pos, arrowsize=20)
    
    # 绘制节点标签
    labels = {node: attrs['label'] for node, attrs in G.nodes(data=True)}
    nx.draw_networkx_labels(G, pos, labels=labels, font_size=12)
    
    # 绘制边标签
    edge_labels = {(u, v): d['label'] for u, v, d in G.edges(data=True)}
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=10)
    
    # 绘制初始状态的指示箭头
    initial_state_id = tapta.initial_state.id
    initial_pos = pos[initial_state_id]
    # 在初始状态左侧绘制一个指向初始状态的箭头
    plt.arrow(initial_pos[0] - 0.2, initial_pos[1], 0.1, 0, 
              head_width=0.05, head_length=0.05, fc='black', ec='black')
    
    # 关闭坐标轴
    plt.axis('off')
    # 调整布局
    plt.tight_layout()
    
    # 保存图片
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    # 输出保存成功信息
    print(f"\n已保存TAPTA图形到文件: {output_file}")
    
    # 获取并显示绝对路径
    abs_path = os.path.abspath(output_file)
    print(f"绝对路径: {abs_path}")
    
    # 尝试显示图形
    try:
        plt.show()
    except Exception:
        print("无法显示图形，但已保存到文件")
    
    # 返回图像路径
    return abs_path

def visualize_tapta_as_ascii(tapta):
    """将TAPTA自动机以ASCII图形方式可视化"""
    # 输出ASCII图形标题
    print("\nTAPTA 自动机ASCII图:")
    print("初始状态: q₀")
    
    # 跟踪已访问的状态，避免循环
    visited_states = set()
    
    # 定义打印转换的递归函数
    def print_transitions(state_id, indent=""):
        # 如果状态已经访问过，则跳过
        if state_id in visited_states:
            return
        
        # 将当前状态标记为已访问
        visited_states.add(state_id)
        # 获取状态对象
        state = tapta.states[state_id]
        
        # 遍历状态的所有转换
        for (symbol, region), target in state.transitions.items():
            # 获取目标状态ID
            target_id = target.id
            # 设置目标状态标签
            target_label = "q₀" if target_id == 0 else f"q{target_id}"
            
            # 如果目标是接受状态，添加✓标记
            if target.is_accepting:
                target_label += "✓"  # 接受状态标记
            # 如果目标是拒绝状态，添加✗标记
            elif target.is_rejecting:
                target_label += "✗"  # 拒绝状态标记
            
            # 打印转换信息
            print(f"{indent}├── {symbol}/{region} → {target_label}")
            
            # 如果目标状态尚未访问，递归处理目标状态
            if target_id not in visited_states:
                # 增加缩进
                print_transitions(target_id, indent + "│   ")
    
    # 从初始状态开始打印所有转换
    print_transitions(tapta.initial_state.id)

def print_tapta_structure(tapta, S_positive, S_negative):
    """打印TAPTA自动机的结构"""
    # 输出自动机标题
    print("TAPTA 自动机:")
    # 输出状态数量
    print(f"状态数量: {len(tapta.states)}")
    
    # 计算最大时间值
    all_traces = S_positive + S_negative
    max_time = max(tau for trace in all_traces for _, tau in trace)
    # 输出最大时间值
    print(f"最大时间值: {max_time}")
    
    # 打印所有状态和它们的转换
    for state_id, state in tapta.states.items():
        # 设置状态描述
        state_type = "初始状态q₀" if state_id == tapta.initial_state.id else f"q{state_id}"
        # 如果是接受状态，添加标记
        if state.is_accepting:
            state_type += " (接受状态)"
        # 如果是拒绝状态，添加标记
        if state.is_rejecting:
            state_type += " (拒绝状态)"
        
        # 输出状态信息
        print(f"状态 {state_type}")
        # 输出状态的所有转换
        for (symbol, region), target in state.transitions.items():
            # 设置目标状态名称
            target_name = "q₀" if target.id == 0 else f"q{target.id}"
            # 输出转换信息
            print(f"  --({symbol}/{region})--> {target_name}")

def visualize_tapta(tapta, S_positive, S_negative, output_file="tapta_automaton"):
    """全面可视化TAPTA自动机"""
    # 打印自动机结构
    print_tapta_structure(tapta, S_positive, S_negative)
    
    # 以树形图可视化
    visualize_tapta_as_tree(tapta)
    
    # 以ASCII图形可视化
    visualize_tapta_as_ascii(tapta)
    
    # 使用graphviz生成图片（如果可用）
    return visualize_tapta_as_graphviz(tapta, output_file)
