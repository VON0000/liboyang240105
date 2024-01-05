"""
系统常量：每次迭代的时间间隔（步长）

加载配置文件
由配置文件的参数计算：
    1. 初始升力系数
    2. 初始阻力系数
    3. 初始推力
    4. 初始阻力
    5. 初始速度
    6. 初始高度
    7. ...

准备状态变量：
    1. step = 0
    2. 用于记录"升力系数"的列表 = ...
    3. 用于记录"阻力系数"的列表 = ...
    4. 用于记录"推力"的列表 = 计算推力(初始值)
    5. 用于记录"阻力"的列表 = ...
    6. 用于记录"速度"的列表 = ...
    7. 用于记录"高度"的列表 = ...
    8. 用于记录"温度"的列表 = ...

while True
    当次迭代的速度 = 计算速度(速度, 高度, 温度)
    当次迭代的高度 = 计算高度(速度, 高度, 温度)
    当次迭代的温度 = 计算温度(速度, 高度, 温度)
    当次迭代的飞行的距离 = 当次迭代的速度 * 当次迭代的时间间隔
    当次迭代的推力 = 计算推力(当次迭代的速度, 当次迭代的高度, 当次迭代的温度)
    当次迭代的阻力 = 计算阻力(当次迭代的速度, 高度, 温度)
    当次迭代的升力系数 = 计算升力系数(当次迭代的速度, 高度, 温度)
    ...

    -----
    升力系数.append(当次迭代的升力系数)
    阻力系数.append(当次迭代的阻力系数)
    推力.append(当次迭代的推力)
    阻力.append(当次迭代的阻力)
    飞行的距离.append(当次迭代的飞行的距离)

    已经飞行的距离 = sum(速度) * len(速度) * 迭代的时间间隔

    if 已经飞行的距离 > 目标距离:
        break

    step += 1
"""
import math


g0 = 9.80665


# 获取推力
def get_low_speed_buffeting_limit(M, k, C_lb0_MEqual0, W_act, S, p):
    return k * pow(M, 3) - C_lb0_MEqual0 * pow(M, 2) + W_act[-1] / (S * p[-1] * 0.583)


def get_cl(m_act, p, Ma, S, bank_angle):
    return m_act * g0 / (0.7 * p * pow(Ma, 2) * S * math.cos(ϕ))


def get_energy(m):
    c = 299792458
    return m * (c ** 2)


class MainHandler:
    PERFORMANCE_PATH = "./performance"

    def __init__(self, json_file, ini_file):
        # 加载配置文件
        self.AZIMUTH_ANGLE = 1
        ...

        # 由配置文件的参数计算
        self.range_unit = [0]
        self.range_act = [0]

        self._energy = ...

    def run(self):  # method / function
        self.prepare_status_variables()

        while True:
            """
            当次迭代的飞行的距离 = 速度 * 当次迭代的时间间隔
            当次迭代的推力 = 计算推力(速度, 高度, 温度)
            当次迭代的阻力 = 计算阻力(速度, 高度, 温度)
            当次迭代的升力系数 = 计算升力系数(速度, 高度, 温度)
            ...
            -----
            升力系数.append(当次迭代的升力系数)
            阻力系数.append(当次迭代的阻力系数)
            推力.append(当次迭代的推力)
            阻力.append(当次迭代的阻力)
            飞行的距离.append(当次迭代的飞行的距离)
            已经飞行的距离 = sum(速度) * len(速度) * 迭代的时间间隔
            if 已经飞行的距离 > 目标距离:
                break
            step += 1
            """
            get_thrust(self.M, self.k, self.C_lb0_MEqual0, self.W_act, self.S, self.p)

    def prepare_status_variables(self):
        ...


if __name__ == "__main__":
    handlerOfA320 = MainHandler("A320.json", "A320.ini")
