"""Patch-panel topology validation (TS-DIAG-TOPO-*).

A patch configuration is a series-parallel (SP) network of a subset of the cells across the DUT/source,
each cell with an orientation (+1/-1). Unwired cells measure V=0, I=0. A switch mask selects which
cells are ON (bit k = cell k).

Electrical model per cell: ON -> r_on (bank + switch), OFF -> r_off (dominated by the V-sense dividers;
an ideal open makes series voltage division undefined). The source is a bench supply in CV/CC mode.

Each cell reports (V, I) in its own orientation; CH11 reports source (V, I). Two configurations are
*indistinguishable* for a mask set if every mask yields the same quantised measurement vector.

Node encoding (canonical, hashable):
    ("C", k)                 cell k
    ("S", (child, ...))      series, children in canonical order (series order is electrically irrelevant)
    ("P", (child, ...))      parallel
    ("W",)                   patch wire (bypass), not a cell, never measured
"""

import math
import random
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import cache
from itertools import combinations, product

Node = tuple


@dataclass(frozen=True)
class TestSetup:
    v_set: float = 5.0  # V   bench supply setpoint (current-limited self-test)
    i_lim: float = 3.0  # A   current limit
    r_on: float = 0.609  # ohm cell ON  (0.6 bank + switch + shunt)
    r_off: float = 1e5  # ohm cell OFF (sense divider dominated) - ASSUME
    q_v: float = 0.010  # V   measurement resolution used for distinguishability
    q_i: float = 0.050  # A


# --------------------------------------------------------------------------- enumeration
def _set_partitions(items: tuple) -> Iterator[list[tuple]]:
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for k in range(len(rest) + 1):
        for combo in combinations(rest, k):
            remaining = tuple(x for x in rest if x not in combo)
            for p in _set_partitions(remaining):
                yield [(first, *combo), *p]


@cache
def sp_networks(cells: tuple, forbid: str = "") -> tuple[Node, ...]:
    """All canonical SP networks on `cells` whose root type is not `forbid` ('S', 'P' or '')."""
    if len(cells) == 1:
        return (("C", cells[0]),)
    out = []
    for kind in ("S", "P"):
        if kind == forbid:
            continue
        for part in _set_partitions(cells):
            if len(part) < 2:
                continue
            for children in product(*(sp_networks(b, kind) for b in part)):
                out.append((kind, tuple(children)))
    return tuple(out)


def count_sp(n: int) -> int:
    return len(sp_networks(tuple(range(n))))


@dataclass(frozen=True)
class Config:
    net: Node | None  # None = nothing wired
    orient: tuple[tuple[int, int], ...]  # ((cell, +1/-1), ...)

    def cells(self) -> tuple[int, ...]:
        return tuple(c for c, _ in self.orient)


def configurations(n: int, orientations: bool = True, subsets: bool = True) -> Iterator[Config]:
    sizes = range(0 if subsets else n, n + 1)
    for k in sizes:
        for sub in combinations(range(n), k):
            nets = sp_networks(sub) if sub else (None,)
            signs = product((1, -1), repeat=k) if orientations else [(1,) * k]
            signs = list(signs)
            for net in nets:
                for s in signs:
                    yield Config(net, tuple(zip(sub, s, strict=True)))


# --------------------------------------------------------------------------- solver
R_WIRE = 1e-6


def _resistance(node: Node, r: dict[int, float]) -> float:
    kind = node[0]
    if kind == "W":
        return R_WIRE
    if kind == "C":
        return r[node[1]]
    rs = [_resistance(c, r) for c in node[1]]
    return sum(rs) if kind == "S" else 1.0 / sum(1.0 / x for x in rs)


def _distribute(node: Node, i: float, r: dict[int, float], out: dict[int, tuple[float, float]]) -> None:
    kind = node[0]
    if kind == "W":
        return
    if kind == "C":
        out[node[1]] = (i * r[node[1]], i)
        return
    if kind == "S":
        for c in node[1]:
            _distribute(c, i, r, out)
        return
    v = i * _resistance(node, r)
    for c in node[1]:
        _distribute(c, v / _resistance(c, r), r, out)


def measure_raw(
    cfg: Config,
    mask: int,
    n: int,
    ts: TestSetup = TestSetup(),
    r_on: dict[int, float] | None = None,
    r_off: dict[int, float] | None = None,
) -> tuple[list[tuple[float, float]], tuple[float, float]]:
    """Unquantised per-cell (V, I) in cell orientation + source (V, I). Optional per-cell resistances."""
    vi = {k: (0.0, 0.0) for k in range(n)}
    if cfg.net is None:
        return [vi[k] for k in range(n)], (ts.v_set, 0.0)
    r = {k: ((r_on or {}).get(k, ts.r_on) if mask >> k & 1 else (r_off or {}).get(k, ts.r_off)) for k in cfg.cells()}
    r_tot = _resistance(cfg.net, r)
    i = min(ts.v_set / r_tot, ts.i_lim)
    out: dict[int, tuple[float, float]] = {}
    _distribute(cfg.net, i, r, out)
    sign = dict(cfg.orient)
    for k, (v, ik) in out.items():
        vi[k] = (sign[k] * v, sign[k] * ik)
    return [vi[k] for k in range(n)], (i * r_tot, i)


def measure(cfg: Config, mask: int, n: int, ts: TestSetup = TestSetup()) -> tuple:
    """Quantised measurement vector: per-cell (V, I) in cell orientation + CH11 (V, I)."""
    cells, src = measure_raw(cfg, mask, n, ts)
    flat = [x for vi in cells for x in vi] + list(src)
    q = [ts.q_v, ts.q_i] * (n + 1)
    return tuple(round(x / s) for x, s in zip(flat, q, strict=True))


def signature(cfg: Config, masks: Iterable[int], n: int, ts: TestSetup = TestSetup()) -> tuple:
    return tuple(measure(cfg, m, n, ts) for m in masks)


# --------------------------------------------------------------------------- analysis
def all_masks(n: int) -> list[int]:
    return list(range(2**n))


def structured_masks(n: int) -> list[int]:
    """2n+2 masks: all off, all on, each cell alone, all but one."""
    full = 2**n - 1
    return sorted({0, full, *(1 << k for k in range(n)), *(full ^ (1 << k) for k in range(n))})


def indistinguishable_classes(
    n: int, masks: list[int], ts: TestSetup = TestSetup(), orientations: bool = True, subsets: bool = True
) -> list[list[Config]]:
    groups: dict[tuple, list[Config]] = defaultdict(list)
    for cfg in configurations(n, orientations, subsets):
        groups[signature(cfg, masks, n, ts)].append(cfg)
    return [g for g in groups.values() if len(g) > 1]


def greedy_mask_set(n: int, ts: TestSetup = TestSetup(), orientations: bool = False, subsets: bool = True) -> list[int]:
    """Small mask set achieving the same separation as all 2^n masks (greedy set cover on classes)."""
    cfgs = list(configurations(n, orientations, subsets))
    full = {c: signature(c, all_masks(n), n, ts) for c in cfgs}
    target = len(set(full.values()))
    per_mask = {m: [measure(c, m, n, ts) for c in cfgs] for m in all_masks(n)}
    chosen: list[int] = []
    keys = [()] * len(cfgs)
    while len(set(keys)) < target:
        best = max(per_mask, key=lambda m: len({k + (per_mask[m][j],) for j, k in enumerate(keys)}))
        chosen.append(best)
        keys = [k + (per_mask[best][j],) for j, k in enumerate(keys)]
    return chosen


def describe(cfg: Config) -> str:
    sign = dict(cfg.orient)

    def fmt(node: Node) -> str:
        if node[0] == "W":
            return "WIRE"
        if node[0] == "C":
            return f"{'+' if sign[node[1]] > 0 else '-'}CH{node[1] + 1:02d}"
        sep = " -- " if node[0] == "S" else " || "
        return "(" + sep.join(fmt(c) for c in node[1]) + ")"

    return "unwired" if cfg.net is None else fmt(cfg.net)


# --------------------------------------------------------------------------- n=10 sampling checks
def canon(node: Node | None) -> Node | None:
    """Canonical form independent of construction: flatten same-kind nesting, sort children."""
    if node is None or node[0] in ("C", "W"):
        return node
    kids = []
    for c in (canon(x) for x in node[1]):
        kids.extend(c[1] if c[0] == node[0] else [c])
    if len(kids) == 1:
        return kids[0]
    return (node[0], tuple(sorted(kids, key=repr)))


def random_config(n: int, rng: random.Random, p_unwired: float = 0.0) -> Config:
    cells = [k for k in range(n) if rng.random() >= p_unwired] or [0]

    def build(items: list[int], kind: str) -> Node:
        if len(items) == 1:
            return ("C", items[0])
        rng.shuffle(items)
        k = rng.randint(2, min(4, len(items)))
        cuts = sorted(rng.sample(range(1, len(items)), k - 1))
        blocks = [items[a:b] for a, b in zip([0, *cuts], [*cuts, len(items)], strict=True)]
        other = "P" if kind == "S" else "S"
        return (kind, tuple(build(b, other) for b in blocks))

    net = canon(build(list(cells), rng.choice("SP")))
    return Config(net, tuple((k, rng.choice((1, -1))) for k in sorted(cells)))


def _relabel(node: Node, m: dict[int, int]) -> Node:
    if node[0] == "C":
        return ("C", m.get(node[1], node[1]))
    if node[0] == "W":
        return node
    return (node[0], tuple(_relabel(c, m) for c in node[1]))


def _remove(node: Node, k: int) -> Node | None:
    if node[0] == "C":
        return None if node[1] == k else node
    if node[0] == "W":
        return node
    kids = [c for c in (_remove(x, k) for x in node[1]) if c is not None]
    if not kids:
        return None
    return kids[0] if len(kids) == 1 else (node[0], tuple(kids))


def patch_errors(cfg: Config) -> Iterator[tuple[str, Config]]:
    """Typical single patch mistakes: reversed cell, two cells swapped, one cell left unwired."""
    sign = dict(cfg.orient)
    cells = cfg.cells()
    for k in cells:
        yield f"reversed CH{k + 1:02d}", Config(cfg.net, tuple((c, -s if c == k else s) for c, s in cfg.orient))
    for a, b in combinations(cells, 2):
        net = canon(_relabel(cfg.net, {a: b, b: a}))
        orient = tuple(sorted(((b if c == a else a if c == b else c), s) for c, s in cfg.orient))
        yield f"swapped CH{a + 1:02d}/CH{b + 1:02d}", Config(net, orient)
    for k in cells:
        net = canon(_remove(cfg.net, k))
        yield f"unwired CH{k + 1:02d}", Config(net, tuple((c, s) for c, s in cfg.orient if c != k))
    _ = sign


def undetected_patch_errors(cfg: Config, n: int, masks: list[int], ts: TestSetup = TestSetup()) -> list[str]:
    """Patch errors that change the configuration but not the measured signature."""
    ref = signature(cfg, masks, n, ts)
    ref_key = (canon(cfg.net), tuple(sorted(cfg.orient)))
    missed = []
    for desc, err in patch_errors(cfg):
        if (canon(err.net), tuple(sorted(err.orient))) == ref_key:
            continue  # electrically identical (e.g. swapping two cells in the same symmetric position)
        if signature(err, masks, n, ts) == ref:
            missed.append(desc)
    return missed


# --------------------------------------------------------------------------- active topology discovery (FEAT-001)
def dependency_matrix(cfg: Config, n: int, ts: TestSetup = TestSetup(), drop: float = 0.1) -> list[list[bool]]:
    """D[k][j] = opening cell k (all others ON) removes the current through cell j.

    "Removes" = |I_j| falls below `drop` x its all-ON value. Uses only the n "all but one" masks.
    """
    full = 2**n - 1
    ref = measure(cfg, full, n, ts)
    d = [[False] * n for _ in range(n)]
    for k in range(n):
        m = measure(cfg, full ^ (1 << k), n, ts)
        for j in range(n):
            i_ref, i_open = abs(ref[2 * j + 1]), abs(m[2 * j + 1])
            d[k][j] = j != k and i_ref > 0 and i_open <= drop * i_ref
    return d


def series_branches(d: list[list[bool]]) -> list[frozenset[int]]:
    """Group cells that mutually kill each other's current: members of one strict series branch."""
    n = len(d)
    groups: list[frozenset[int]] = []
    seen: set[int] = set()
    for k in range(n):
        if k in seen:
            continue
        g = frozenset({k} | {j for j in range(n) if d[k][j] and d[j][k]})
        seen |= g
        groups.append(g)
    return sorted(groups, key=min)


def open_cell_voltages(cfg: Config, n: int, ts: TestSetup = TestSetup()) -> list[float]:
    """|V| across cell k when only k is open (V): the open-switch voltage signature."""
    full = 2**n - 1
    return [abs(measure(cfg, full ^ (1 << k), n, ts)[2 * k]) * ts.q_v for k in range(n)]


# --------------------------------------------------------------------------- topology-aware balance (CDR-001 F-01)
def balance_violations(
    cfg: Config,
    cells: list[tuple[float, float]],
    src: tuple[float, float],
    tol_v: float = 0.05,
    tol_i: float = 0.1,
    r_wiring: float = 0.0,
) -> list[str]:
    """KCL/KVL/power checks that follow the configured network instead of summing all cell currents.

    Series members must carry the same current (KCL); parallel members must see the same voltage (KVL);
    the network terminal must match CH11 after the wiring drop; sum of cell power + wiring loss = CH11 power.
    A naive "sum of cell currents = CH11" is wrong in series: the same branch current is counted per cell.
    """
    sign = dict(cfg.orient)
    issues: list[str] = []
    if not all(math.isfinite(x) for x in (*src, *(c for cell in cells for c in cell))):
        return ["invalid measurement (non-finite value)"]  # A2-05: NaN must never pass silently

    def walk(node: Node) -> tuple[float, float] | None:
        kind = node[0]
        if kind == "W":
            return None  # bypass wire: no local measurement
        if kind == "C":
            v, i = cells[node[1]]
            return sign[node[1]] * v, sign[node[1]] * i
        parts = [walk(c) for c in node[1]]
        known = [p for p in parts if p is not None]
        if not known:
            return None
        if kind == "S":
            i_ref = known[0][1]
            if any(abs(i - i_ref) > tol_i for _, i in known):
                issues.append(f"KCL series {describe_node(node)}: {[round(i, 3) for _, i in known]} A")
            return sum(v for v, _ in known), sum(i for _, i in known) / len(known)
        v_ref = known[0][0]
        if any(abs(v - v_ref) > tol_v for v, _ in known):
            issues.append(f"KVL parallel {describe_node(node)}: {[round(v, 3) for v, _ in known]} V")
        if len(known) < len(parts):
            return None  # a wire in parallel carries an unknown current
        return sum(v for v, _ in known) / len(known), sum(i for _, i in known)

    if cfg.net is None:
        return issues
    root = walk(cfg.net)
    v_src, i_src = src
    if root is not None:
        v_net, i_net = root
        if abs(i_net - i_src) > tol_i:
            issues.append(f"KCL terminal: network {i_net:.3f} A vs CH11 {i_src:.3f} A")
        if abs(v_net - (v_src - i_src * r_wiring)) > tol_v:
            issues.append(f"KVL terminal: network {v_net:.3f} V vs CH11 {v_src:.3f} V - wiring drop")
    p_cells = sum(cells[k][0] * cells[k][1] for k in cfg.cells())
    p_src = v_src * i_src - i_src**2 * r_wiring
    if abs(p_cells - p_src) > tol_v * abs(i_src) + tol_i * abs(v_src):
        issues.append(f"power: cells {p_cells:.2f} W vs CH11 {p_src:.2f} W")
    return issues


def describe_node(node: Node) -> str:
    if node[0] == "C":
        return f"CH{node[1] + 1:02d}"
    if node[0] == "W":
        return "wire"
    return node[0] + "(" + ",".join(describe_node(c) for c in node[1]) + ")"


def strings_config(n_parallel: int, n_series: int) -> Config:
    """nPmS = n parallel strings of m cells in series (ADR-0010 notation): 1P10S, 2P5S, 5P2S, 10P1S."""
    k = iter(range(n_parallel * n_series))
    strings = [("S", tuple(("C", next(k)) for _ in range(n_series))) for _ in range(n_parallel)]
    net = canon(("P", tuple(strings)))
    return Config(net, tuple((c, 1) for c in range(n_parallel * n_series)))
