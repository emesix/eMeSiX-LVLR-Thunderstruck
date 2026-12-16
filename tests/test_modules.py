"""ADR-0007: LC200 configurations and daisy-chain auxiliary supply (TS-LC-*, TS-AUX-*)."""

import pytest

from thunderstruck import modules as m
from thunderstruck.params import AUX_5V_REJECTED, AUX_24V, AuxBus


@pytest.mark.parametrize(
    ("s", "p", "r", "i12"),
    [(1, 10, 0.06, 200.0), (2, 5, 0.24, 50.0), (5, 2, 1.5, 8.0), (10, 1, 6.0, 2.0)],
)
def test_lc200_bank_configurations(s, p, r, i12):  # user table 09-12-2026
    assert m.config_resistance(s, p) == pytest.approx(r)
    assert m.config_current(12, s, p) == pytest.approx(i12)


def test_per_module_current_independent_of_bank_size():  # TS-LC-04: banana sockets see one module only
    assert m.module_current_in_config(12, 1, 10) == pytest.approx(20.0)
    assert m.module_current_in_config(16, 1, 40) == pytest.approx(26.667, abs=1e-3)


def test_module_aux_current_worst_case():
    assert m.module_aux_current(AUX_5V_REJECTED) == pytest.approx(1 / 0.75 / 5 + 0.015)
    assert m.module_aux_current() == pytest.approx(1 / 0.75 / 12 + 0.015)


def test_5v_single_pin_chain_does_not_reach_ten_modules():  # TS-AUX-02: why 5 V was rejected
    aux = AUX_5V_REJECTED
    assert m.max_modules_per_feed(aux) == 2  # 1 A pin derated to 0.8 A
    assert m.chain_voltages(10, aux)[-1] < aux.v_min_module
    with pytest.raises(m.VoltageCollapse):
        m.chain_voltages(20, aux)


def test_feeding_both_ends_helps_but_5v_stays_marginal():
    v = m.chain_voltages(10, AUX_5V_REJECTED, feed_both_ends=True)
    assert min(v) > AUX_5V_REJECTED.v_min_module
    assert min(v) < 4.75  # only ~0.2 V headroom: no margin for longer jumpers or connector ageing


def test_12v_aux_bus_with_two_pins_per_rail_scales():  # TS-AUX-03
    assert m.max_modules_per_feed() >= 20
    assert m.chain_voltages(10)[-1] > 11.5


def test_24v_aux_bus_scales_furthest():  # TS-AUX-03
    assert m.max_modules_per_feed(AUX_24V) == 43  # 24 V -10 % = 21.6 V input limit
    assert m.first_hop_current(40, AUX_24V) < AUX_24V.i_rail_limit  # 40 modules within the derated rail limit
    assert m.first_hop_current(10, AUX_24V) < 0.6 * m.first_hop_current(10)


def test_parallel_pins_are_not_simply_additive():
    aux = AuxBus()
    assert aux.i_pin_rating * aux.n_pins_per_rail == 6.0  # theoretical sum
    assert aux.i_rail_limit == pytest.approx(3.0 * 0.8 / 0.65)  # worst pin, derated: ~3.7 A usable
    ideal = AuxBus(pin_derating=1.0, pin_share_worst=0.5)
    assert ideal.i_rail_limit == pytest.approx(6.0)  # only with perfect sharing and no derating


def test_aux_24v_is_selected():  # O-13 user decision; 12 V remains an alternative BOM option
    from thunderstruck.params import AUX_12V_ALT, AUX_SELECTED

    assert AUX_SELECTED is AUX_24V and AUX_12V_ALT.v_feed == 12.0


def test_system_aux_budget_fits_a_24v_5a_supply():  # RA-001 R21, HW-010 §10
    assert m.lc200_aux_worst() == pytest.approx(2.575, abs=1e-3)  # 1.333 W PS401 + 24 V x 51.75 mA primary limit
    total, margin = m.system_aux_budget()
    assert total == pytest.approx(60.75, abs=0.01)  # 10 x LC200 + 35 W ASSUME reservations
    assert margin == pytest.approx(1.98, abs=0.01)
    worst = AuxBus(v_feed=24.0 * 0.98, v_min_module=21.6, i_primary=(24.0 - 3.3) / 400.0)  # PSU -2 %, primary limit
    assert m.first_hop_current(10, worst) < worst.i_rail_limit  # one daisy feed carries 10 modules
    assert min(m.chain_voltages(10, worst)) > 21.6 + 1.5  # last module still >1.5 V inside the PS401 range
