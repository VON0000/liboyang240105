# define the atmosphere
from pathlib import Path

import numpy as np

from configurations import Configurations
from params import AircraftParameters

T0 = 288.15  # T0,标准大气温度，单位为K，即t = 15°C
p0 = 101325  # p0,标准大气压强，单位pa
rho0 = 1.225  # ρ0,标准大气密度，单位kg/m的立方
a0 = 340.294  # a0,标准声速,在大气压下，标准温度下的声速,单位m/s
kappa = 1.4  # κ,空气绝热指数
R = 287.05287  # R,空气气体常数，单位为(m2)/(K·s2)
g0 = 9.80665  # g0,重力加速度,单位m/s2
beta_T = -0.0065  # βT即β_T,< ,对流层温度递减率，单位K/m
mu = (kappa - 1) / kappa  # μ,空气动力学常数

# define the angle
azimuth_angle = 0  # azimuth angle，方位角
flight_path_angle = 0  # flight path angle，飞行轨迹角
bank_angle = 0  # bank angle，坡度角

# initialization 初始化0值  注释：因为飞机此时使用的高度是QNE,而QNE对应在标准大气条件下海平面的气压即ISA
T = [0]  # T,飞机外界温度，单位K
Hp = [0]  # Hp,飞机气压高度,geopotential pressure altitude
p = [0]  # p,飞机任一飞行高度层的外界气压，单位pa
density = [0]  # ρ,飞机任一飞行高度层的大气密度，单位kg/m的立方
a = [0]  # a,飞机任一飞行高度层的声速，单位m/s
V_TAS = [0]  # TAS,真空速，单位m/s
V_CAS = [0]  # CAS，Calibrate Air Speed，校正空速，单位m/s
al = [0]  # 飞机的加速度！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！！修改
m_act = [0]  # m is actual aircraft mass[kg]
W_act = [0]  # W is actual aircraft weight [N]
Range_unit = [0]
Range_act = [0]
pressure_ratio_trans = [0]  # δ_trans is the pressure ratio at the transition altitude

theta_trans = [0]  # theta_trans is the temperature ratio at the transition altitude
Hp_trans = [0]  # Hp_trans is the transition altitude
# 飞行包络参数的初始值
Mb = [0]
h_maxact = [0]
V_CAS_Mb = [0]
# 真实计算飞机阻力，推力所使用的参数
CL = [0]
CD = [0]
Thr = [1]  # 为了让循环启动

# Flag1 = False #用于让初始推力值添加进去，定义的flag
Drag = [0]
Thr_maxclimb_ISA = [0]
Thr_maxclimb = [0]
Thr_maxcruise = [0]
Thr = [0]
ROCD = [0]

config_path = Path("./config.ini")
configurations = Configurations(config_path)

performance_path = Path("./performance") / "A320.json"
variables = AircraftParameters.model_validate_json(performance_path.read_text())

# ---

m_act_initial = configurations.initial_mass  # 初始质量
m_act.append(m_act_initial)  # 向动态质量数组中添加初始质量
W_act.append(m_act_initial * g0)  # 将初始质量乘以重力加速度g0，然后加入到动态重量数组

delta_T = variables.Standard_MSL_temperature - T0  # 当地的大气温度与标准大气压温度之间的差值
Ma = configurations.constant_mach_number  # 马赫数，等马赫数飞行
C_Tcr = variables.maximum_cruise_thrust_coefficient  # 最大巡航推力系数
m_min = variables.minimum_mass  # 最小重量
m_max = variables.maximum_mass  # 最大重量
G_w = variables.weight_gradient_on_max_altitude  # 高度质量梯度
VMO = variables.maximum_operating_speed  # 最大操作速度（等效空速）
MMO = variables.maximum_operating_mach  # 最大操作马赫数
hMO = variables.maximum_operating_altitude  # 最大操作高度
h_max = variables.maximum_altitude_at_MTOW_and_ISA  # 在最大起飞重量下的最大高度
G_t = variables.temperature_gradient_at_max_altitude  # 最大高度的温度梯度
S = variables.reference_wing_surface_area  # 机翼参考面积
C_lb0_MEqual0 = (
    variables.initial_buffet_onset_lift_coefficient_MEqual0
)  # Ma=0时的初始抖动起始升力系数
k = variables.lift_coefficient_gradient  # 升力系数梯度
V_stallCR = variables.stall_speed_clean_configuration  # 失速速度（等效空速）
CD0_CR = variables.parasitic_drag_coefficient  # 巡航时零升力阻力系数
CD2_CR = variables.induced_drag_coefficient  # 巡航时的第二阻力系数
C_Tc1 = variables.first_max_climb_thrust_coefficient  # 第一推力系数
C_Tc2 = variables.second_max_climb_thrust_coefficient  # 第二推力系数
C_Tc3 = variables.third_max_climb_thrust_coefficient  # 第三推力系数
C_Tc4 = variables.first_thrust_temperature_coefficient  # 推力温度系数
C_Tc5 = variables.second_thrust_temperature_coefficient  # 第五推力系数
C_f1 = variables.first_thrust_specific_fuel_consumption_coefficient  # 推力系数因子一
C_f2 = variables.second_thrust_specific_fuel_consumption_coefficient  # 推力系数因子二
C_fcr = variables.cruise_fuel_flow_correction_coefficient  # 巡航推力系数
V_cr1 = (
    variables.standard_cruise_CAS_between_3000_and_10000ft
)  # 3,000到10,000英尺的标准巡航等效空速
V_cr2 = (
    variables.standard_cruise_CAS_between_10000_and_mach_transition_altitude
)  # 10,000英尺以上和马赫转换高度之间的标准巡航等效空速
Mcr = variables.standard_cruise_CAS_above_mach_transition_altitude  # 超过马赫转换高度的标准巡航马赫数

QNE_initial = configurations.qne_initial
Hp.append(float(QNE_initial))
Range_goal = configurations.range_goal

# 时间的确定
t = [i * 2 for i in range(201)]

# 通过上面的初始值进行二次计算的变量，列表等
T.append(T0 + +delta_T + beta_T * min(Hp[-1], 11000))
p.append(p0 * (((T[-1] - delta_T) / T0) ** (-g0 / (beta_T * R))))
density.append(p[-1] / (R * T[-1]))
a.append((kappa * R * T[-1]) ** 0.5)
V_TAS.append(Ma * a[-1])
V_CAS.append(
    pow(
        (2 / mu)
        * (p0 / rho0)
        * (
            (
                (
                    1
                    + p[-1]
                    / p0
                    * (
                        (
                            (1 + mu / 2 * density[-1] / p[-1] * pow(V_TAS[-1], 2))
                            ** (1 / mu)
                        )
                        - 1
                    )
                )
                ** mu
            )
            - 1
        ),
        0.5,
    )
)
pressure_ratio_trans.append(
    (pow((1 + (kappa - 1) / 2 * pow(V_CAS[-1] / a0, 2)), (kappa / (kappa - 1))) - 1)
    / (pow((1 + (kappa - 1) / 2 * pow(Ma, 2)), (kappa / (kappa - 1))) - 1)
)
theta_trans[len(theta_trans) :] = [pow(pressure_ratio_trans[-1], (-beta_T * R / g0))]
Hp_trans[len(Hp_trans) :] = [(1000 / 6.5) * (T0 * (1 - theta_trans[-1]))]

# 计算飞行包络限制的参数
# 计算maximum speed and altitude，在手册38页；maximum speed直接查OPF看VMO和MMO
h_maxact.append(
    min(hMO, h_max + G_t * max(delta_T - C_Tc4, 0) + G_w * (m_max - m_act[-1]))
)


# 计算low speed buffeting limit低速极限，在手册41页
# define the function
def equation(M):
    return k * pow(M, 3) - C_lb0_MEqual0 * pow(M, 2) + W_act[-1] / (S * p[-1] * 0.583)


# find the roots of the function using numpy
roots = np.roots([k, -C_lb0_MEqual0, 0, W_act[-1] / (S * p[-1] * 0.583)])
Mb_values = None
for root in roots:
    if root.real > 0 and (Mb_values is None or root.real < Mb_values):
        Mb_values = root.real
Mb.append(Mb_values)
print("The lowest positive solution is:", Mb)

# 将低速极限的mach number转化成CAS
V_CAS_Mb[len(V_CAS_Mb) :] = [
    pow(
        (2 / mu)
        * (p0 / rho0)
        * (
            (
                (
                    1
                    + p[-1]
                    / p0
                    * (
                        (
                            (1 + mu / 2 * density[-1] / p[-1] * pow(Mb[-1] * a[-1], 2))
                            ** (1 / mu)
                        )
                        - 1
                    )
                )
                ** mu
            )
            - 1
        ),
        0.5,
    )
]
