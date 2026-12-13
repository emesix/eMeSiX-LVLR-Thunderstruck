"""Design parameters with provenance.

Status tags in comments:
  REQ     - requirement / user decision (docs/requirements.md)
  ASSUME  - engineering assumption, to be replaced by a measurement
  VERIFY  - datasheet-type value not yet checked against the selected part's datasheet,
            or an approximate dimension still to be measured exactly
  MEASURED - physically measured on the real part (source and date in docs)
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


@dataclass(frozen=True)
class CapacitorSource:
    """Energy-limited DUT: the HiCap starter booster (HDA-05). ESR stays an assumption until measured (O-32)."""

    c: float = 200.0  # REQ  F, 2 x 16 V / 100 F modules connected in parallel (docs/scope.md)
    v_max: float = 16.0  # REQ  V, module rating and rev. A limit
    esr: float = 2.0e-3  # ASSUME ohm, deliberately low bound for both modules in parallel; no datasheet (O-32)
    r_cable: float = 0.5e-3  # ASSUME ohm, external loop, as WORST_CASE_FAULT
    l_loop: float = 0.3e-6  # ASSUME H, as WORST_CASE_FAULT

    @property
    def energy(self) -> float:
        return 0.5 * self.c * self.v_max**2

    def fault_case(self, i_pre: float = 26.7) -> FaultCase:
        """Stiff-source view, valid on the us..ms scale where the droop i*t/C is negligible."""
        return FaultCase(v_src=self.v_max, r_src=self.esr, r_cable=self.r_cable, l_loop=self.l_loop, i_pre=i_pre)


HICAP = CapacitorSource()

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

    5 V is rejected (ADR-0007 §5). 24 V is decided (O-13, user decision); 12 V stays an alternative BOM option.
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


# PS401 B2412S-1WR3 input envelope. VERIFY checked: YLPTEC B_S-1WR3 datasheet A2.1 (2024-07-19), p.1-2:
# input 21.6-26.4 V (24 V +-10 %), surge max 30 V (1 s). RA-001 R21: the AUX supply must stay inside this.
PS401_VIN_MIN = 21.6
PS401_VIN_MAX = 26.4
PS401_VIN_SURGE = 30.0
AUX_FEED_TOL = 0.10  # REQ RA-001 R21: AUX feed regulated 24 V +-10 % separate regulated PSU (HW-010 §10); never a charger

AUX_5V_REJECTED = AuxBus(v_feed=5.0, v_min_module=4.5, n_pins_per_rail=1, i_pin_rating=1.0)
AUX_24V = AuxBus(v_feed=24.0, v_min_module=21.6)
AUX_12V_ALT = AuxBus()  # alternative BOM configuration (same SIP-4 pinout)
AUX_SELECTED = AUX_24V  # REQ  O-13


@dataclass(frozen=True)
class Heatsink:
    """GoodWe donor heatsink, removed from the enclosure (docs/hardware/HW-001-goodwe-donor.md)."""

    mass: float = 2.2  # MEASURED kg, weighed 10-12-2026 (user)
    c_p: float = 900.0  # ASSUME J/(kg K), aluminium; alloy unknown
    length: float = 300.0  # VERIFY mm, approximate
    width: float = 170.0  # VERIFY mm, approximate; usable flat area still to measure (HW-05)
    alpha_cast: float = 4e-5  # ASSUME m^2/s thermal diffusivity, die-cast alloy (low bound)
    alpha_extruded: float = 8e-5  # ASSUME m^2/s, extruded 6063-class (high bound)

    @property
    def c_th(self) -> float:
        return self.mass * self.c_p


@dataclass(frozen=True)
class ResistorOutline:
    """Narrow aluminium-housed 100 W resistor, generic reference dimensions (HW-01: check the delivered parts)."""

    body_l: float = 60.0  # VERIFY mm
    body_w: float = 21.0  # VERIFY mm
    body_h: float = 16.0  # VERIFY mm
    total_l: float = 82.0  # VERIFY mm including solder lugs
