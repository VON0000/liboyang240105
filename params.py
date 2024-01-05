from pydantic import BaseModel, Field


class AircraftParameters(BaseModel):
    plane_type: str = Field("A320", alias="type")

    # Initial values for the aircraft
    initial_mass: float = Field(0.62000E+02 * 1000, alias='m0')
    constant_mach_number: float = Field(0.75, alias='Ma')
    Standard_MSL_temperature: float = Field(288.15, alias='T_Loc')
    altitude_input: int = Field(9000, alias='h_input')

    # Common parameters defined for all aircraft types
    minimum_speed_coefficient_for_takeoff: float = Field(1.2, alias="C_VminTO")
    minimum_speed_coefficient: float = Field(1.3, alias="C_Vmin")
    maximum_cruise_thrust_coefficient: float = Field(0.95, alias="C_Tcr")

    maximum_longitudinal_acceleration_for_civil_flights: float = Field(
        2.0 * 0.3048, alias="al_max"
    )
    maximum_normal_acceleration_for_civil_flights: float = Field(
        5.0 * 0.3048, alias="an_max"
    )

    # Aircraft flight envelope parameters
    minimum_mass: float = Field(
        0.41800e02 * 1000, alias="m_min"
    )  # [tonnes] change [kg]
    maximum_mass: float = Field(
        0.73500e02 * 1000, alias="m_max"
    )  # [tonnes] change [kg]
    weight_gradient_on_max_altitude: float = Field(
        0.32000e00 * 0.3048, alias="G_w"
    )  # [feet/kg] change [m/kg]
    maximum_operating_speed: float = Field(
        0.35000e03 * 0.5144, alias="VMO"
    )  # CAS, [kt] change [m/s]
    maximum_operating_mach: float = Field(0.82, alias="MMO")
    maximum_operating_altitude: float = Field(
        0.39000e05 * 0.3048, alias="hMO"
    )  # [feet] change [m]
    maximum_altitude_at_MTOW_and_ISA: float = Field(
        0.36500e05 * 0.3048, alias="h_max"
    )  # [feet] change [m]
    temperature_gradient_at_max_altitude: float = Field(
        -0.40000e02 * 0.3048, alias="G_t"
    )  # [feet/K] change [m/K]
    reference_wing_surface_area: float = Field(0.12240e03, alias="S")
    initial_buffet_onset_lift_coefficient_MEqual0: float = Field(
        0.12100e01, alias="C_lb0_MEqual0"
    )
    lift_coefficient_gradient: float = Field(0.47000e00, alias="k")

    stall_speed_clean_configuration: float = Field(
        0.14660e03 * 0.5144, alias="V_stallCR"
    )  # CAS, [kt] change [m/s]
    parasitic_drag_coefficient: float = Field(
        0.28465e-01, alias="CD0_CR"
    )  # dimensionless
    induced_drag_coefficient: float = Field(
        0.40000e-01, alias="CD2_CR"
    )  # dimensionless
    first_max_climb_thrust_coefficient: float = Field(0.14059e06, alias="C_Tc1")
    second_max_climb_thrust_coefficient: float = Field(0.59699e05, alias="C_Tc2")
    third_max_climb_thrust_coefficient: float = Field(0.00000e00, alias="C_Tc3")
    first_thrust_temperature_coefficient: float = Field(0.61381e00, alias="C_Tc4")
    second_thrust_temperature_coefficient: float = Field(0.50200e-04, alias="C_Tc5")
    first_thrust_specific_fuel_consumption_coefficient: float = Field(
        0.78684e00, alias="C_f1"
    )
    second_thrust_specific_fuel_consumption_coefficient: float = Field(
        0.68708e04, alias="C_f2"
    )
    cruise_fuel_flow_correction_coefficient: float = Field(0.10140e01, alias="C_fcr")
    standard_cruise_CAS_between_3000_and_10000ft: float = Field(
        0.25000e03 * 0.5144, alias="V_cr1"
    )  # [kt] change [m/s]
    standard_cruise_CAS_between_10000_and_mach_transition_altitude: float = Field(
        0.30000e03 * 0.5144, alias="V_cr2"
    )  # [kt] change [m/s]
    standard_cruise_CAS_above_mach_transition_altitude: float = Field(
        0.78000e00, alias="Mcr"
    )


if __name__ == "__main__":
    # 写入文件
    params = AircraftParameters()
    with open("performance/A320.json", "wt", encoding="UTF-8") as f:
        f.write(params.model_dump_json(indent=2, by_alias=True))

    # 读取文件
    with open("performance/A320.json", "rt", encoding="UTF-8") as f:
        new_params = AircraftParameters.model_validate_json(f.read())
        print(new_params.model_dump_json(indent=2))
