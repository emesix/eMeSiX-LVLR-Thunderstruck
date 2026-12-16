"""Main controller (hoofdcontroller) system architecture numbers: HW-017, SFMEA-001.

Only interface arithmetic against the frozen LC200 RC2 and the requirements; no component selection.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class HeartbeatArm:
    """One heartbeat output of the main controller driving one SATA cable arm (HW-010 §2a, HC-1)."""

    v_source: float = 3.3  # ASSUME 3V3 logic on SYS_GND; level is open (HC-3)
    r_series_module: float = 1e3  # REQ  R305 per LC200 (RC2, frozen)
    r_pull_down_module: float = 10e3  # REQ  R306 per LC200 (RC2, frozen)
    modules: int = 5  # REQ  two arms of 1-in-5 (HW-010 §2a)

    @property
    def r_load(self) -> float:
        return (self.r_series_module + self.r_pull_down_module) / self.modules

    def i_source(self, r_out: float = 0.0) -> float:
        return self.v_source / (r_out + self.r_load)

    def v_module_input(self, r_out: float = 0.0) -> float:
        """Voltage at the module's isolator input (after R305/R306) when the source is high."""
        v_arm = self.v_source * self.r_load / (r_out + self.r_load)
        return v_arm * self.r_pull_down_module / (self.r_series_module + self.r_pull_down_module)

    def r_out_max(self, v_ih: float) -> float:
        """Largest source series resistance that still gives v_ih at the module input (nominal, no tolerances)."""
        k = self.r_pull_down_module / (self.r_series_module + self.r_pull_down_module)
        return self.r_load * (self.v_source * k / v_ih - 1)

    def i_short(self, r_out: float, v_other: float = 0.0) -> float:
        """Source current when the arm's heartbeat wire is shorted to a node at v_other (RS485_A/B, SYS_GND)."""
        return abs(self.v_source - v_other) / r_out


def shunt_signal(i: float, r_shunt: float) -> float:
    return i * r_shunt


def dynamic_range(i_full_scale: float, i_resolution: float) -> float:
    return i_full_scale / i_resolution
