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


class Atmosphere:
    def __init__(self):
        # You can initialize constants like T0, beta_T, g0, R, and kappa here if they are not already defined
        pass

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
    def __init__(self, variables, aircraft, delta_T):
        self.variables = variables
        self.aircraft = aircraft  # 为什么这里要self它啊
        self.delta_T = delta_T
        self.minimum_mass = variables.minimum_mass
        # 这里到底有不要写成   self.minimum_mass = self.variables.minimum_mass  后面同理
        self.maximum_mass = variables.maximum_mass
        self.maximum_operating_speed = variables.maximum_operating_speed
        self.minimum_speed_coefficient = variables.minimum_speed_coefficient
        self.stall_speed_clean_configuration = variables.stall_speed_clean_configuration

        self.h_maxact = self.calculate_h_maxact()

    def calculate_h_maxact(self):
        delta_T = self.delta_T  # 这不跟前面是一样的吗，为什么要再次出现一遍啊
        variables = self.variables
        aircraft = self.aircraft

        h_maxact = min(
            variables.maximum_operating_altitude,
            variables.maximum_altitude_at_MTOW_and_ISA
            + variables.temperature_gradient_at_max_altitude
            * max(delta_T - variables.first_thrust_temperature_coefficient, 0)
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
        )  # 这里未来可能会因为aircraft.W_act报错

    def calculate_Mb(self, p, S):
        roots = np.roots(
            [
                self.variables.lift_coefficient_gradient,
                -self.variables.initial_buffet_onset_lift_coefficient_MEqual0,
                0,
                self.W_act[-1] / (S * p * 0.583),
            ]
        )
        Mb_values = None
        for root in roots:
            if root.real > 0 and (Mb_values is None or root.real < Mb_values):
                Mb_values = root.real
        return Mb_values

    def calculate_V_CAS_Mb(self):
        CAS_Mb_values = pow(
            (2 / mu)
            * (p0 / rho0)
            * (
                (
                    (
                        1
                        + self.p
                        / p0
                        * (
                            (
                                (
                                    1
                                    + mu
                                    / 2
                                    * self.density
                                    / self.p
                                    * pow(self.calculate_Mb(), 2)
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


def real_atmosphere(atmosphere, delta_T, Hp):
    T = []
    p = []
    density = []
    a = []

    for h in Hp:
        T_values = atmosphere.calculate_T(delta_T, h)
        p_values = atmosphere.calculate_p(T, delta_T)
        density_values = atmosphere.calculate_density(p, T)
        a_values = atmosphere.calculate_a(T)

        T.append(T_values)
        p.append(p_values)
        density.append(density_values)
        a.append(a_values)

    data = {"T": T, "p": p, "density": density, "a": a, "Hp": Hp}

    return data


# 这部分是对的，每次都要重新计算速度
class Speed:
    def __init__(self, delta_T, Hp):
        self.T = atmosphere.calculate_T(delta_T, Hp)
        self.p = atmosphere.calculate_p(self.T, delta_T)
        self.density = atmosphere.calculate_density(self.p, self.T)
        self.a = atmosphere.calculate_a(self.T)

    def true_air_speed(
        self, configurations
    ):  # 为什么我在外面line 123都写了configurations了，这里还要configurations
        TAS = configurations.constant_mach_number * self.a
        return TAS
        # return configurations.constant_mach_number * atmosphere.calculate_a(atmosphere.calculate_T(delta_T, Hp))

    def calibrate_air_speed(self):
        CAS = pow(
            (2 / mu)
            * (p0 / rho0)
            * (
                (
                    (
                        1
                        + self.p
                        / p0
                        * (
                            (
                                (
                                    1
                                    + mu
                                    / 2
                                    * self.density
                                    / self.p
                                    * pow(self.true_air_speed(configurations), 2)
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


def calculate_Hp_trans(speed, Ma):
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
    Hp_trans = (1000 / 6.5) * (T0 * (1 - theta_trans))

    return Hp_trans


# Initialize atmosphere, configurations, aircraft, and delta_T here
atmosphere = Atmosphere()
configurations = Configurations(Path("./config.ini"))
performance_path = Path("./performance") / "A320.json"
variables = AircraftParameters.model_validate_json(performance_path.read_text())
aircraft = Aircraft(configurations, variables)

# Initialize FlightLimitations and Speed instances
flightlimitations = FlightLimitations(variables, aircraft, delta_T)
speed = Speed()  # Note: Ensure Hp is initialized before creating a Speed instance

# Calculate true airspeed and calibrated airspeed
tas = speed.true_air_speed(configurations)
cas = speed.calibrate_air_speed()

cas_mb = flightlimitations.calculate_V_CAS_Mb()


class ThrustAndDrag:
    def drag(self, m_act, p, Ma, S, bank_angle):  # 这里加不加bank_angle???
        Cl = aircraft.m_act * g0 / (0.7 * p * pow(Ma, 2) * S * math.cos(bank_angle))
        # 在这里我选用这个式子来进行计算，因为压强是根据温度一步得到的，其他值都是一手值;上面的式子密度推导时用了压强，真空速用了压强和密度，不准
        Cd = (
            variables.parasitic_drag_coefficient
            + variables.induced_drag_coefficient * pow(Cl, 2)
        )
        Drag = 0.7 * p * pow(Ma, 2) * S * Cd
        return Drag

    def thrust(self, delta_T):
        Thr_maxclimb_ISA = variables.first_max_climb_thrust_coefficient * (
            1
            - real_atmosphere()["Hp"][-1]
            / 0.3048
            / variables.second_max_climb_thrust_coefficient
            + variables.third_max_climb_thrust_coefficient
            * pow(real_atmosphere()["Hp"][-1], 2)
        )

        Thr_maxclimb = Thr_maxclimb_ISA * (
            1
            - variables.second_thrust_temperature_coefficient
            * (delta_T - variables.first_thrust_temperature_coefficient)
        )

        Thr_maxcruise = variables.maximum_cruise_thrust_coefficient * Thr_maxclimb

        return Thr_maxcruise


# Call the ThrustAndDrag class to get thrust values
thrustanddrag = ThrustAndDrag()
thrust_values = thrustanddrag.thrust()


# Validate data function
def validate_data():
    if (
        real_atmosphere()["Hp"][-1] <= flightlimitations.minimum_mass
        or aircraft.m_act[-1] >= flightlimitations.maximum_mass
    ):
        print("Invalid mass for", variables.plane_type)
        return False

    if real_atmosphere()["Hp"][-1] > flightlimitations.h_maxact:
        print("Altitude exceeds maximum for", variables.plane_type)
        return False

    if speed.calibrate_air_speed()[-1] > flightlimitations.maximum_operating_speed:
        print("CAS exceeds maximum operating speed for", variables.plane_type)
        return False

    if configurations.constant_mach_number > flightlimitations.maximum_operating_mach:
        print("Mach number exceeds maximum operating mach for", variables.plane_type)
        return False

    if real_atmosphere()["Hp"][-1] >= 15000 * 0.3048 and speed.calibrate_air_speed()[
        -1
    ] <= max(
        flightlimitations.minimum_speed_coefficient
        * flightlimitations.stall_speed_clean_configuration,
        V_CAS_Mb[-1],
    ):
        print("CAS speed does not meet requirements")
        return False

    if (
        real_atmosphere()["Hp"][-1] < 15000 * 0.3048
        and speed.calibrate_air_speed()[-1]
        <= flightlimitations.minimum_speed_coefficient
        * flightlimitations.stall_speed_clean_configuration
    ):
        print("CAS speed does not meet requirements")
        return False

    print("Data input is correct for", variables.plane_type)
    return True


delta_T = configurations.standard_msl_temperature - T0
