# -*- coding: utf-8 -*-
# @Time : 2023/8/29 10:56
# @Author : Ludovic Li
# @Email : 13194626867@163.com
# @File : test.py
# @Project : chengxu20230828


# T = [0, 1, 2]
# p = [100, 200, 300]
# density = [0.1, 0.2, 0.3]
# data = {'T': T, 'p': p, 'density': density}
# print(data['p'][2])


class SiaeStudent:
    YEAR = 7

    def __init__(self, name):
        self.name = name


student1 = SiaeStudent("张三")
print(student1.YEAR)
print(SiaeStudent.YEAR)


T0 = 288.15
beta_T = -0.0065
p0 = 101325
delta_T = 0
g0 = 9.80665
R = 287.05287
m = 62000
surface = 122.4

def thr_maxclimb(Hp):
    thr_maxclimb_isa = 140590.0 * (1 - Hp / 0.3048 / 59699.0 + 0 * pow(Hp, 2))

    T = T0 + delta_T + beta_T * min(Hp, 11000)
    pressure = p0 * ((T - delta_T) / T0) ** (-g0 / (beta_T * R))
    density = pressure / (R * T)

    0.5 * density * pow(V,2) * surface * 0.028465 + 2* pow(m,2) * (g0**2) * 0.04 / (density * pow(V,2) * surface) = 130000

    return thr_maxclimb_isa

Hp = [500, 700, 900, 1100, 1300, 1500]

if __name__ == '__main__':
    # 对 Hp 列表中的每个值应用 thr_maxclimb 函数
    x = [thr_maxclimb(h) for h in Hp]
    print('thr',x)