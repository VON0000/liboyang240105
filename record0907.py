# -*- coding: utf-8 -*-
# @Time : 2023/9/5 14:08
# @Author : Ludovic Li
# @Email : 13194626867@163.com
# @File : record.py
# @Project : chengxu20230830_1

from pathlib import Path
import numpy as np
from configurations import Configurations
from params import AircraftParameters
import math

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
counter = 0  # 计数器
Range_total = []

atmosphere_t = [T0]  # 初始温度
atmosphere_p = [p0]  # 初始压强
atmosphere_d = [p0 / (R * T0)]  # 初始density
atmosphere_a = [a0]  # 初始声速
atmosphere_hp = [Configurations.qne_initial]

atmosphere = {
    "T": atmosphere_t,
    "p": atmosphere_p,
    "density": atmosphere_d,
    "a": atmosphere_a,
    "Hp": atmosphere_hp,
}


def calculate_t(delta_t, hp):
    return T0 + delta_t + beta_T * min(hp, 11000)


def calculate_p(T, delta_t):
    return p0 * ((T - delta_t) / T0) ** (-g0 / (beta_T * R))


def calculate_density(p, T):
    return p / (R * T)


def calculate_a(T):
    return (kappa * R * T) ** 0.5


def real_atmosphere(self, atmosphere, T, delta_t, hp, p):
    atmosphere["T"].append(self.calculate_t(delta_t, hp))
    atmosphere["p"].append(self.calculate_p(T, delta_t))
    atmosphere["density"].append(self.calculate_density(p, T))
    atmosphere["a"].append(self.calculate_a(T))
    atmosphere["Hp"].append(hp)

    return atmosphere


class Aircraft:
    def __init__(self):
        self.m_act = configurations.initial_mass
        self.W_act = self.m_act[-1] * g0


# 这部分是对的，每次都要重新计算速度
class Speed:
    def true_air_speed(self, T):  # 为什么我在外面line 123都写了configurations了，这里还要configurations
        TAS = configurations.constant_mach_number * self.calculate_a(T)
        return TAS
        # return configurations.constant_mach_number * atmosphere.calculate_a(atmosphere.calculate_t(delta_t, hp))

    def calibrate_air_speed(self, p, T):
        CAS = pow(
            (2 / mu)
            * (p0 / rho0)
            * (
                (
                    (
                        1
                        + self.calculate_p(T, delta_t)
                        / p0
                        * (
                            (
                                (
                                    1
                                    + mu
                                    / 2
                                    * self.calculate_density(p, T)
                                    / self.calculate_p(T, delta_t)
                                    * pow(self.true_air_speed(T), 2)
                                )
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
        return CAS


def calculate_hp_trans(speed, Ma):
    delta_trans = (
        pow(
            (1 + (kappa - 1) / 2 * pow(speed.calibrate_air_speed / a0, 2)),
            (kappa / (kappa - 1)),
        )
        - 1
    ) / (
        pow((1 + (kappa - 1) / 2 * pow(Ma, 2)), (kappa / (kappa - 1))) - 1
    )  # δ_trans
    theta_trans = pow(delta_trans, (-beta_T * R / g0))
    hp_trans = (1000 / 6.5) * (T0 * (1 - theta_trans))

    return hp_trans


class ThrustAndDrag:
    def drag(self, p, Ma, S, bank_angle):  # 这里加不加bank_angle???
        Cl = aircraft.m_act * g0 / (0.7 * p * pow(Ma, 2) * S * math.cos(bank_angle))
        # 在这里我选用这个式子来进行计算，因为压强是根据温度一步得到的，其他值都是一手值;上面的式子密度推导时用了压强，真空速用了压强和密度，不准
        Cd = (
            variables.parasitic_drag_coefficient
            + variables.induced_drag_coefficient * pow(Cl, 2)
        )
        Drag = 0.7 * p * pow(Ma, 2) * S * Cd
        return Drag

    def thrust(self, hp):
        Thr_maxclimb_ISA = variables.first_max_climb_thrust_coefficient * (
            1
            - real_atmosphere(atmosphere, delta_t, hp)["hp"][-1]
            / 0.3048
            / variables.second_max_climb_thrust_coefficient
            + variables.third_max_climb_thrust_coefficient
            * pow(real_atmosphere(atmosphere, delta_t, hp)["hp"][-1], 2)
        )

        Thr_maxclimb = Thr_maxclimb_ISA * (
            1
            - variables.second_thrust_temperature_coefficient
            * (delta_t - variables.first_thrust_temperature_coefficient)
        )

        Thr_maxcruise = variables.maximum_cruise_thrust_coefficient * Thr_maxclimb

        return Thr_maxcruise


class ROCD:
    def __init__(self):
        pass

    def calculate_rocd(self, hp, T, thrustanddrag):
        if hp[len(hp) - 1] >= 11000:
            _fM = 1.0
        else:
            _fM = pow(
                (
                    1
                    + (kappa * R * beta_T)
                    / (2 * g0)
                    * pow(configurations.constant_mach_number, 2)
                    * (T - delta_t)
                    / T
                ),
                -1,
            )

        ROCD_value = (
            (T - delta_t)
            / T
            * (
                (thrustanddrag.thrust - thrustanddrag.drag)
                * speed.true_air_speed(configurations)
            )
            / (aircraft.m_act[-1] * g0)
            * _fM
        )

        return ROCD_value

    def calculate_new_hight(self, hp, T):
        hp = ROCD.calculate_rocd(self, hp, T, thrustanddrag) * step_interval + hp
        return hp


class Distance:
    def __init__(self):
        pass

    # def calculate_range(self):
    #     Range_total.append(range_total[-1] + 速度 * step_interval)


class Fuel_consumption:
    def __init__(self):
        pass

    def fuel_flow(self, m_act):
        p = ...  # TODO: 计算压强
        Ma = ...  # TODO: 计算马赫数
        S = ...  # TODO: 计算参考面积
        bank_angle = ...  # TODO: 计算转弯角度
        thrust_specific_fuel_consumption = (
            variables.first_thrust_specific_fuel_consumption_coefficient
            * (
                1
                + speed.true_air_speed(configurations)
                / 0.5144
                / variables.second_thrust_specific_fuel_consumption_coefficient
            )
        )  # η is the thrust specific fuel consumption,[kg/(min·kN)]
        nominal_fuel_flow = (
            thrust_specific_fuel_consumption
            * thrustanddrag.drag(p, Ma, S, bank_angle)
            / 1000
        )  # f_nom is the nominal fuel flow,[kg/min]       注意，这里后期需要改成推力，迭代计算
        cruise_fuel_flow = (
            nominal_fuel_flow * variables.cruise_fuel_flow_correction_coefficient / 60
        )  # f_cr is the cruise fuel flow,[kg/s]
        m_act = m_act - cruise_fuel_flow * step_interval
        return m_act, cruise_fuel_flow


class FlightLimitations:
    def __init__(self, variables, aircraft, delta_t):
        self.variables = variables
        self.aircraft = aircraft  # 为什么这里要self它啊
        self.delta_t = delta_t
        self.minimum_mass = variables.minimum_mass
        # 这里到底有不要写成   self.minimum_mass = self.variables.minimum_mass  后面同理
        self.maximum_mass = variables.maximum_mass
        self.maximum_operating_speed = variables.maximum_operating_speed
        self.minimum_speed_coefficient = variables.minimum_speed_coefficient
        self.stall_speed_clean_configuration = variables.stall_speed_clean_configuration

        self.h_maxact = self.calculate_h_maxact()
        self.maximum_operating_mach = variables.maximum_operating_mach

    def calculate_h_maxact(self):
        delta_t = self.delta_t  # 这不跟前面是一样的吗，为什么要再次出现一遍啊
        variables = self.variables
        aircraft = self.aircraft


        h_maxact = min(
            variables.maximum_operating_altitude,
            variables.maximum_altitude_at_MTOW_and_ISA
            + variables.temperature_gradient_at_max_altitude
            * max(delta_t - variables.first_thrust_temperature_coefficient, 0)
            + variables.weight_gradient_on_max_altitude
            * (variables.maximum_mass - aircraft.m_act[-1]),
        )  # 这里未来可能会因为aircraft.m_act报错
        return h_maxact

    # 下面函数好像没啥用
    def equation(self, M, p, S):
        k = self.variables.lift_coefficient_gradient
        C_lb0_MEqual0 = self.variables.initial_buffet_onset_lift_coefficient_MEqual0
        return (
            k * M**3 - C_lb0_MEqual0 * M**2 + aircraft.W_act[-1] / (S * p * 0.583)
        )  # 这里未来可能会因为aircraft.W_act报错,用不用修改成weight

    def calculate_Mb(self, p, S):
        roots = np.roots(
            [
                self.variables.lift_coefficient_gradient,
                -self.variables.initial_buffet_onset_lift_coefficient_MEqual0,
                0,
                aircraft.W_act[-1] / (S * p * 0.583),
            ]
        )
        Mb_values = None
        for root in roots:
            if root.real > 0 and (Mb_values is None or root.real < Mb_values):
                Mb_values = root.real
        return Mb_values

    def calculate_V_CAS_Mb(self, p, density, S):
        CAS_Mb_values = pow(
            (2 / mu)
            * (p0 / rho0)
            * (
                (
                    (
                        1
                        + p
                        / p0
                        * (
                            (
                                (
                                    1
                                    + mu
                                    / 2
                                    * density
                                    / p
                                    * pow(self.calculate_Mb(p, S), 2)
                                )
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
        return CAS_Mb_values


# Validate data function
def validate_data(hp):
    if (
        real_atmosphere(atmosphere, delta_t, hp)["hp"][-1]
        <= flightlimitations.minimum_mass
        or aircraft.m_act[-1] >= flightlimitations.maximum_mass
    ):
        print("Invalid mass for", variables.plane_type)
        return False

    if real_atmosphere(atmosphere, delta_t, hp)["hp"][-1] > flightlimitations.h_maxact:
        print("Altitude exceeds maximum for", variables.plane_type)
        return False

    if speed.calibrate_air_speed() > flightlimitations.maximum_operating_speed:
        print("CAS exceeds maximum operating speed for", variables.plane_type)
        return False

    if (
        configurations.constant_mach_number > flightlimitations.variables
    ):  # maximum_operating_mach
        print("Mach number exceeds maximum operating mach for", variables.plane_type)
        return False

    if real_atmosphere(atmosphere, delta_t, hp)["hp"][
        -1
    ] >= 15000 * 0.3048 and speed.calibrate_air_speed() <= max(
        flightlimitations.minimum_speed_coefficient
        * flightlimitations.stall_speed_clean_configuration,
        flightlimitations.calculate_V_CAS_Mb(
            real_atmosphere(atmosphere, delta_t, hp)["p"][-1],
            atmosphere.calculate_density,
            variables.S,
        ),
        real_atmosphere(atmosphere, delta_t, hp)["density"][-1],
        variables.reference_wing_surface_area,
    ):
        print("CAS speed does not meet requirements")
        return False

    if (
        real_atmosphere(atmosphere, delta_t, hp)["hp"][-1] < 15000 * 0.3048
        and speed.calibrate_air_speed()
        <= flightlimitations.minimum_speed_coefficient
        * flightlimitations.stall_speed_clean_configuration
    ):
        print("CAS speed does not meet requirements")
        return False

    if (thrustanddrag.thrust - thrustanddrag.drag) / aircraft.m_act[
        -1
    ] > variables.maximum_longitudinal_acceleration_for_civil_flights:
        print("acceleration in longitudinal axis does not meet requirements")

    print("Data input is correct for", variables.plane_type)
    return True


# 上面的这个validation函数，我想改成可以记录次数，即数据正确，只在整个code运行完成后显示 data is correct，在中间某一步运行失败，即报错在哪个counter上运行失败了

# Initialize atmosphere, configurations, aircraft, and delta_t here
# atmosphere = Atmosphere()
configurations = Configurations(Path("./config.ini"))
performance_path = Path("./performance") / "A320.json"
variables = AircraftParameters.model_validate_json(performance_path.read_text())
aircraft = Aircraft(configurations, variables)
thrustanddrag = ThrustAndDrag()

delta_t = configurations.standard_msl_temperature - T0

# Initialize FlightLimitations and Speed instances
flightlimitations = FlightLimitations(variables, aircraft, delta_t)
speed = Speed(
    delta_t, aircraft.hp[-1]
)  # Note: Ensure hp is initialized before creating a Speed instance

# Calculate true airspeed and calibrated airspeed
tas = speed.true_air_speed(configurations)
cas = speed.calibrate_air_speed(
    delta_t, real_atmosphere(atmosphere, delta_t, aircraft.hp)["hp"][-1]
)

cas_mb = flightlimitations.calculate_V_CAS_Mb()

# Call the ThrustAndDrag class to get thrust values
thrustanddrag = ThrustAndDrag()
thrust_values = thrustanddrag.thrust()

while True:
    real_atmosphere(atmosphere, delta_t, aircraft.hp)
    # print(real_atmosphere(delta_t, hp)
