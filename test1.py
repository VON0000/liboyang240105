# -*- coding: utf-8 -*-
# @Time : 2023/10/27 18:30
# @Author : Ludovic Li
# @Email : 13194626867@163.com
# @File : test1.py
# @Project : JiaGou
T0 = 288.15
beta_T = -0.0065
p0 = 101325
delta_T = 0
g0 = 9.80665
R = 287.05287
m = 62000
surface = 122.4

Hp = [500, 700, 900, 1100, 1300, 1500]


def thr_maxclimb(Hp):
    results = []
    for h in Hp:
        thr_maxclimb_isa = 140590.0 * (1 - h / 0.3048 / 59699.0 + 0 * pow(h, 2))

        T = T0 + delta_T + beta_T * min(h, 11000)
        pressure = p0 * ((T - delta_T) / T0) ** (-g0 / (beta_T * R))
        density = pressure / (R * T)

        # 定义你的方程
        equation = lambda V: 0.5 * density * pow(V, 2) * surface * 0.028465 + 2 * pow(m, 2) * (g0 ** 2) * 0.04 / (
                density * pow(V, 2) * surface) - 130000

        # 使用牛顿法进行数值求解
        from scipy.optimize import newton

        # 初始猜测值
        initial_guess = 100.0

        # 对每个 Hp 值应用 thr_maxclimb 函数
        speed = newton(equation, initial_guess)

        # 存储结果
        results.append((speed, thr_maxclimb_isa))

    return results


if __name__ == '__main__':
    # 对 Hp 列表中的每个值应用 thr_maxclimb 函数
    results = thr_maxclimb(Hp)

    # 输出结果
    for i, (speed, thr_maxclimb_isa) in enumerate(results, start=1):
        print(f'Result {i}: Speed = {speed}, thr_maxclimb_isa = {thr_maxclimb_isa}')

