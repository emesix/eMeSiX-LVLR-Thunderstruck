"""LC200 module bank configurations and the daisy-chain aux supply (ADR-0007 §5; 5 V rejected, 12/24 V)."""

from .params import AuxBus, Bank


def config_resistance(n_series: int, n_parallel: int, bank: Bank = Bank()) -> float:
    """n_parallel strings of n_series modules (ADR-0010 notation: {n_parallel}P{n_series}S)."""
    return n_series * bank.r_bank / n_parallel


def config_current(v: float, n_series: int, n_parallel: int, bank: Bank = Bank()) -> float:
    return v / config_resistance(n_series, n_parallel, bank)


def module_current_in_config(v: float, n_series: int, n_parallel: int, bank: Bank = Bank()) -> float:
    """Current through each module (and each module's banana sockets)."""
    return config_current(v, n_series, n_parallel, bank) / n_parallel


def module_aux_current(aux: AuxBus = AuxBus(), v_in: float | None = None) -> float:
    """Worst-case current one module draws from the aux chain (constant-power isolated DC/DC)."""
    v = aux.v_feed if v_in is None else v_in
    return aux.p_iso_out / aux.eff_iso / v + aux.i_primary


def segment_resistance(aux: AuxBus = AuxBus()) -> float:
    """Round-trip resistance of one hop: two mated connectors + jumper, AUX+ and SYS_GND rails."""
    one_rail = (aux.r_cable_per_m * aux.cable_len + 2 * aux.r_contact) / aux.n_pins_per_rail
    return 2 * one_rail


class VoltageCollapse(RuntimeError):
    """Constant-power loads draw more current as voltage drops; past a point no operating point exists."""


def chain_voltages(n_modules: int, aux: AuxBus = AuxBus(), feed_both_ends: bool = False) -> list[float]:
    """Module input voltages along a chain fed from one end (iterated: constant-power loads).

    Raises VoltageCollapse when no stable operating point exists.
    """
    if feed_both_ends:
        half = (n_modules + 1) // 2
        left = chain_voltages(half, aux)
        return left + list(reversed(chain_voltages(n_modules - half, aux)))
    r = segment_resistance(aux)
    v = [aux.v_feed] * n_modules
    for _ in range(50):
        i = [module_aux_current(aux, vk) for vk in v]
        new, vk = [], aux.v_feed
        for k in range(n_modules):
            vk -= r * sum(i[k:])  # hop k carries every module from k onward
            new.append(vk)
        if min(new) < 0.3 * aux.v_feed:
            raise VoltageCollapse(f"{n_modules} modules: chain collapses")
        if max(abs(a - b) for a, b in zip(new, v, strict=True)) < 1e-6:
            return new
        v = new
    raise VoltageCollapse(f"{n_modules} modules: no converged operating point")


def first_hop_current(n_modules: int, aux: AuxBus = AuxBus()) -> float:
    v = chain_voltages(n_modules, aux)
    return sum(module_aux_current(aux, vk) for vk in v)


def max_modules_per_feed(aux: AuxBus = AuxBus(), limit: int = 64) -> int:
    """Largest chain length: last module >= v_min and first-hop current <= the derated rail limit."""
    best = 0
    for n in range(1, limit + 1):
        try:
            if chain_voltages(n, aux)[-1] < aux.v_min_module:
                break
        except VoltageCollapse:
            break
        if first_hop_current(n, aux) > aux.i_rail_limit:
            break
        best = n
    return best
