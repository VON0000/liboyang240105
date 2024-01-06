from pydantic import BaseModel, Field


class Const(BaseModel):
    T0: float = Field(288.15, alias="T0")
    p0: float = Field(101325, alias="p0")
    rho0: float = Field(1.225, alias="rho0")
    a0: float = Field(340.294, alias="a0")
    kappa: float = Field(1.4, alias="kappa")
    R: float = Field(287.05287, alias="R")
    g0: float = Field(9.80665, alias="g0")
    beta_T: float = Field(-0.0065, alias="beta_T")
    mu: float = Field((kappa - 1) / kappa, alias="mu")
    step_interval: int = Field(1, alias="step_interval")
