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
    rds_cold_min: float = 0.7e-3  # ASSUME lowest plausible cold RDS(on) (a better part than required may be fitted)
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


# Worst case for *available* fault current: highest source voltage, lowest impedances (all ASSUME).
WORST_CASE_FAULT = FaultCase(
    v_src=14.6,  # V  LFP / lead-acid at end of charge
    r_src=2.5e-3,  # ohm  strong, warm starter battery
    r_cable=0.5e-3,  # ohm  short heavy cabling
    l_loop=0.3e-6,  # H   short loop -> fastest rise
)


@dataclass(frozen=True)
class AuxBus:
    """Daisy-chain auxiliary supply, independent of the DUT (all ASSUME/VERIFY until parts are chosen).

    5 V is rejected (ADR-0007 §5); 12 V vs 24 V is decided by price/availability (ADR-0007 §5).
    """

    v_feed: float = 12.0  # V   at the feeding end
    v_min_module: float = 10.8  # V   B12xxS input lower limit (VERIFY: nominal +-10 %)
    p_iso_out: float = 1.0  # W   isolated DC/DC fully loaded (worst case)
    eff_iso: float = 0.75  # -   DC/DC efficiency at full load (VERIFY)
    i_primary: float = 0.015  # A   RS-485 transceiver + isolator primary side
    r_cable_per_m: float = 0.084  # ohm/m single conductor, 24 AWG
    cable_len: float = 0.15  # m   module-to-module jumper
    n_pins_per_rail: int = 2  # parallel pins per rail (AUX+ and SYS_GND each)
    r_contact: float = 0.010  # ohm per pin per mated contact (VERIFY connector)
    i_pin_rating: float = 3.0  # A   per pin, connector datasheet rating (VERIFY connector)
    pin_derating: float = 0.8  # -   design derating of the pin rating (temperature, ageing) - ASSUME
    pin_share_worst: float = 0.65  # - share carried by the worst of the parallel pins (0.5 = ideal) - ASSUME

    @property
    def i_rail_limit(self) -> float:
        """Allowed rail current: the worst pin must stay within its derated rating.

        Parallel pins do not share equally (contact-resistance mismatch), so 2 x 3 A is not 6 A usable.
        """
        share = 1.0 if self.n_pins_per_rail == 1 else self.pin_share_worst
        return self.i_pin_rating * self.pin_derating / share


AUX_5V_REJECTED = AuxBus(v_feed=5.0, v_min_module=4.5, n_pins_per_rail=1, i_pin_rating=1.0)
AUX_24V = AuxBus(v_feed=24.0, v_min_module=21.6)
