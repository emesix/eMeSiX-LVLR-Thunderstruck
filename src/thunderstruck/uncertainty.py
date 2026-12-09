"""Current measurement uncertainty budget per LC200 (CDR-001 F-07). Resolution is not accuracy.

Sources: INA181 values from TI SBOS793H (VERIFIED, but specified at VS = 5 V); shunt TCR from Isabellenhuette
BVS-M datasheet (VERIFIED); the rest ASSUME until measured. Model evidence only - not a metrological claim.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class CurrentChain:
    r_shunt: float = 0.5e-3  # ohm
    shunt_tol: float = 0.01  # relative, initial - ASSUME (VERIFY selected part)
    shunt_tcr: float = 70e-6  # 1/K worst case 20 +- 50 ppm/K (BVS-M, VERIFIED)
    ina_gain_err: float = 0.01  # relative max (INA181, VERIFIED)
    ina_gain_drift: float = 20e-6  # 1/K max (VERIFIED)
    ina_offset: float = 150e-6  # V RTI max at VIN+ = 0 V (VERIFIED)
    ina_offset_drift: float = 1e-6  # V/K max (VERIFIED)
    adc_ref_err: float = 0.01  # relative, VDDA used as reference - ASSUME
    lsb: float = 0.0322  # A (TS-MEAS-03)
    cal_ref_unc: float = 0.002  # relative, reference used for calibration (CH11 / bench) - ASSUME


def current_budget(i: float, calibrated: bool, delta_t: float = 40.0, ch: CurrentChain = CurrentChain()) -> dict:
    """Absolute contributions in A at current i. Calibration removes initial gain/offset at the cal temperature;
    drift over delta_t (K, away from calibration temperature) and the calibration reference remain."""
    terms = {
        "shunt_tcr": abs(i) * ch.shunt_tcr * delta_t,
        "ina_gain_drift": abs(i) * ch.ina_gain_drift * delta_t,
        "ina_offset_drift": ch.ina_offset_drift * delta_t / ch.r_shunt,
        "quantisation": ch.lsb / math.sqrt(12),
    }
    if calibrated:
        terms["cal_reference"] = abs(i) * ch.cal_ref_unc
    else:
        terms |= {
            "shunt_tol": abs(i) * ch.shunt_tol,
            "ina_gain": abs(i) * ch.ina_gain_err,
            "ina_offset": ch.ina_offset / ch.r_shunt,
            "adc_ref": abs(i) * ch.adc_ref_err,
        }
    return {"terms": terms, "worst": sum(terms.values()), "rss": math.sqrt(sum(t * t for t in terms.values()))}
