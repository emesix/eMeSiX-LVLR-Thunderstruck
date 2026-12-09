"""RS-485 discovery of unaddressed LC200 modules by STM32 UID, with collision handling (TS-ADDR-01).

Protocol model (executable spec for firmware/controller):
  SEARCH(prefix, length)  every *unaddressed* module whose UID starts with `prefix` (first `length` bits)
                          replies with its UID (+ optional random nonce) in a fixed slot.
  ASSIGN(uid, addr)       every module with that UID takes RS-485 address `addr` and stops answering SEARCH.
  PING(addr)              the module(s) at `addr` reply (+ optional random nonce).

Bus outcome when several modules reply in the same slot:
  silence    nobody replied
  ok         a frame with valid CRC arrived
  collision  CRC / framing error

Two physical worst cases are modelled:
  capture            different frames collide but the dominant driver delivers one of them intact.
                     Hence: after every ASSIGN the same subtree is searched again; discovery ends only
                     when every branch is silent.
  identical frames   two modules with the same UID sending bit-identical frames at the same time superpose
                     into one valid frame. Then the bus CANNOT reveal the duplicate.

Duplicate-UID detection is therefore NOT guaranteed by the bus protocol:
  - with a random nonce in replies, identical UIDs produce different frames and are detected
    with high (not certain) probability; capture can still hide them;
  - the deterministic backstop is outside the bus: the discovered count / serials versus the configured
    instrument (identity.Instrument.check -> MISSING / DUPLICATE_SERIAL), and the active topology test.
"""

import random
from dataclasses import dataclass, field

UID_BITS = 96


class DuplicateUID(RuntimeError):
    pass


@dataclass
class SimModule:
    uid: int
    address: int | None = None


@dataclass
class SimBus:
    modules: list[SimModule]
    capture: bool = False  # True: colliding *different* frames may deliver one intact (dominant driver)
    nonce: bool = True  # True: replies carry a random nonce, so identical UIDs give different frames
    rng: random.Random = field(default_factory=lambda: random.Random(0))
    transactions: int = 0

    def _slot(self, responders: list[SimModule], payload_differs: bool) -> tuple[str, SimModule | None]:
        if not responders:
            return "silence", None
        if len(responders) == 1:
            return "ok", responders[0]
        if not (payload_differs or self.nonce):
            return "ok", responders[0]  # bit-identical superposition: indistinguishable from one module
        if self.capture and self.rng.random() < 0.5:
            return "ok", self.rng.choice(responders)
        return "collision", None

    def search(self, prefix: int, length: int) -> tuple[str, int | None]:
        self.transactions += 1
        shift = UID_BITS - length
        hits = [m for m in self.modules if m.address is None and (m.uid >> shift) == prefix]
        result, m = self._slot(hits, payload_differs=len({h.uid for h in hits}) > 1)
        return result, (m.uid if m else None)

    def assign(self, uid: int, addr: int) -> None:
        self.transactions += 1
        for m in self.modules:
            if m.uid == uid and m.address is None:
                m.address = addr

    def ping(self, addr: int) -> str:
        self.transactions += 1
        result, _ = self._slot([m for m in self.modules if m.address == addr], payload_differs=False)
        return result


def discover(bus: SimBus, first_address: int = 1, pings: int = 3) -> dict[int, int]:
    """Return {address: uid}. Raises DuplicateUID when the bus *reveals* a duplicate (not guaranteed)."""
    table: dict[int, int] = {}
    addr = first_address
    stack = [(0, 0)]
    while stack:
        prefix, length = stack.pop()
        result, uid = bus.search(prefix, length)
        if result == "silence":
            continue
        if result == "ok":
            bus.assign(uid, addr)
            if any(bus.ping(addr) != "ok" for _ in range(pings)):
                raise DuplicateUID(f"several modules answer at address {addr} (UID {uid:#x})")
            table[addr] = uid
            addr += 1
            stack.append((prefix, length))  # capture-safe: search the same subtree again
            continue
        if length == UID_BITS:
            raise DuplicateUID(f"collision on a complete UID {prefix:#x}")
        stack.extend([(prefix << 1 | 1, length + 1), (prefix << 1, length + 1)])
    return table
