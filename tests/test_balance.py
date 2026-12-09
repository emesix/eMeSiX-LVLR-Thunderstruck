"""CDR-001 F-01: topology-dependent current/voltage/power balance instead of sum-of-cell-currents."""

from thunderstruck import topology as tp
from thunderstruck.topology import balance_violations, measure_raw, strings_config

N = 10
TEN_SERIES, TWO_STRINGS_OF_FIVE, TEN_PARALLEL = strings_config(1, 10), strings_config(2, 5), strings_config(10, 1)

FULL = 2**N - 1
TS = tp.TestSetup(v_set=12.0, i_lim=300.0)


def test_naive_sum_of_cell_currents_is_wrong_in_series():
    cells, (_, i_src) = measure_raw(TEN_SERIES, FULL, N, TS)
    assert abs(sum(i for _, i in cells) - 10 * i_src) < 1e-9  # same branch current counted ten times


def test_consistent_measurements_pass_for_all_standard_configs():
    for cfg in (TEN_SERIES, TWO_STRINGS_OF_FIVE, TEN_PARALLEL):
        cells, src = measure_raw(cfg, FULL, N, TS)
        assert balance_violations(cfg, cells, src) == []


def test_wrong_current_in_series_member_is_flagged():
    cells, src = measure_raw(TEN_SERIES, FULL, N, TS)
    cells[3] = (cells[3][0], cells[3][1] + 0.5)  # gain error or wrong calibration in CH04
    issues = balance_violations(TEN_SERIES, cells, src)
    assert any(s.startswith("KCL series") for s in issues)


def test_wrong_voltage_in_parallel_member_is_flagged():
    cells, src = measure_raw(TEN_PARALLEL, FULL, N, TS)
    cells[7] = (cells[7][0] + 0.2, cells[7][1])
    assert any(s.startswith("KVL parallel") for s in balance_violations(TEN_PARALLEL, cells, src))


def test_wiring_drop_is_accounted_for():
    cells, (v, i) = measure_raw(TWO_STRINGS_OF_FIVE, FULL, N, TS)
    r_wiring = 0.002
    v_ch11 = v + i * r_wiring  # CH11 sits at the source, before the patch cables
    assert balance_violations(TWO_STRINGS_OF_FIVE, cells, (v_ch11, i), r_wiring=r_wiring) == []
    assert balance_violations(TWO_STRINGS_OF_FIVE, cells, (v_ch11 + 0.5, i), r_wiring=r_wiring) != []
