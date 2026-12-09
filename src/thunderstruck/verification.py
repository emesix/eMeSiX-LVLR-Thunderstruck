"""Active topology VERIFICATION under non-ideal hardware (ADR-0010). Not discovery: the expected configuration
is given by the user; the instrument checks the measurements against the prediction for that configuration.

Non-idealities (all ASSUME/VERIFY until measured on prototypes):
  - cell ON resistance tolerance
  - V-sense divider impedance and tolerance (sets the OFF impedance of a cell)
  - MOSFET leakage I_DSS (parallel to the divider, strongly temperature dependent)
  - measurement noise / residual uncertainty after calibration
Measurement policy against floating nodes: the voltage of an OFF cell is only evaluated in masks where it is
the *only* OFF cell (single-open); with two or more OFF cells in one path the voltage split is set by divider
and leakage tolerances and carries no topology information.
"""

import random
from dataclasses import dataclass

from thunderstruck.topology import Config, Node, TestSetup, canon, measure_raw, strings_config, structured_masks


@dataclass(frozen=True)
class Hardware:
    r_on_tol: float = 0.02  # +- relative, uniform (resistor tolerance + switch/shunt spread) - ASSUME
    r_div: float = 100e3  # ohm V-sense divider total - ASSUME (O-11)
    r_div_tol: float = 0.01  # +- relative - ASSUME
    i_dss_max: float = 100e-6  # A MOSFET leakage worst case, hot - VERIFY datasheet
    sigma_v: float = 0.010  # V  residual voltage uncertainty (1 sigma) - ASSUME (F-07)
    sigma_i: float = 0.040  # A  residual current uncertainty (1 sigma) - ASSUME (F-07)


@dataclass(frozen=True)
class Tolerance:
    abs_v: float = 0.10  # V
    abs_i: float = 0.20  # A  (5 sigma of sigma_i: keeps false rejects negligible over ~500 comparisons)
    rel: float = 0.05


def instance(n: int, hw: Hardware, ts: TestSetup, rng: random.Random) -> tuple[dict[int, float], dict[int, float]]:
    """One random physical build: per-cell ON and OFF resistances."""
    r_on = {k: ts.r_on * (1 + rng.uniform(-hw.r_on_tol, hw.r_on_tol)) for k in range(n)}
    r_off = {}
    for k in range(n):
        r_div = hw.r_div * (1 + rng.uniform(-hw.r_div_tol, hw.r_div_tol))
        i_dss = rng.uniform(0.0, hw.i_dss_max)
        r_leak = ts.v_set / i_dss if i_dss > 0 else float("inf")
        r_off[k] = 1 / (1 / r_div + 1 / r_leak)
    return r_on, r_off


def acquire(cfg: Config, masks: list[int], n: int, hw: Hardware, ts: TestSetup, rng: random.Random) -> list:
    r_on, r_off = instance(n, hw, ts, rng)
    data = []
    for m in masks:
        cells, (v, i) = measure_raw(cfg, m, n, ts, r_on, r_off)
        noisy = [(cv + rng.gauss(0, hw.sigma_v), ci + rng.gauss(0, hw.sigma_i)) for cv, ci in cells]
        data.append((noisy, (v + rng.gauss(0, hw.sigma_v), i + rng.gauss(0, hw.sigma_i))))
    return data


def verify(expected: Config, data: list, masks: list[int], n: int, ts: TestSetup, tol: Tolerance) -> list[str]:
    """Compare measurements with the nominal prediction for the expected configuration. Empty list = verified."""
    full = 2**n - 1
    issues = []
    for m, (cells, src) in zip(masks, data, strict=True):
        pred_cells, pred_src = measure_raw(expected, m, n, ts)
        single_open = bin(full ^ m).count("1") == 1
        for k in range(n):
            (v, i), (pv, pi) = cells[k], pred_cells[k]
            on = m >> k & 1
            if abs(i - pi) > tol.abs_i + tol.rel * abs(pi):
                issues.append(f"mask {m:#05x} CH{k + 1:02d} I {i:+.3f} vs {pi:+.3f}")
            if (on or single_open) and abs(v - pv) > tol.abs_v + tol.rel * abs(pv):
                issues.append(f"mask {m:#05x} CH{k + 1:02d} V {v:+.3f} vs {pv:+.3f}")
        if abs(src[1] - pred_src[1]) > tol.abs_i + tol.rel * abs(pred_src[1]):
            issues.append(f"mask {m:#05x} CH11 I {src[1]:.3f} vs {pred_src[1]:.3f}")
    return issues


# --------------------------------------------------------------------------- patch faults for nPmS configurations
def _strings(n_parallel: int, n_series: int) -> list[list[int]]:
    return [list(range(p * n_series, (p + 1) * n_series)) for p in range(n_parallel)]


def _net(strings: list[list[Node]]) -> Node:
    return canon(("P", tuple(("S", tuple(s)) for s in strings if s)))


def _cfg(net: Node, cells: list[int], reversed_cell: int | None = None) -> Config:
    return Config(net, tuple((c, -1 if c == reversed_cell else 1) for c in sorted(cells)))


def string_patch_faults(n_parallel: int, n_series: int) -> list[tuple[str, Config]]:
    """Single wiring faults on an nPmS patch: reversed, missing, bypassed, wrong string, unwanted bridge."""
    strs = _strings(n_parallel, n_series)
    allc = [c for s in strs for c in s]
    base = strings_config(n_parallel, n_series)
    faults: list[tuple[str, Config]] = []
    for k in allc:
        faults.append((f"reversed CH{k + 1:02d}", _cfg(base.net, allc, reversed_cell=k)))
        missing = [[("C", c) for c in s if c != k] for s in strs]
        faults.append((f"missing CH{k + 1:02d}", _cfg(_net(missing), [c for c in allc if c != k])))
        bypass = [[("W", 0) if c == k else ("C", c) for c in s] for s in strs]
        faults.append((f"bypassed CH{k + 1:02d}", _cfg(_net(bypass), [c for c in allc if c != k])))
    if n_parallel >= 2:
        for a in range(n_parallel):
            b = (a + 1) % n_parallel
            k = strs[a][-1]
            moved = [[("C", c) for c in s if c != k] for s in strs]
            moved[b].append(("C", k))
            faults.append((f"CH{k + 1:02d} in wrong string", _cfg(_net(moved), allc)))
        if n_series >= 2:
            for j in range(1, n_series):
                a, b = strs[0], strs[1]
                lower = ("P", (("S", tuple(("C", c) for c in a[:j])), ("S", tuple(("C", c) for c in b[:j]))))
                upper = ("P", (("S", tuple(("C", c) for c in a[j:])), ("S", tuple(("C", c) for c in b[j:]))))
                rest = [("S", tuple(("C", c) for c in s)) for s in strs[2:]]
                net = canon(("P", (("S", (lower, upper)), *rest)))
                faults.append((f"bridge string1/string2 after position {j}", _cfg(net, allc)))
    return faults


def all_on_mask(n: int) -> list[int]:
    return [2**n - 1]


STANDARD = {"1P10S": (1, 10), "2P5S": (2, 5), "5P2S": (5, 2), "10P1S": (10, 1)}


def monte_carlo(
    name: str,
    builds: int = 10,
    hw: Hardware = Hardware(),
    ts: TestSetup = TestSetup(),
    tol: Tolerance = Tolerance(),
    masks: list[int] | None = None,
    seed: int = 1,
) -> dict:
    """False-reject count on correct wiring and missed faults, over random hardware builds."""
    p, s = STANDARD[name]
    n = p * s
    masks = masks if masks is not None else structured_masks(n)
    rng = random.Random(seed)
    expected = strings_config(p, s)
    faults = string_patch_faults(p, s)
    false_rejects, missed = 0, set()
    for _ in range(builds):
        if verify(expected, acquire(expected, masks, n, hw, ts, rng), masks, n, ts, tol):
            false_rejects += 1
        for desc, wrong in faults:
            if not verify(expected, acquire(wrong, masks, n, hw, ts, rng), masks, n, ts, tol):
                missed.add(desc)
    return {"builds": builds, "faults": len(faults), "false_rejects": false_rejects, "missed": sorted(missed)}
