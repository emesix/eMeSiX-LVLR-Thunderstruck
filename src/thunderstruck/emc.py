"""Parasitic behaviour of the wire-wound power resistors (TS-EMC-*). All inductances are VERIFY inputs."""

import math


def parallel_coupled_inductance(l1: float, l2: float, m: float) -> float:
    """Equivalent inductance of two parallel inductors with mutual inductance m.

    m > 0: fields aid (same winding sense, same connection) -> L_eq rises toward (L+M)/2.
    m < 0: fields oppose (one resistor connected in reverse) -> L_eq falls toward (L-|M|)/2.
    """
    den = l1 + l2 - 2 * m
    if den <= 0:
        raise ValueError("unphysical coupling (|m| must be < sqrt(l1*l2))")
    return (l1 * l2 - m**2) / den


def coupling_to_mutual(k: float, l1: float, l2: float) -> float:
    return k * math.sqrt(l1 * l2)


def impedance(r: float, ind: float, f: float) -> complex:
    return complex(r, 2 * math.pi * f * ind)


def time_constant(r: float, ind: float) -> float:
    return ind / r


def turnoff_energy(ind: float, i: float) -> float:
    """Magnetic energy released into the clamp when the cell switches off."""
    return 0.5 * ind * i**2
