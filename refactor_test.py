# -*- coding: utf-8 -*-
# @Time : 2023/9/4 15:55
# @Author : Ludovic Li
# @Email : 13194626867@163.com
# @File : refactor_test.py
# @Project : chengxu20230830_1

from pathlib import Path
import numpy as np
from configurations import Configurations
from params import AircraftParameters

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

    def equation(self, M, p, S):
        k = self.variables.lift_coefficient_gradient
        C_lb0_MEqual0 = self.variables.initial_buffet_onset_lift_coefficient_MEqual0
        return k * M**3 - C_lb0_MEqual0 * M**2 + self.W_act[-1] / (S * p * 0.583)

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


def main():
    # 引入文件
    atmosphere = Atmosphere()

    configurations = Configurations(Path("./config.ini"))

    performance_path = Path("./performance") / "A320.json"
    variables = AircraftParameters.model_validate_json(performance_path.read_text())

    aircraft = Aircraft(configurations, variables)

    delta_T = configurations.standard_msl_temperature - T0
    QNE_initial = configurations.qne_initial
    Hp = [float(QNE_initial)]
    # print(Hp)
    T = [atmosphere.calculate_T(delta_T, Hp[-1])]
    p = [atmosphere.calculate_p(T[-1], delta_T)]
    density = [atmosphere.calculate_density(p[-1], T[-1])]
    a = [atmosphere.calculate_a(T[-1])]

    Mb = aircraft.calculate_Mb(p[-1], variables.reference_wing_surface_area)
    print("The lowest positive solution is:", Mb)
    V_CAS_Mb = []
    V_CAS_Mb.append(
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
                                (1 + mu / 2 * density[-1] / p[-1] * pow(Mb * a[-1], 2))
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
    # 将低速极限的mach number转化成CAS

    print(V_CAS_Mb)


if __name__ == "__main__":
    main()
