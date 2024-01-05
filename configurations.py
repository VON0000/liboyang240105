import configparser


class Configurations:
    def __init__(self, config_file="config.ini"):
        self.config = configparser.ConfigParser()
        self.config.read(config_file, encoding="utf-8")  # ?

    @property
    def initial_mass(self):
        initial_mass = self.config.getfloat("FLIGHT_PARAMETERS", "m0")
        return initial_mass

    @property
    def constant_mach_number(self):
        constant_mach_number = self.config.getfloat("FLIGHT_PARAMETERS", "Ma")
        return constant_mach_number

    @property
    def qne_initial(self):
        qne_initial = self.config.getfloat("FLIGHT_PARAMETERS", "QNE_initial")
        return qne_initial

    @property
    def range_goal(self):
        range_goal_kilometers = self.config.getfloat(
            "FLIGHT_PARAMETERS", "Range_goal_kilometers"
        )
        return range_goal_kilometers * 1000

    @property
    def standard_msl_temperature(self):
        standard_msl_temperature = self.config.getfloat("FLIGHT_PARAMETERS", "T_loc")
        return standard_msl_temperature

    @property
    def azimuth_angle(self):
        azimuth_angle = self.config.getfloat("FLIGHT_PARAMETERS", "azimuth_angle_ψ")
        return azimuth_angle

    @property
    def flight_path_angle(self):
        flight_path_angle = self.config.getfloat(
            "FLIGHT_PARAMETERS", "flight_path_angle_θ"
        )
        return flight_path_angle

    @property
    def bank_angle(self):
        bank_angle = self.config.getfloat("FLIGHT_PARAMETERS", "bank_angle_ϕ")
        return bank_angle


if __name__ == "__main__":
    conf = Configurations()
    Hp = [conf.qne_initial]  # ???????????????????????????
    Range_goal = conf.range_goal
    print(f"QNE_initial: {Hp[0]}")
    print(f"Range_goal: {Range_goal}")
