"""Universal Isolated AC/DC Switch (ADR-0009): the switch PCB has its own qualified limits; the load
(LC200 cartridge or a custom load) is a parameter checked against them, never hard-coded.

All limits are VERIFY until the two prototypes are qualified (electrically, thermally, metrologically).
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SwitchRating:
    v_dc_max: float = 16.0  # V   either polarity (REQ, TS-SYS-05)
    v_ac_rms_max: float = 16.0  # V RMS (REQ)
    i_meas_max: float = 50.0  # A   minimum current measurement range (REQ, TS-PWR-01)
    i_contact_rating: float = 32.0  # A   PCB-mounted 4 mm socket, nominal (VERIFY part, ADR-0009)
    contact_derating: float = 0.8  # -   design derating - ASSUME
    rds_hot: float = 2.0e-3  # ohm per FET at operating temperature (approx. datasheet graph, VERIFY)
    p_fet_cont_max: float = 3.0  # W   per FET continuous, board thermal limit - ASSUME (thermal qualification)

    @property
    def i_contact_cont(self) -> float:
        return self.i_contact_rating * self.contact_derating


@dataclass(frozen=True)
class Load:
    name: str
    r: float  # ohm nominal
    p_cont: float  # W   per cartridge, continuous, ONLY with qualified cooling (instrument limit: TS-THERM-05)
    r_tol: float = 0.05  # relative


LC200 = Load("LC200", r=0.6, p_cont=200.0)


def check(load: Load, sw: SwitchRating = SwitchRating()) -> dict:
    """Operating envelope of a load on the switch PCB. 'violations' block configuration; 'limits' constrain use."""
    r_min = load.r * (1 - load.r_tol)
    v_pk = max(sw.v_dc_max, sw.v_ac_rms_max * math.sqrt(2))
    i_pk = v_pk / r_min
    i_rms_max = max(sw.v_dc_max, sw.v_ac_rms_max) / r_min
    i_thermal = math.sqrt(load.p_cont / load.r)  # cartridge continuous current limit
    i_cont = min(i_rms_max, i_thermal)
    violations, limits = [], []
    if i_pk > sw.i_meas_max:
        violations.append(f"peak current {i_pk:.1f} A exceeds measurement range {sw.i_meas_max:.0f} A")
    if i_cont > sw.i_contact_cont:
        violations.append(f"continuous {i_cont:.1f} A exceeds derated contact {sw.i_contact_cont:.1f} A")
    # FET thermal time constants are short compared with load pulses: judge at the pulse current, not the average
    p_fet = i_rms_max**2 * sw.rds_hot
    if p_fet > sw.p_fet_cont_max:
        violations.append(f"FET dissipation {p_fet:.2f} W at pulse current exceeds {sw.p_fet_cont_max:.1f} W")
    p_full = max(sw.v_dc_max, sw.v_ac_rms_max) ** 2 / r_min  # worst case: lowest resistance
    if p_full > load.p_cont:
        limits.append(
            f"at full voltage the load takes {p_full:.0f} W > {load.p_cont:.0f} W: duty-limited to "
            f"{load.p_cont / p_full:.1%} (firmware-enforced only)"
        )
    if i_rms_max > sw.i_contact_cont:
        limits.append(f"pulse current {i_rms_max:.1f} A above derated contact rating: pulse qualification needed")
    return {"i_peak": i_pk, "i_cont": i_cont, "p_fet": p_fet, "violations": violations, "limits": limits}
