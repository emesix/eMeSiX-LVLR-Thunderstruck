"""Current-sense chain and VDS diagnostics resolution (TS-MEAS-*)."""

import math

from .params import CurrentSense, Switch


def adc_lsb_v(cs: CurrentSense = CurrentSense()) -> float:
    return cs.adc_vfs / 2**cs.adc_bits


def ina_out_v(i: float, cs: CurrentSense = CurrentSense(), r_shunt: float = Switch().r_shunt) -> float:
    """Ideal INA181 output (no offset/gain error)."""
    return cs.v_ref + i * r_shunt * cs.gain


def current_lsb_a(cs: CurrentSense = CurrentSense(), r_shunt: float = Switch().r_shunt) -> float:
    return adc_lsb_v(cs) / (r_shunt * cs.gain)


def current_range_a(cs: CurrentSense = CurrentSense(), r_shunt: float = Switch().r_shunt) -> tuple[float, float]:
    """(negative, positive) current at which the INA output reaches its assumed swing limit."""
    k = r_shunt * cs.gain
    return (-(cs.v_ref - cs.swing_margin) / k, (cs.adc_vfs - cs.swing_margin - cs.v_ref) / k)


def effective_bits(bits: int, oversample: int) -> float:
    """Oversampling gain, valid only if noise >= ~1 LSB dithers the input."""
    return bits + 0.5 * math.log2(oversample)


def vds_lsb_v(v_span_pos: float, cs: CurrentSense = CurrentSense(), oversample: int = 1) -> float:
    """LSB referred to VDS for a symmetric +-v_span_pos front end biased to midscale."""
    return 2 * v_span_pos / 2 ** effective_bits(cs.adc_bits, oversample)


def rds_resolution_ohm(v_span_pos: float, i: float, cs: CurrentSense = CurrentSense(), oversample: int = 1) -> float:
    """Smallest RDS(on) step resolvable at drain current i (quantisation only, no offset/drift)."""
    return vds_lsb_v(v_span_pos, cs, oversample) / abs(i)


def clamp_series_resistor(v_off_max: float, v_clamp: float, i_clamp_max: float) -> float:
    """Series R so a fine-range VDS input survives the full off-state voltage."""
    return (v_off_max - v_clamp) / i_clamp_max
