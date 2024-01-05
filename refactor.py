from pathlib import Path
import numpy as np
from configurations import Configurations
from params import AircraftParameters
import math

T0 = 288.15
p0 = 101325
rho0 = 1.225  # 地面的大气密度，[kg/m3]
a0 = 340.294
kappa = 1.4  # κ,空气绝热指数
R = 287.05287
g0 = 9.80665
beta_T = -0.0065
mu = (kappa - 1) / kappa

step_interval = 1  # 步长
counter = 0  # 计数器


class Atmosphere:

    def calculate_T(self, delta_T, Hp):
        return T0 + delta_T + beta_T * min(Hp, 11000)

    def calculate_p(self, T, delta_T):
        return p0 * ((T - delta_T) / T0) ** (-g0 / (beta_T * R))

    def calculate_density(self, p, T):
        return p / (R * T)

    def calculate_a(self, T):
        return (kappa * R * T) ** 0.5


class Aircraft:
    def __init__(self, configurations, variables):
        self.configurations = configurations
        self.variables = variables
        self.m_act = [configurations.initial_mass]
        self.W_act = [self.m_act[-1] * g0]


class FlightLimitations:
    def __init__(self, variables, aircraft):
        self.variables = variables
        self.minimum_mass = self.variables.minimum_mass
        self.maximum_mass = self.variables.maximum_mass
        self.h_maxact = (min(self.variables.maximum_operating_altitude, self.variables.maximum_altitude_at_MTOW_and_ISA
                             + self.variables.temperature_gradient_at_max_altitude *
                             max(delta_T - variables.first_thrust_temperature_coefficient, 0)
                             + self.variables.weight_gradient_on_max_altitude * (
                                     self.maximum_mass - aircraft.m_act[-1])))
        self.maximum_operating_speed = self.variables.maximum_operating_speed
        self.minimum_speed_coefficient = self.variables.minimum_speed_coefficient
        self.stall_speed_clean_configuration = self.variables.stall_speed_clean_configuration

    # 下面函数好像没啥用
    def equation(self, M, p, S):
        k = self.variables.lift_coefficient_gradient
        C_lb0_MEqual0 = self.variables.initial_buffet_onset_lift_coefficient_MEqual0
        return k * M ** 3 - C_lb0_MEqual0 * M ** 2 + self.W_act[-1] / (S * p * 0.583)

    def calculate_Mb(self, p, S):
        roots = np.roots([
            self.variables.lift_coefficient_gradient,
            -self.variables.initial_buffet_onset_lift_coefficient_MEqual0,
            0,
            self.W_act[-1] / (S * p * 0.583)
        ])
        Mb_values = None
        for root in roots:
            if root.real > 0 and (Mb_values is None or root.real < Mb_values):
                Mb_values = root.real
        return Mb_values


# import相关文件
atmosphere = Atmosphere()

configurations = Configurations(Path('./config.ini'))

performance_path = Path('./performance') / "A320.json"
variables = AircraftParameters.model_validate_json(performance_path.read_text())

aircraft = Aircraft(configurations, variables)

flightlimitations = FlightLimitations(variables, aircraft)


class Speed:
    def __int__(self, delta_T, Hp):
        self.T = atmosphere.calculate_T(delta_T, Hp)
        self.p = atmosphere.calculate_p(self.T, delta_T)
        self.density = atmosphere.calculate_density(self.p, self.T)
        self.a = atmosphere.calculate_a(self.T)

    def true_air_speed(self):
        TAS = configurations.constant_mach_number * self.a
        return TAS
        # return configurations.constant_mach_number * atmosphere.calculate_a(atmosphere.calculate_T(delta_T, Hp))

    def calibrate_air_speed(self):
        CAS = pow((2 / mu) * (p0 / rho0) * (
                    ((1 + self.p / p0 * (((1 + mu / 2 * self.density / self.p * pow(speed.true_air_speed(), 2)) ** (
                            1 / mu)) - 1)) ** mu) - 1), 0.5)
        return CAS


speed = Speed()


class ThrustAndDrag:

    def drag(self, m_act, p, Ma, S, bank_angle):
        Cl = aircraft.m_act * g0 / (0.7 * p * pow(Ma, 2) * S * math.cos(bank_angle))
        # 在这里我选用这个式子来进行计算，因为压强是根据温度一步得到的，其他值都是一手值;上面的式子密度推导时用了压强，真空速用了压强和密度，不准
        Cd = variables.parasitic_drag_coefficient + variables.induced_drag_coefficient * pow(Cl, 2)
        Drag = 0.7 * p * pow(Ma, 2) * S * Cd  # Drag,[N]

        return Drag

    def thrust(self, ):
        Thr_maxclimb_ISA = variables.first_max_climb_thrust_coefficient * (1 - real_atmosphere()[
            'Hp'] / 0.3048 / variables.second_max_climb_thrust_coefficient + variables.third_max_climb_thrust_coefficient
                                                                           * pow(real_atmosphere()['Hp'][-1], 2))

        Thr_maxclimb = Thr_maxclimb_ISA * (1 - variables.second_thrust_temperature_coefficient * (
                delta_T - variables.first_thrust_temperature_coefficient))
        Thr_maxcruise = variables.maximum_cruise_thrust_coefficient * Thr_maxclimb
        # Thr = [Thr_maxcruise[1]]  # 这行代码我只希望运行一次


delta_T = configurations.standard_msl_temperature - T0
QNE_initial = configurations.qne_initial
Hp = [float(QNE_initial)]
print(Hp)


def real_atmosphere():
    T = [atmosphere.calculate_T(delta_T, Hp[-1])]
    p = [atmosphere.calculate_p(T[-1], delta_T)]
    density = [atmosphere.calculate_density(p[-1], T[-1])]
    a = [atmosphere.calculate_a(T[-1])]

    data = {'T': T, 'p': p, 'Hp': Hp}

    return data


Mb = flightlimitations.calculate_Mb(real_atmosphere()['p'], variables.reference_wing_surface_area)
print("The lowest positive solution is:", Mb)

captured_p = real_atmosphere(configurations, atmosphere)

thrustanddrag = ThrustAndDrag()
aa = thrustanddrag.drag(aircraft.m_act[-1], captured_p, configurations.constant_mach_number,
                        variables.reference_wing_surface_area, configurations.bank_angle)


def validate_data():
    if aircraft.m_act[-1] <= flightlimitations.minimum_mass or aircraft.m_act[
        -1] >= flightlimitations.maximum_mass:  # 质量在最小和最大之间
        print("您所输入的", variables.plane_type, "质量不正确，请重新检查")
        return False

    if real_atmosphere()['Hp'][-1] > flightlimitations.h_maxact:  # 飞行高度低于最大飞行高度，在手册38页
        print("您所输入的飞机飞行高度大于", variables.plane_type, "最大飞行高度，请重新检查")
        return False

    if speed.calibrate_air_speed(self, )[-1] > flightlimitations.maximum_operating_speed:  # 飞行速度低于最大飞行速度，在手册38页
        print("当前状况下飞机运行的CAS速度", variables.plane_type, "最大运行CAS，请重新检查")
        return False

    if configurations.constant_mach_number > flightlimitations.maximum_operating_mach:  # 实际飞机马赫数小于最大operational mach number，在手册38页
        print("您所输入的马赫数大于", variables.plane_type, "最大运行马赫数，请重新检查")
        return False

    if real_atmosphere()['Hp'][-1] >= 15000 * 0.3048 and speed.calibrate_air_speed(self, )[-1] <= \
            max(flightlimitations.minimum_speed_coefficient * flightlimitations.stall_speed_clean_configuration,
                V_CAS_Mb[-1]):  # jet飞机还需要满足大于低速极限，在手册41页
        print("根据系统计算得到的CAS速度不满足要求，需要重新检查")
        return False

    if real_atmosphere()['Hp'][-1] < 15000 * 0.3048 and speed.calibrate_air_speed(self, )[-1] <= \
            flightlimitations.minimum_speed_coefficient * flightlimitations.stall_speed_clean_configuration:
        print("根据系统计算得到的CAS速度不满足要求，需要重新检查")
        return False

        # if atm.V_CAS < V_cr2:
        #     print("根据系统计算得到的CAS速度不满足航空公司相关规定，需要重新检查")
        #     return False

    print('该型号飞机', variables.plane_type, '数据输入无误')
    return True


if __name__ == "__main__":
    real_atmosphere()

while True:

# if 已经飞行的距离 > 目标距离:
#     break
