#!/usr/bin/env python3
"""Compare the KiCad-exported netlist of the generated schematic with lc200_design.py.

kicad-cli sch export netlist --format kicadsexpr -o /tmp/lc200.net hardware/lc200/kicad/lc200.kicad_sch
python3 hardware/lc200/kicad/tools/check_netlist.py /tmp/lc200.net
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lc200_design as D  # noqa: E402

_TOK = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')


def parse(text):
    stack, cur = [], []
    for t in _TOK.findall(text):
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done, cur = cur, stack.pop()
            cur.append(done)
        else:
            cur.append(t[1:-1] if t.startswith('"') else t)
    return cur[0]


def kicad_nets(netfile) -> dict[str, set[tuple[str, str]]]:
    tree = parse(Path(netfile).read_text())
    nets_node = next(x for x in tree if isinstance(x, list) and x and x[0] == "nets")
    out = {}
    for net in nets_node[1:]:
        name = next(x[1] for x in net if isinstance(x, list) and x[0] == "name").split("/")[-1]
        nodes = set()
        for x in net:
            if isinstance(x, list) and x[0] == "node":
                ref = next(y[1] for y in x if isinstance(y, list) and y[0] == "ref")
                pin = next(y[1] for y in x if isinstance(y, list) and y[0] == "pin")
                if not ref.startswith("#"):
                    nodes.add((ref, pin))
        if nodes and not name.startswith("unconnected-"):
            out[name] = nodes
    return out


def diff(netfile) -> list[str]:
    got = kicad_nets(netfile)
    want = {k: set(v) for k, v in D.nets().items()}
    errors = [f"net {k}: {sorted(want[k] ^ got.get(k, set()))}" for k in want if got.get(k) != want[k]]
    errors += [f"extra net {k}" for k in got if k not in want]
    return errors


if __name__ == "__main__":
    errs = diff(sys.argv[1])
    print("\n".join(errs) if errs else f"netlist matches design: {len(D.nets())} nets")
    sys.exit(1 if errs else 0)
