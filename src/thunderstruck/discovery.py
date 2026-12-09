"""RS-485 discovery of unaddressed LC200 modules by STM32 UID, with collision handling (TS-ADDR-01).

Protocol model (executable spec for firmware/controller):
  SEARCH(prefix, length)  every *unaddressed* module whose UID starts with `prefix` (first `length` bits)
                          replies with its full UID after a fixed slot.
  ASSIGN(uid, addr)       the module with that UID takes RS-485 address `addr` and stops answering SEARCH.
  PING(addr)              exactly one reply expected.

Bus outcome of a SEARCH:
  silence    nobody matched
  ok         a frame with valid CRC arrived
  collision  CRC error / framing error

Worst case on RS-485: two drivers contend and one *dominates*, so the master receives a valid frame
from one module while another also answered ("capture"). The algorithm therefore never concludes
"only one module here" from a valid frame: after every ASSIGN it re-issues the same SEARCH, and the
discovery ends only when the root search returns silence.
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
    capture: bool = False  # True: collisions may deliver one responder's frame intact (worst case)
    rng: random.Random = field(default_factory=lambda: random.Random(0))
    transactions: int = 0

    def _matching(self, prefix: int, length: int) -> list[SimModule]:
        shift = UID_BITS - length
        return [m for m in self.modules if m.address is None and (m.uid >> shift) == prefix]

    def search(self, prefix: int, length: int) -> tuple[str, int | None]:
        self.transactions += 1
        hits = self._matching(prefix, length)
        if not hits:
            return "silence", None
        if len({m.uid for m in hits}) == 1 and len(hits) == 1:
            return "ok", hits[0].uid
        if self.capture and self.rng.random() < 0.5:
            return "ok", self.rng.choice(hits).uid  # dominant driver hides the others
        return "collision", None

    def assign(self, uid: int, addr: int) -> None:
        self.transactions += 1
        for m in self.modules:
            if m.uid == uid and m.address is None:
                m.address = addr

    def ping(self, addr: int) -> int:
        self.transactions += 1
        return sum(m.address == addr for m in self.modules)


def discover(bus: SimBus, first_address: int = 1) -> dict[int, int]:
    """Return {address: uid}. Raises DuplicateUID if two modules cannot be separated."""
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
            replies = bus.ping(addr)
            if replies != 1:
                raise DuplicateUID(f"{replies} modules took address {addr} (identical UID {uid:#x})")
            table[addr] = uid
            addr += 1
            stack.append((prefix, length))  # capture-safe: search the same subtree again
            continue
        if length == UID_BITS:
            raise DuplicateUID(f"collision on a complete UID {prefix:#x}")
        stack.extend([(prefix << 1 | 1, length + 1), (prefix << 1, length + 1)])
    return table
