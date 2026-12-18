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

import math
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
    offset_i: float = 0.16  # A  fixed per-channel offset per build, uniform +- (uncertainty.py drift terms)
    offset_v: float = 0.02  # V  fixed per-channel offset per build, uniform +- - ASSUME
    zero_avg: int = 16  # samples averaged for the all-OFF (auto-zero) mask


@dataclass(frozen=True)
class Tolerance:
    abs_v: float = 0.10  # V
    abs_i: float = 0.20  # A  (5 sigma of sigma_i: keeps false rejects negligible over ~500 comparisons)
    rel: float = 0.05
    zero_abs_i: float = 0.50  # A  raw all-OFF current must be a plausible offset (> offset_i + noise) - ASSUME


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
    off = [(rng.uniform(-hw.offset_v, hw.offset_v), rng.uniform(-hw.offset_i, hw.offset_i)) for _ in range(n)]
    data = []
    for m in masks:
        cells, (v, i) = measure_raw(cfg, m, n, ts, r_on, r_off)
        k = math.sqrt(hw.zero_avg) if m == 0 else 1.0
        noisy = [
            (cv + ov + rng.gauss(0, hw.sigma_v / k), ci + oi + rng.gauss(0, hw.sigma_i / k))
            for (cv, ci), (ov, oi) in zip(cells, off, strict=True)
        ]
        data.append((noisy, (v + rng.gauss(0, hw.sigma_v / k), i + rng.gauss(0, hw.sigma_i / k))))
    return data


def verify(
    expected: Config, data: list, masks: list[int], n: int, ts: TestSetup, tol: Tolerance, auto_zero: bool = True
) -> list[str]:
    """Compare measurements with the nominal prediction for the expected configuration. Empty list = verified.

    auto_zero: the all-OFF mask (always the first step) carries ~0 A in every cell, so it measures each
    channel's current offset for free; it is subtracted from every other mask (REVIEW-002 M6).
    """
    full = 2**n - 1
    issues = []
    values = [x for cells, src in data for x in (*(c for cell in cells for c in cell), *src)]
    if len(data) != len(masks) or any(len(cells) != n for cells, _ in data) or not all(map(math.isfinite, values)):
        return ["invalid or incomplete measurement set"]  # SFMEA-001 S-11/S-12: no verdict on missing data
    if auto_zero and 0 in masks:
        cells0, src0 = data[masks.index(0)]
        for k, (_, ci) in enumerate(cells0):
            if abs(ci) > tol.zero_abs_i:
                issues.append(f"all-off CH{k + 1:02d} raw I {ci:+.3f}: implausible zero")
        if abs(src0[1]) > tol.zero_abs_i:
            issues.append(f"all-off CH11 raw I {src0[1]:+.3f}: implausible zero")
    if auto_zero and 0 in masks:
        cells0, src0 = data[masks.index(0)]
        z = [ci for _, ci in cells0]
        data = [([(cv, ci - z[k]) for k, (cv, ci) in enumerate(cells)], (sv, si - src0[1])) for cells, (sv, si) in data]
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
        if abs(src[0] - pred_src[0]) > tol.abs_v + tol.rel * abs(pred_src[0]):  # HW-017 §5: CH11 U per mask
            issues.append(f"mask {m:#05x} CH11 V {src[0]:.3f} vs {pred_src[0]:.3f}")
    return issues


N_RES = 10  # REQ  ten RES positions on the bank (HW-019 §5: RLC cells are never part of the release plan)
SCALE_REL_TOL = 0.01  # ASSUME  CH11 U vs the independent V1 of the measurement piggyback at one point (A2-05)


def _valid_session(x) -> bool:
    return (isinstance(x, int) and not isinstance(x, bool) and x > 0) or (isinstance(x, str) and x != "")


def verify_for_release(
    expected: Config,
    data: list,
    mask_ids: list[int],
    n: int,
    ts: TestSetup,
    tol: Tolerance,
    session_ids: list,
    current_session,
    acked_masks: list[int] | None,
    scale_ref: tuple[float, float] | None,
) -> list[str]:
    """Gate for power release (TS-VER-01/02/05): the received plan must be the full structured set.

    verify() also accepts partial plans for experiments; release does not:
    - exactly the ten RES positions, each once, wired in one of the allowed standard networks (A2-04);
    - all-off first, every one of the 2n + 2 structured masks exactly once;
    - every record tagged with the controller's *current* session id, a non-empty str or positive int (CA-58, A2-04);
    - per record the mask the modules themselves acknowledged as switched (`acked_masks`), equal to the request: the
      measurement alone cannot tell mask 1 from 511 in 1P10S (A2-04);
    - one independent scale point: CH11 U against V1 of the measurement piggyback, same instant, within
      SCALE_REL_TOL (A2-05). A gain error that scales every record alike is invisible to the comparison itself.
    """
    issues = []
    allowed = {expected_config(p, q).net for p, q in STANDARD.values()}
    if n != N_RES or sorted(expected.cells()) != list(range(N_RES)) or expected.net not in allowed:
        return [f"release needs exactly the {N_RES} RES positions in an allowed standard network"]
    required = structured_masks(n)
    if not mask_ids or mask_ids[0] != 0:
        issues.append("plan must start with the all-off mask")
    if len(mask_ids) != len(set(mask_ids)):
        issues.append("duplicate mask in plan")
    missing = set(required) - set(mask_ids)
    extra = set(mask_ids) - set(required)
    if missing:
        issues.append(f"missing masks: {sorted(missing)}")
    if extra:
        issues.append(f"unexpected masks: {sorted(extra)}")
    if not _valid_session(current_session):
        issues.append("no valid current session id")
    elif session_ids is None or len(session_ids) != len(mask_ids) or any(s != current_session for s in session_ids):
        issues.append("measurements are not all from the current test session")
    if acked_masks is None or list(acked_masks) != list(mask_ids):
        issues.append("acknowledged masks do not match the requested plan")
    if (
        scale_ref is None
        or len(scale_ref) != 2
        or not all(isinstance(x, (int, float)) and math.isfinite(x) and x > 0 for x in scale_ref)
        or abs(scale_ref[0] / scale_ref[1] - 1) > SCALE_REL_TOL
    ):
        issues.append("no valid independent scale reference for CH11")
    if issues:
        return issues
    return verify(expected, data, mask_ids, n, ts, tol)


# --------------------------------------------------------------------------- patch faults for nPmS configurations
def _strings(n_parallel: int, n_series: int) -> list[list[int]]:
    return [list(range(p * n_series, (p + 1) * n_series)) for p in range(n_parallel)]


def _net(strings: list[list[Node]]) -> Node:
    return canon(("P", tuple(("S", tuple(s)) for s in strings if s)))


def _cfg(net: Node, cells: list[int], reversed_cell: int | None = None, base: dict[int, int] | None = None) -> Config:
    base = base or {}
    return Config(net, tuple((c, -base.get(c, 1) if c == reversed_cell else base.get(c, 1)) for c in sorted(cells)))


def expected_config(n_parallel: int, n_series: int, orient: dict[int, int] | None = None) -> Config:
    cfg = strings_config(n_parallel, n_series)
    return _cfg(cfg.net, list(cfg.cells()), base=orient)


def string_patch_faults(
    n_parallel: int, n_series: int, orient: dict[int, int] | None = None
) -> list[tuple[str, Config]]:
    """Single wiring faults on an nPmS patch: reversed, missing, bypassed, wrong string, unwanted bridge."""
    strs = _strings(n_parallel, n_series)
    allc = [c for s in strs for c in s]
    base = expected_config(n_parallel, n_series, orient)
    o = orient or {}
    faults: list[tuple[str, Config]] = []
    for k in allc:
        faults.append((f"reversed CH{k + 1:02d}", _cfg(base.net, allc, reversed_cell=k, base=o)))
        missing = [[("C", c) for c in s if c != k] for s in strs]
        faults.append((f"missing CH{k + 1:02d}", _cfg(_net(missing), [c for c in allc if c != k], base=o)))
        bypass = [[("W", 0) if c == k else ("C", c) for c in s] for s in strs]
        faults.append((f"bypassed CH{k + 1:02d}", _cfg(_net(bypass), [c for c in allc if c != k], base=o)))
    if n_parallel >= 2:
        for a in range(n_parallel):
            b = (a + 1) % n_parallel
            k = strs[a][-1]
            moved = [[("C", c) for c in s if c != k] for s in strs]
            moved[b].append(("C", k))
            faults.append((f"CH{k + 1:02d} in wrong string", _cfg(_net(moved), allc, base=o)))
        if n_series >= 2:
            for j in range(1, n_series):
                a, b = strs[0], strs[1]
                lower = ("P", (("S", tuple(("C", c) for c in a[:j])), ("S", tuple(("C", c) for c in b[:j]))))
                upper = ("P", (("S", tuple(("C", c) for c in a[j:])), ("S", tuple(("C", c) for c in b[j:]))))
                rest = [("S", tuple(("C", c) for c in s)) for s in strs[2:]]
                net = canon(("P", (("S", (lower, upper)), *rest)))
                faults.append((f"bridge string1/string2 after position {j}", _cfg(net, allc, base=o)))
    return faults


def all_on_mask(n: int) -> list[int]:
    """All-off (safety pre-check and auto-zero, always first) + all-on: the minimal mask set."""
    return [0, 2**n - 1]


STANDARD = {"1P10S": (1, 10), "2P5S": (2, 5), "5P2S": (5, 2), "10P1S": (10, 1)}


def monte_carlo(
    name: str,
    builds: int = 10,
    hw: Hardware = Hardware(),
    ts: TestSetup = TestSetup(),
    tol: Tolerance = Tolerance(),
    masks: list[int] | None = None,
    seed: int = 1,
    orient: dict[int, int] | None = None,
    auto_zero: bool = True,
) -> dict:
    """False-reject count on correct wiring and missed faults, over random hardware builds."""
    p, s = STANDARD[name]
    n = p * s
    masks = masks if masks is not None else structured_masks(n)
    rng = random.Random(seed)
    expected = expected_config(p, s, orient)
    faults = string_patch_faults(p, s, orient)
    false_rejects, missed = 0, set()
    for _ in range(builds):
        if verify(expected, acquire(expected, masks, n, hw, ts, rng), masks, n, ts, tol, auto_zero):
            false_rejects += 1
        for desc, wrong in faults:
            if not verify(expected, acquire(wrong, masks, n, hw, ts, rng), masks, n, ts, tol, auto_zero):
                missed.add(desc)
    return {"builds": builds, "faults": len(faults), "false_rejects": false_rejects, "missed": sorted(missed)}
