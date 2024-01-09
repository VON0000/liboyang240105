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
import json

from configurations import Configurations

"""
温度：list
地势高低：list
推力：list
阻力：list
ROCD：list
燃油流量：list
真空速：list
耗油量: list
飞机重量: list

总飞行时间: number
"""

import math
import numpy as np
import sys
import pandas as pd
import time


T0 = 288.15
p0 = 101325
rho0 = 1.225  # ρ,飞机任一飞行高度层的大气密度，[kg/m3]
a0 = 340.294
kappa = 1.4  # κ,空气绝热指数
R = 287.05287
g0 = 9.80665
beta_T = -0.0065
mu = (kappa - 1) / kappa
step_interval = 1  # 步长


def get_temperature(delta_T, Hp):
    return T0 + delta_T + beta_T * min(Hp, 11000)


def get_pressure(T, delta_T):
    return p0 * ((T - delta_T) / T0) ** (-g0 / (beta_T * R))


def get_delta_T(config):
    return config.standard_msl_temperature() - T0


def get_density(p, T):
    return p / (R * T)


def get_a(T):
    return (kappa * R * T) ** 0.5


def get_gravity(mass):
    return mass * g0


def get_TAS(config, a):
    return config.constant_mach_number * a


def get_CAS(p, density, TAS):
    CAS = pow(((2 / mu) * (p0 / rho0) * (
            ((1 + p / p0 * (((1 + mu / 2 * density / p * pow(TAS, 2)) ** (1 / mu)) - 1)) ** mu) - 1)), 0.5)
    return CAS


def get_drag(m, p, performance_file, config):
    Cl = m * g0 / (0.7 * p * pow(performance_file['Ma'], 2) * performance_file['S'] * math.cos(config.bank_angle))
    Cd = performance_file["CD0_CR"] + performance_file["CD2_CR"] * pow(Cl, 2)
    return 0.7 * p * pow(performance_file['Ma'], 2) * performance_file['S'] * Cd


def Thr_maxclimb_ISA(performance_file, Hp):
    thr_maxclimb_isa = performance_file['C_Tc1'] * (
            1 - Hp / 0.3048 / performance_file['C_Tc2'] + performance_file['C_Tc3'] * pow(Hp, 2))
    return thr_maxclimb_isa


def Thr_maxclimb(thr_maxclimb_isa, performance_file, delta_T):
    thr_maxclimb = thr_maxclimb_isa * (1 - performance_file['C_Tc5'] * (delta_T - performance_file['C_Tc4']))
    return thr_maxclimb


def Thr_maxcruise(performance_file, thr_maxclimb):
    thr_maxcruise = performance_file['C_Tcr'] * thr_maxclimb
    return thr_maxcruise


def get_thrust(thrust, thr_maxcruise, drag, counter):
    if thrust >= drag:
        if counter <= 4:
            thrust = thrust - thr_maxcruise * (7 - counter)/100
        else:
            thrust = thrust - thr_maxcruise / 100
        if thrust >= drag:
            ...
        else:
            thrust = drag
    else:
        thrust = drag
    return thrust


def calculate_rocd(Hp, T, thrust, drag, config, delta_T, TAS, m_act):
    if Hp > 11000:
        fm = 1.0
    else:
        fm = pow((1 + (kappa * R * beta_T) / (2 * g0) * pow(config.constant_mach_number, 2) * (T - delta_T) / T), -1)

    rocd_value = (T - delta_T) / T * ((thrust - drag) * TAS) / (m_act * g0) * fm

    return rocd_value


def calculate_h_maxact(performance_file, delta_T, m_act):
    h_maxact = min(performance_file['hMO'] , performance_file['h_max'] + performance_file['G_t'] *
                   max(delta_T - performance_file['C_Tc4'], 0) + performance_file['G_w'] *
                   (performance_file['m_max'] - m_act))
    return h_maxact


def calculate_Mb(p, performance_file, W_act):
    roots = np.roots([performance_file['k'], - performance_file['C_lb0_MEqual0'], 0,
                      W_act / (performance_file['S'] * p * 0.583)])

    Mb_values = None
    for root in roots:
        if root.real > 0 and (Mb_values is None or root.real < Mb_values):
            Mb_values = root.real
    return Mb_values


def calculate_V_CAS_Mb(p, density, Mb_values):
    CAS_Mb_values = pow((2 / mu) * (p0 / rho0) *
                        (((1 + p / p0 * (((1 + mu / 2 * density / p * pow(Mb_values, 2)) ** (1 / mu)) - 1)) ** mu) - 1)
                        , 0.5)
    return CAS_Mb_values


def calculate_distance(TAS):
    local_distance = TAS * step_interval
    return local_distance


def fuel_flow(TAS, performance_file, thrust, m_act):
    thrust_specific_fuel_consumption = (performance_file['C_f1'] * (1 + TAS) / 0.5144 / performance_file['C_f2'])
    # f_nom is the nominal fuel flow,[kg/min]       注意，这里后期需要改成推力，迭代计算
    nominal_fuel_flow = (thrust_specific_fuel_consumption * thrust / 1000)
    cruise_fuel_flow = (nominal_fuel_flow * performance_file['C_fcr'] / 60)  # f_cr is the cruise fuel flow,[kg/s]
    m_act = m_act - cruise_fuel_flow * step_interval
    return m_act, cruise_fuel_flow


def total_fuel(cruise_fuel_flow, fuel):
    return fuel + cruise_fuel_flow


def calculate_Hp(ROCD, Hp):
    Hp = Hp + ROCD * step_interval
    return Hp


def validate_data(performance_file, m_act, Hp, h_maxact, CAS, config, CAS_Mb_values, density, thrust, drag):
    try:
        m_act <= performance_file['m_min'] or m_act >= performance_file['m_max']
    except:
        print("Invalid mass for", performance_file['type'])
        sys.exit(1)

    try:
        Hp > h_maxact
    except:
        print("Altitude exceeds maximum for", performance_file['type'])
        sys.exit(1)

    try:
        CAS > performance_file['VMO']
    except:
        print('CAS exceeds maximum operating speed for', performance_file['type'])
        sys.exit(1)

    try:
        config.constant_mach_number > performance_file['MMO']
    except:
        print('Mach number exceeds maximum operating mach for', performance_file['type'])
        sys.exit(1)

    try:
        Hp > 15000 * 0.3048 and CAS <= max(performance_file['V_stallCR'] * performance_file['C_Vmin'],
                                           CAS_Mb_values, density, performance_file['S'])
    except:
        print("CAS speed does not meet requirements")
        sys.exit(1)

    try:
        (thrust - drag) / m_act > performance_file['al_max']
    except:
        print("acceleration in longitudinal axis does not meet requirements")
        sys.exit(1)


class phase1MainHandler:
    PERFORMANCE_PATH = "./performance"

    def __init__(self, json_file, ini_file):
        with open(json_file, "r", encoding="utf-8") as json_file:
            self.performance_file = json.load(json_file)

        self.config = Configurations(ini_file)

        self.delta_T = self.config.standard_msl_temperature - T0

        # 由配置文件的参数计算


    @staticmethod
    def prepare_status_variables():
        temperature_list = [0]
        Hp_list = [0]
        Drag_list = [0]
        Thrust_list = [0]
        ROCD_list = [0]
        cruise_fuel_flow_list = [0]
        TAS_list = [0]
        fuel_list = [0]
        second_list = [0]
        distance_list = [0]
        m_list = [0]


        data_dic = {'temperature': temperature_list, 'Hp': Hp_list, 'Drag': Drag_list, 'Thrust': Thrust_list,
                    'ROCD': ROCD_list, 'cruise_fuel_flow': cruise_fuel_flow_list, 'TAS': TAS_list,
                        'fuel': fuel_list, 'second': second_list, 'distance': distance_list, 'mass': m_list}
        return data_dic


    @staticmethod
    def record(data_dic, T, Hp, drag, thrust, rocd_value, cruise_fuel_flow, TAS, fuel, second, distance, m_act):
        data_dic['temperature'].append(T)
        data_dic['Hp'].append(Hp)
        data_dic['Drag'].append(drag)
        data_dic['Thrust'].append(thrust)
        data_dic['ROCD'].append(rocd_value)
        data_dic['cruise_fuel_flow'].append(cruise_fuel_flow)
        data_dic['TAS'].append(TAS)
        data_dic['fuel'].append(fuel)
        data_dic['second'].append(second)
        data_dic['distance'].append(distance)
        data_dic['mass'].append(m_act)

        return data_dic

    def run(self):
        counter = 0
        Hp = self.config.qne_initial
        delta_T = self.config.standard_msl_temperature - T0
        m_act = self.config.initial_mass

        thrust = 0
        fuel = 0
        data_dic = self.prepare_status_variables()
        distance = 0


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
            W_act = m_act * g0
            T = get_temperature(delta_T, Hp)
            p = get_pressure(T, delta_T)
            density = get_density(p, T)
            a = get_a(T)
            TAS = get_TAS(self.config, a)
            CAS = get_CAS(p, density, TAS)

            thr_maxclimb_isa = Thr_maxclimb_ISA(self.performance_file, Hp)
            thr_maxclimb = Thr_maxclimb(thr_maxclimb_isa, self.performance_file, delta_T)
            thr_maxcruise = Thr_maxcruise(self.performance_file, thr_maxclimb)
            if counter == 0:
                thrust = thr_maxcruise
            else:
                ...

            drag = get_drag(m_act, p, self.performance_file, self.config)
            thrust = get_thrust(thrust, thr_maxcruise, drag, counter)
            rocd_value = calculate_rocd(Hp, T, thrust, drag, self.config, delta_T, TAS, m_act)
            h_maxact = calculate_h_maxact(self.performance_file, delta_T, m_act)
            Mb_value = calculate_Mb(p, self.performance_file, W_act)
            CAS_Mb_values = calculate_V_CAS_Mb(p, density, Mb_value)

            validate_data(
                self.performance_file,
                m_act,
                Hp,
                h_maxact,
                CAS,
                self.config,
                CAS_Mb_values,
                density,
                thrust,
                drag,
            )

            temp_act, cruise_fuel_flow = fuel_flow(TAS, self.performance_file, thrust, m_act)
            fuel = total_fuel(cruise_fuel_flow, fuel)
            temp_Hp = calculate_Hp(rocd_value, Hp)

            distance = calculate_distance(TAS) + distance

            second = step_interval * (counter + 1)
            data_dic = self.record(data_dic, T, Hp, drag, thrust,
                                   rocd_value, cruise_fuel_flow, TAS, fuel, second, distance, m_act)

            m_act = temp_act
            Hp = temp_Hp

            counter += 1

            if distance > self.config.range_goal:
                break

        print(data_dic)
        print('Data input is correct for', self.performance_file['type'])
        return data_dic

    @staticmethod
    def out_put(data_dic):
        df = pd.DataFrame(data_dic)
        excel_file = "output.xlsx"
        df.to_excel(excel_file, index=False)


if __name__ == '__main__':
    time_start = time.time()

    handlerOfA320 = phase1MainHandler("./performance/A320.json", "config.ini")
    data_dic = handlerOfA320.run()
    handlerOfA320.out_put(data_dic)

    time_end = time.time()
    time_spend = time_end - time_start
    print("totally used ", time_spend)


