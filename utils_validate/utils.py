import math

from .const import Const


def get_temperature(delta_T, Hp):
    return Const.T0 + delta_T + Const.beta_T * min(Hp, 11000)


def get_pressure(T, delta_T):
    return Const.p0 * ((T - delta_T) / Const.T0) ** (
        -Const.g0 / (Const.beta_T * Const.R)
    )


def get_delta_T(config):
    return config.standard_msl_temperature() - Const.T0


def get_density(p, T):
    return p / (Const.R * T)


def get_a(T):
    return (Const.kappa * Const.R * T) ** 0.5


def get_gravity(mass):
    return mass * Const.g0


def get_TAS(config, a):
    return config.constant_mach_number * a


def get_CAS(p, density, TAS):
    CAS = pow(
        (
            (2 / Const.mu)
            * (Const.p0 / Const.rho0)
            * (
                (
                    (
                        1
                        + p
                        / Const.p0
                        * (
                            (
                                (1 + Const.mu / 2 * density / p * pow(TAS, 2))
                                ** (1 / Const.mu)
                            )
                            - 1
                        )
                    )
                    ** Const.mu
                )
                - 1
            )
        ),
        0.5,
    )
    return CAS


def Thr_maxclimb_ISA(performance_file, Hp):
    thr_maxclimb_isa = performance_file["C_Tc1"] * (
        1
        - Hp / 0.3048 / performance_file["C_Tc2"]
        + performance_file["C_Tc3"] * pow(Hp, 2)
    )
    return thr_maxclimb_isa


def Thr_maxclimb(thr_maxclimb_isa, performance_file, delta_T):
    thr_maxclimb = thr_maxclimb_isa * (
        1 - performance_file["C_Tc5"] * (delta_T - performance_file["C_Tc4"])
    )
    return thr_maxclimb


def Thr_maxcruise(performance_file, thr_maxclimb):
    thr_maxcruise = performance_file["C_Tcr"] * thr_maxclimb
    return thr_maxcruise


def calculate_rocd(Hp, T, thrust, drag, config, delta_T, TAS, m_act):
    if Hp > 11000:
        fm = 1.0
    else:
        fm = pow(
            (
                1
                + (Const.kappa * Const.R * Const.beta_T)
                / (2 * Const.g0)
                * pow(config.constant_mach_number, 2)
                * (T - delta_T)
                / T
            ),
            -1,
        )

    rocd_value = (T - delta_T) / T * ((thrust - drag) * TAS) / (m_act * Const.g0) * fm

    return rocd_value


def calculate_distance(TAS, step_interval=Const.step_interval):
    local_distance = TAS * step_interval
    return local_distance


def fuel_flow(TAS, performance_file, thrust):
    thrust_specific_fuel_consumption = (
        performance_file["C_f1"] * (1 + TAS) / 0.5144 / performance_file["C_f2"]
    )
    # f_nom is the nominal fuel flow,[kg/min]       注意，这里后期需要改成推力，迭代计算
    nominal_fuel_flow = thrust_specific_fuel_consumption * thrust / 1000
    cruise_fuel_flow = (
        nominal_fuel_flow * performance_file["C_fcr"] / 60
    )  # f_cr is the cruise fuel flow,[kg/s]
    return cruise_fuel_flow


def get_m_act(m_act, cruise_fuel_flow, step_interval=Const.step_interval):
    return m_act - cruise_fuel_flow * step_interval


def total_fuel(cruise_fuel_flow, fuel, step_interval=Const.step_interval):
    return fuel + cruise_fuel_flow * step_interval


def calculate_Hp(ROCD, Hp, step_interval=Const.step_interval):
    Hp = Hp + ROCD * step_interval
    return Hp


def get_drag(m_act, p, T, TAS, performance_file, config):
    Cl = (
        m_act
        * Const.g0
        / (
            0.5
            * get_density(p, T)
            * pow(TAS, 2)  # phase1的真空速
            * performance_file["S"]
            * math.cos(config.bank_angle)
        )
    )
    Cd = performance_file["CD0_CR"] + performance_file["CD2_CR"] * pow(Cl, 2)
    return 0.5 * get_density(p, T) * pow(TAS, 2) * performance_file["S"] * Cd
