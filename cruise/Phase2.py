# -*- coding: utf-8 -*-
# @Time : 2024/1/3 17:39
# @Author : Ludovic Li
# @Email : 13194626867@163.com
# @File : Phase2.py
# @Project : JiaGou

"""

level flight at cruise alt with changing cruise speed

"""

import json
import time

import pandas as pd

from configurations import Configurations
from main_2309091444 import phase1MainHandler
from utils_validate.const import Const
from utils_validate.utils import (
    get_density,
    get_pressure,
    get_CAS,
    calculate_distance,
    total_fuel,
    get_a,
    get_TAS,
    get_m_act,
    fuel_flow,
    get_drag,
)
from utils_validate.validate import (
    validate_data,
    calculate_h_maxact,
    calculate_Mb,
    calculate_V_CAS_Mb,
)


def get_increase_thrust(thrust, counter):
    if counter == 0:
        return thrust * 1.05
    if counter == 1:
        return thrust * 1.08
    return thrust * 1.12


def get_decrease_thrust(thrust, counter):
    if counter == 0:
        return thrust * 1.09
    if counter == 1:
        return thrust * 1.06
    return thrust * 1.05


def get_acceleration(thrust, drag, m_act):
    return (thrust - drag) / m_act


def get_newTAS(TAS, acceleration):
    return TAS + Const.step_interval * acceleration


class phase2MainHandler:
    PERFORMANCE_PATH = "../performance"

    def __init__(self, json_file, ini_file):
        with open(json_file, "r", encoding="utf-8") as json_file:
            self.performance_file = json.load(json_file)

        self.config = Configurations(ini_file)

        self.delta_T = self.config.standard_msl_temperature - Const.T0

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
        longitudinal_acceleration = [0]

        data_dic = {
            "temperature": temperature_list,
            "Hp": Hp_list,
            "Drag": Drag_list,
            "Thrust": Thrust_list,
            "ROCD": ROCD_list,
            "cruise_fuel_flow": cruise_fuel_flow_list,
            "TAS": TAS_list,
            "fuel": fuel_list,
            "second": second_list,
            "distance": distance_list,
            "mass": m_list,
            "longitudinal_acceleration": longitudinal_acceleration,
        }
        return data_dic

    @staticmethod
    def record(
        data_dic,
        T,
        Hp,
        drag,
        thrust,
        rocd_value,
        cruise_fuel_flow,
        TAS,
        fuel,
        second,
        distance,
        m_act,
        acceleration,
    ):
        data_dic["temperature"].append(T)
        data_dic["Hp"].append(Hp)
        data_dic["Drag"].append(drag)
        data_dic["Thrust"].append(thrust)
        data_dic["ROCD"].append(rocd_value)
        data_dic["cruise_fuel_flow"].append(cruise_fuel_flow)
        data_dic["TAS"].append(TAS)
        data_dic["fuel"].append(fuel)
        data_dic["second"].append(second)
        data_dic["distance"].append(distance)
        data_dic["mass"].append(m_act)
        data_dic["longitudinal_acceleration"].append(acceleration)

        return data_dic

    def run(self):
        handlerOfA320 = phase1MainHandler("../performance/A320.json", "../config.ini")
        data_dic_phase_1 = handlerOfA320.run()

        TAS = data_dic_phase_1["TAS"][-1]
        phase1_thrust = data_dic_phase_1["Thrust"][-1]
        m_act = data_dic_phase_1["mass"][-1]
        distance = data_dic_phase_1["distance"][-1]
        fuel = data_dic_phase_1["fuel"][-1]

        T = data_dic_phase_1["temperature"][-1]
        delta_T = self.config.standard_msl_temperature - Const.T0
        p = get_pressure(T, delta_T)
        Hp = data_dic_phase_1["Hp"][-1]
        density = get_density(p, T)

        a = get_a(T)
        target_TAS = get_TAS(self.config, a)

        data_dic = self.prepare_status_variables()
        counter = 0
        counter_for_thrust = 0

        while True:
            if data_dic["TAS"][-1] > 0.95 * target_TAS:
                thrust = get_decrease_thrust(phase1_thrust, counter_for_thrust)
                counter_for_thrust += 1
            else:
                thrust = get_increase_thrust(phase1_thrust, counter)
            drag = get_drag(m_act, p, T, TAS, self.performance_file, self.config)
            acceleration = get_acceleration(thrust, drag, m_act)
            CAS = get_CAS(p, density, TAS)
            W_act = m_act * Const.g0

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

            new_TAS = get_newTAS(TAS, acceleration)
            cruise_fuel_flow = fuel_flow(
                (TAS + new_TAS) / 2, self.performance_file, thrust
            )
            m_act = get_m_act(m_act, cruise_fuel_flow)
            fuel = total_fuel(cruise_fuel_flow, fuel)

            rocd_value = 0

            distance = calculate_distance(TAS) + distance
            second = Const.step_interval * (counter + 1)

            data_dic = self.record(
                data_dic,
                T,
                Hp,
                drag,
                thrust,
                rocd_value,
                cruise_fuel_flow,
                TAS,
                fuel,
                second,
                distance,
                m_act,
                acceleration,
            )

            if TAS >= target_TAS:
                break

            TAS = new_TAS
            counter += 1

        if self.are_first_four_digits_same(TAS, target_TAS):
            print(data_dic)
            print("Data input is correct for", self.performance_file["type"])
            return data_dic
        else:
            for key in data_dic:
                if data_dic[key]:
                    data_dic[key].pop()

            TAS = data_dic["TAS"][-1]
            thrust = data_dic["Thrust"][-1]
            drag = data_dic["Drag"][-1]
            m_act = data_dic["mass"][-1]
            acceleration = get_acceleration(thrust, drag, m_act)

            special_step_interval = (target_TAS - TAS) / acceleration
            cruise_fuel_flow = fuel_flow(
                (TAS + target_TAS) / 2,
                self.performance_file,
                thrust,
            )
            m_act = get_m_act(
                m_act, cruise_fuel_flow, step_interval=special_step_interval
            )
            drag = get_drag(m_act, p, T, TAS, self.performance_file, self.config)
            thrust = drag

            fuel = total_fuel(
                cruise_fuel_flow, fuel, step_interval=special_step_interval
            )
            rocd_value = 0
            distance = (
                calculate_distance(TAS, step_interval=special_step_interval) + distance
            )
            second = special_step_interval + data_dic["second"][-1]

            data_dic = self.record(
                data_dic,
                T,
                Hp,
                drag,
                thrust,
                rocd_value,
                cruise_fuel_flow,
                TAS,
                fuel,
                second,
                distance,
                m_act,
                acceleration,
            )

            stable_start_second = data_dic["second"][-1]

            m_act = data_dic["mass"][-1]
            TAS = data_dic["TAS"][-1]
            while True:
                stable_step_interval = Const.step_interval  # 1s
                second = stable_step_interval + second

                drag = get_drag(m_act, p, T, TAS, self.performance_file, self.config)
                thrust = drag
                cruise_fuel_flow = fuel_flow(
                    TAS,
                    self.performance_file,
                    thrust,
                )
                m_act = get_m_act(m_act, cruise_fuel_flow)

                fuel = total_fuel(cruise_fuel_flow, fuel)
                rocd_value = 0
                distance = calculate_distance(TAS) + distance
                acceleration = get_acceleration(thrust, drag, m_act)

                data_dic = self.record(
                    data_dic,
                    T,
                    Hp,
                    drag,
                    thrust,
                    rocd_value,
                    cruise_fuel_flow,
                    TAS,
                    fuel,
                    second,
                    distance,
                    m_act,
                    acceleration,
                )

                if second - stable_start_second > 60:
                    break

            return data_dic

    @staticmethod
    def are_first_four_digits_same(num1, num2):
        num1_scaled = int(num1 * 10000)
        num2_scaled = int(num2 * 10000)
        return num1_scaled == num2_scaled

    @staticmethod
    def out_put(data_dic):
        df = pd.DataFrame(data_dic)
        excel_file = "output_phase2.xlsx"
        df.to_excel(excel_file, index=False)


if __name__ == "__main__":
    time_start = time.time()

    handlerOfA320 = phase2MainHandler(
        "../performance/A320.json", "../config_phase2.ini"
    )
    data_dic = handlerOfA320.run()
    handlerOfA320.out_put(data_dic)

    time_end = time.time()
    time_spend = time_end - time_start
    print("totally used ", time_spend)
