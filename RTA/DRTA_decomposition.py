import time
import signal
from functools import reduce
import operator as op
from Min3RTA import Min3RTA, build_min_3rta, SampleType
import decomposed as decomposed
import z3
from z3 import *
def test_DRTA_decomposition():

    accepting = ['aaa','baa']
    rejecting = ['c']
    n_drtas = 2
    def myexample(accepting, rejecting, n_drtas, solver_fact):  # timeout 以秒为单位，600秒即10分钟


        for n_drtas in range(n_drtas, n_drtas + 1):
            # 设置定时器，超时后会触发 timeout_handler
            # signal.signal(signal.SIGALRM, timeout_handler)
            # signal.alarm(timeout)  # 设置定时器，timeout 是秒数
            print(f"Testing with n_drtas = {n_drtas}")

            # 每次循环开始时记录当前时间，计算该次循环的时间
            loop_start_time = time.time()

            print("accepting = ", accepting)
            print("rejecting = ", rejecting)
            # solver = solver_fact.Solver()
            # solver.add(x + y == 10)
            # solver.add(x > y)
            # solver.add(y > 0)
            # print(solver.check())
            # 假设 decomposed.find_decomposed_drtas 是一个可以找到解的函数
            # 这里我们只是展示如何使用 n_drtas 进行多次实验
            drtas = decomposed.find_decomposed_drtas(accepting=accepting,
                                                     rejecting=rejecting,
                                                     n_drtas=n_drtas,
                                                     solver_fact=solver_fact,
                                                     extra_clauses=None)

            monolithic_drta = reduce(op.and_, drtas)

            # 验证接收和拒绝字符串
            assert all(monolithic_drta.label(w) for w in accepting)
            assert not any(monolithic_drta.label(w) for w in rejecting)

            # print(drtas)
            print(monolithic_drta)
            sizes = [len(d.states()) for d in drtas]
            print(f"Sizes of the drtas: {sizes}")
            print("----------------------------------------------------")

            # 计算该次循环的已用时间
            elapsed_time = time.time() - loop_start_time
            print(f"Loop for n_drtas = {n_drtas} ran for {elapsed_time:.2f} seconds")

            # 取消定时器，程序正常退出
            signal.alarm(0)

    try:
        myexample(accepting=accepting, rejecting=rejecting, n_drtas=n_drtas, solver_fact=z3)  # 10分钟超时
    except TimeoutError as e:
        print(e)  # 输出超时错误信息

if __name__ == "__main__":
    test_DRTA_decomposition()