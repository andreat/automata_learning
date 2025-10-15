#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
测试Min3RTA.py文件的功能
"""

from Min3RTA import Min3RTA, build_min_3rta, SampleType
from tAPTA import Region, BuildTimedAPTA
from drawFig import visualize_tapta

def test_samples():
    """测试从样本构建Min-3RTA"""
    print("\n从样本构建Min-3RTA...")
    
    # 正例样本
    S_positive = [
        [('a', 1)],
        [('a', 1.3), ('b', 5.2), ('b', 1)]
    ]
    
    # 示例负例集合
    S_negative = [
        [('a', 2.2), ('a', 2.4)],
        [('b', 1), ('a', 3.6)]
    ]
    
    # 构建原始TAPTA
    print("构建原始TAPTA...")
    tapta = BuildTimedAPTA(S_positive, S_negative)
    visualize_tapta(tapta, S_positive, S_negative, "test_tapta")
    
    # 构建Min-3RTA
    print("\n构建Min-3RTA...")
    min_3rta, drta = build_min_3rta(S_positive, S_negative)
    min_3rta.print_automaton()
    min_3rta.visualize_as_graphviz("test_min_3rta")


def main():
    """测试的主函数"""
    # 运行所有测试
    test_samples()

if __name__ == "__main__":
    main() 