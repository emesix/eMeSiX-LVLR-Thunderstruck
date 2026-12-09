"""Design parameters with provenance.

Status tags in comments:
  REQ     - requirement / user decision (docs/requirements.md)
  ASSUME  - engineering assumption, to be replaced by a measurement
  VERIFY  - datasheet-type value not yet checked against the selected part's datasheet
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Bank:
    r_each: float = 1.2  # REQ  ohm, external Al-housed resistor
    n_parallel: int = 2  # REQ
    p_each_rated: float = 100.0  # REQ  W nameplate (continuous rating on heatsink unverified)
    v_dc_max: float = 16.0  # REQ  V, either polarity
    v_ac_rms_max: float = 16.0  # REQ  V RMS
    n_cells: int = 10  # REQ

    @property
    def r_bank(self) -> float:
        return self.r_each / self.n_parallel


@dataclass(frozen=True)
class Switch:
    rds_hot_max: float = 4e-3  # REQ  ohm per MOSFET at operating temperature (design target)
    r_shunt: float = 0.5e-3  # REQ  ohm, four-terminal shunt between S1 and S2
    v_ds_rating: float = 60.0  # REQ  V minimum class, subject to transient analysis


@dataclass(frozen=True)
class CurrentSense:
    gain: float = 50.0  # REQ  INA181A2 (VERIFY gain error/offset/swing in datasheet)
    v_ref: float = 1.65  # REQ  buffered midscale reference
    adc_vfs: float = 3.3  # ASSUME STM32 ADC full scale = VDDA
    adc_bits: int = 12  # ASSUME STM32C0/G0 class
    swing_margin: float = 0.1  # ASSUME V from each rail usable at INA output (VERIFY output swing)


@dataclass(frozen=True)
class FaultCase:
    """Battery short through a cell (e.g. patch error bypassing the resistors). All ASSUME."""

    v_src: float = 12.8  # V  charged lead-acid / LFP nominal
    r_src: float = 5e-3  # ohm battery internal resistance (starter battery class)
    r_cable: float = 2e-3  # ohm patch + DUT cabling, round trip
    l_loop: float = 1e-6  # H   loop inductance (~1 uH per m of loop)
    i_pre: float = 26.7  # A   current flowing before the fault (cell at full load)
