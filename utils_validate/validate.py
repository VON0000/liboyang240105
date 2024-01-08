import sys

import numpy as np

from .const import Const


def calculate_h_maxact(performance_file, delta_T, m_act):
    h_maxact = min(
        performance_file["hMO"],
        performance_file["h_max"]
        + performance_file["G_t"] * max(delta_T - performance_file["C_Tc4"], 0)
        + performance_file["G_w"] * (performance_file["m_max"] - m_act),
    )
    return h_maxact


def calculate_Mb(p, performance_file, W_act):
    roots = np.roots(
        [
            performance_file["k"],
            -performance_file["C_lb0_MEqual0"],
            0,
            W_act / (performance_file["S"] * p * 0.583),
        ]
    )

    Mb_values = None
    for root in roots:
        if root.real > 0 and (Mb_values is None or root.real < Mb_values):
            Mb_values = root.real
    return Mb_values


def calculate_V_CAS_Mb(p, density, Mb_values):
    CAS_Mb_values = pow(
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
                            (1 + Const.mu / 2 * density / p * pow(Mb_values, 2))
                            ** (1 / Const.mu)
                        )
                        - 1
                    )
                )
                ** Const.mu
            )
            - 1
        ),
        0.5,
    )
    return CAS_Mb_values


def validate_data(
    performance_file,
    m_act,
    Hp,
    h_maxact,
    CAS,
    config,
    CAS_Mb_values,
    density,
    thrust,
    drag,
):
    try:
        m_act <= performance_file["m_min"] or m_act >= performance_file["m_max"]
    except:
        print("Invalid mass for", performance_file["type"])
        sys.exit(1)

    try:
        Hp > h_maxact
    except:
        print("Altitude exceeds maximum for", performance_file["type"])
        sys.exit(1)

    try:
        CAS > performance_file["VMO"]
    except:
        print("CAS exceeds maximum operating speed for", performance_file["type"])
        sys.exit(1)

    try:
        config.constant_mach_number > performance_file["MMO"]
    except:
        print(
            "Mach number exceeds maximum operating mach for", performance_file["type"]
        )
        sys.exit(1)

    try:
        Hp > 15000 * 0.3048 and CAS <= max(
            performance_file["V_stallCR"] * performance_file["C_Vmin"],
            CAS_Mb_values,
            density,
            performance_file["S"],
        )
    except:
        print("CAS speed does not meet requirements")
        sys.exit(1)

    try:
        (thrust - drag) / m_act > performance_file["al_max"]
    except:
        print("acceleration in longitudinal axis does not meet requirements")
        sys.exit(1)
