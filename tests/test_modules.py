"""ADR-0007: LC200 configurations and daisy-chain auxiliary supply (TS-LC-*, TS-AUX-*)."""

import pytest

from thunderstruck import modules as m
from thunderstruck.params import AuxBus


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
    assert m.module_aux_current() == pytest.approx(1 / 0.75 / 5 + 0.015)


def test_5v_single_pin_chain_does_not_reach_ten_modules():  # TS-AUX-02
    assert m.max_modules_per_feed() == 3
    v = m.chain_voltages(10)
    assert v[-1] < AuxBus().v_min_module
    with pytest.raises(m.VoltageCollapse):
        m.chain_voltages(20)


def test_feeding_both_ends_helps_but_5v_stays_marginal():
    v = m.chain_voltages(10, feed_both_ends=True)
    assert min(v) > AuxBus().v_min_module
    assert min(v) < 4.75  # only ~0.2 V headroom: no margin for longer jumpers or connector ageing


def test_12v_aux_bus_with_two_pins_per_rail_scales():  # TS-AUX-03 proposal
    aux = AuxBus(v_feed=12, v_min_module=10.8, n_pins_per_rail=2, i_pin_rating=3.0)
    assert m.max_modules_per_feed(aux) >= 20
    assert m.chain_voltages(10, aux)[-1] > 11.5
