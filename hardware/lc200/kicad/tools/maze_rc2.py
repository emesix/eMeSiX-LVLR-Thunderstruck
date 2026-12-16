"""Deterministic grid router for the connections freerouting leaves open (LC200 RC2, HW-015 §2).

Freerouting stalls on the dense signal field of the power board and its result jumps with every small change. This
module finishes the job reproducibly:

1. `stitch_islands`: every fill island of a refillable pour (ISO_DGND) gets a via to the same pour on another layer.
2. `complete`: the open connections that KiCad's DRC reports (JSON, item UUIDs) are routed one by one with A* on a
   0.05 mm grid. The obstacles are KiCad's own copper polygons, inflated by the netclass clearance; keep-out rule
   areas, the board edge and holes block too. Zone fills of the power nets are obstacles, the refillable pours not.

Same input, same output. Everything it adds is ordinary copper; the DRC after the run is the judge.
"""

import heapq
import json
import math
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pcbnew
from PIL import Image, ImageDraw

G = 0.05  # mm grid
VIA_COST = 25.0  # in grid steps
REFILL = ("ISO_DGND", "ISO_AGND")  # pours that are refilled after routing: not obstacles
BIG = 0.3  # clearance of the Power netclass
EDGE = 0.5  # copper to board edge
ERR = pcbnew.FromMM(0.005)


def _mm(v):
    return pcbnew.ToMM(v)


def _short(net):
    return net.split("/")[-1]


class Grid:
    def __init__(self, board, route_layers):
        self.board = board
        bb = board.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = _mm(bb.GetLeft()), _mm(bb.GetTop())
        self.nx = int(_mm(bb.GetWidth()) / G) + 2
        self.ny = int(_mm(bb.GetHeight()) / G) + 2
        self.copper = list(board.GetEnabledLayers().CuStack())
        self.route_layers = list(route_layers)
        self.label = {L: np.zeros((self.ny, self.nx), np.int32) for L in self.copper}
        self.big = {L: np.zeros((self.ny, self.nx), bool) for L in self.copper}
        self.keep_track = {L: np.zeros((self.ny, self.nx), bool) for L in self.copper}
        self.soft = {L: np.zeros((self.ny, self.nx), bool) for L in self.copper}  # rippable copper (router tracks)
        self.hist = {L: np.zeros((self.ny, self.nx), np.float32) for L in self.copper}  # rip-up history
        self.keep_via = np.zeros((self.ny, self.nx), bool)
        self.holes = np.zeros((self.ny, self.nx), bool)  # every drill, any net (hole-to-hole clearance)
        self.smd = np.zeros((self.ny, self.nx), bool)  # SMD pads, any net: no via-in-pad
        out = pcbnew.SHAPE_POLY_SET()
        board.GetBoardPolygonOutlines(out, True)
        self.outside = ~self.raster(out)
        self._build()

    # --- geometry ---------------------------------------------------------------------------------------------
    def cell(self, x, y):
        return int(round((x - self.x0) / G)), int(round((y - self.y0) / G))

    def mm(self, i, j):
        return self.x0 + i * G, self.y0 + j * G

    def raster(self, ps):
        img = Image.new("1", (self.nx, self.ny), 0)
        d = ImageDraw.Draw(img)
        for k in range(ps.OutlineCount()):
            d.polygon(self._pts(ps.Outline(k)), fill=1, outline=1)
            for h in range(ps.HoleCount(k)):
                d.polygon(self._pts(ps.Hole(k, h)), fill=0)
        return np.array(img, bool)

    def _pts(self, chain):
        return [
            ((_mm(p.x) - self.x0) / G, (_mm(p.y) - self.y0) / G)
            for p in (chain.CPoint(i) for i in range(chain.PointCount()))
        ]

    def shape(self, item, layer):
        ps = pcbnew.SHAPE_POLY_SET()
        if item.GetClass() == "ZONE":
            return self.raster(item.GetFilledPolysList(layer))
        item.TransformShapeToPolygon(ps, layer, 0, ERR, pcbnew.ERROR_OUTSIDE)
        return self.raster(ps)

    @staticmethod
    def dilate(a, r):
        """Disk dilation by r cells (no wrap-around)."""
        out = a.copy()
        ny, nx = a.shape
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if (dx or dy) and dx * dx + dy * dy <= r * r:
                    ys, yd = (slice(0, ny - dy), slice(dy, ny)) if dy >= 0 else (slice(-dy, ny), slice(0, ny + dy))
                    xs, xd = (slice(0, nx - dx), slice(dx, nx)) if dx >= 0 else (slice(-dx, nx), slice(0, nx + dx))
                    out[yd, xd] |= a[ys, xs]
        return out

    # --- obstacle map -----------------------------------------------------------------------------------------
    def _clearance(self, item):
        name = item.GetNetname()
        return _netclass(self.board, name).GetClearance() / 1e6 if name else 0.2

    def rippable(self, item):
        return (
            item.GetClass() in ("PCB_TRACK", "PCB_VIA") and not item.IsLocked() and self._clearance(item) < BIG - 1e-6
        )

    def _mark(self, item, layers, clear=False):
        code = item.GetNetCode()
        big = self._clearance(item) >= BIG - 1e-6
        soft = self.rippable(item)
        for L in layers:
            if L not in self.label:
                continue
            m = self.shape(item, L)
            if clear:
                m &= self.label[L] == code
                self.label[L][m] = 0
                self.soft[L][m] = False
                continue
            self.label[L][m] = code if code else -1
            self.soft[L][m] = soft
            if big:
                self.big[L] |= m

    def rip(self, items):
        """Take rippable items off the board and out of the map; redraw what else of their nets they covered."""
        codes = {t.GetNetCode() for t in items}
        for t in items:
            self._mark(t, [L for L in self.copper if t.IsOnLayer(L)], clear=True)
        for t in items:
            self.board.Remove(t)
            t.thisown = 0  # Remove() hands ownership to Python, which would free it under other live references
        for p in self.board.GetPads():
            if p.GetNetCode() in codes:
                self._mark(p, [L for L in self.copper if p.IsOnLayer(L)])
        for t in self.board.GetTracks():
            if t.GetNetCode() in codes:
                self._mark(t, [L for L in self.copper if t.IsOnLayer(L)])

    def add_item(self, item):
        self._mark(item, [L for L in self.copper if item.IsOnLayer(L)])
        if item.GetClass() == "PCB_VIA":
            i, j = self.cell(_mm(item.GetPosition().x), _mm(item.GetPosition().y))
            r = int(math.ceil(item.GetDrillValue() / 1e6 / 2 / G))
            self.holes[max(j - r, 0) : j + r + 1, max(i - r, 0) : i + r + 1] = True
        elif item.GetClass() == "PAD" and item.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            for L in (pcbnew.F_Cu, pcbnew.B_Cu):
                if item.IsOnLayer(L):
                    self.smd |= self.shape(item, L)

    def _build(self):
        b = self.board
        for fp in b.GetFootprints():
            for pad in fp.Pads():
                self.add_item(pad)
                if pad.HasHole():
                    ps = pcbnew.SHAPE_POLY_SET()
                    pad.TransformHoleToPolygon(ps, 0, ERR, pcbnew.ERROR_OUTSIDE)
                    self.holes |= self.raster(ps)
        for t in b.GetTracks():
            self.add_item(t)
        for z in b.Zones():
            if z.GetIsRuleArea():
                for L in self.copper:
                    if z.IsOnLayer(L):
                        m = self.raster(z.Outline())
                        if z.GetDoNotAllowTracks():
                            self.keep_track[L] |= m
                        if z.GetDoNotAllowVias():
                            self.keep_via |= m
            elif _short(z.GetNetname()) not in REFILL:
                self._mark(z, [L for L in self.copper if z.IsOnLayer(L)])

    def free(self, code, w, cl, via_d, rip=False):
        """Per routing layer: cells where a track centre of width w may go; plus where a via centre may go.
        rip=True: rippable copper of other nets does not block (the caller prices it)."""
        rc = lambda d: int(math.ceil(d / G + 0.5))  # noqa: E731  (cell-centre rounding: at most G/2 + G conservative)
        edge = self.dilate(self.outside, rc(EDGE + w / 2))
        tracks = {}
        via_block = self.dilate(self.outside, rc(EDGE + via_d / 2)) | self.keep_via
        via_block |= self.dilate(self.holes, rc(0.25 + via_d / 2)) | self.dilate(self.smd, rc(via_d / 2))
        for L in self.copper:
            lab = self.label[L]
            other = (lab != 0) & (lab != code)
            if rip:
                other &= ~self.soft[L]
            small = other & ~self.big[L]
            bigo = other & self.big[L]
            if L in self.route_layers:
                ob = self.dilate(small, rc(max(cl, 0.15) + w / 2)) | self.dilate(bigo, rc(BIG + w / 2))
                ob |= self.dilate(self.keep_track[L], rc(w / 2)) | edge | self.dilate(self.holes, rc(0.25 + w / 2))
                tracks[L] = ~ob
            via_block |= self.dilate(small, rc(max(cl, 0.15) + via_d / 2)) | self.dilate(bigo, rc(BIG + via_d / 2))
        return tracks, ~via_block


# --- search ---------------------------------------------------------------------------------------------------
STEPS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0)] + [
    (dx, dy, math.sqrt(2)) for dx in (1, -1) for dy in (1, -1)
]


def astar(grid, tracks, vias, sources, goals, price=None, vprice=None):
    """sources/goals: {(layer, i, j)}. price[L]: extra cost per cell (rip-up), vprice for a via. Returns the path."""
    if not sources or not goals:
        return None
    gi = [g[1] for g in goals]
    gj = [g[2] for g in goals]
    bx0, bx1, by0, by1 = min(gi), max(gi), min(gj), max(gj)

    def h(i, j):
        dx = max(bx0 - i, 0, i - bx1)
        dy = max(by0 - j, 0, j - by1)
        return max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)

    layers = list(tracks)
    dist, prev, pq = {}, {}, []
    for s in sources:
        dist[s] = 0.0
        heapq.heappush(pq, (h(s[1], s[2]), 0.0, s))
    while pq:
        _, d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e18):
            continue
        if u in goals:
            path = [u]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return path[::-1]
        L, i, j = u
        nxt = []
        for dx, dy, c in STEPS:
            a, b = i + dx, j + dy
            if 0 <= a < grid.nx and 0 <= b < grid.ny and (tracks[L][b, a] or (L, a, b) in goals):
                nxt.append(((L, a, b), c + (price[L][b, a] if price else 0.0)))
        if vias[j, i]:
            vc = VIA_COST + (vprice[j, i] if vprice is not None else 0.0)
            nxt += [((M, i, j), vc) for M in layers if M != L and tracks[M][j, i]]
        for v, c in nxt:
            nd = d + c
            if nd < dist.get(v, 1e18):
                dist[v], prev[v] = nd, u
                heapq.heappush(pq, (nd + h(v[1], v[2]), nd, v))
    return None


def _cells(grid, item, layers):
    out = set()
    for L in layers:
        if item.IsOnLayer(L):
            ys, xs = np.nonzero(grid.shape(item, L))
            out |= {(L, int(x), int(y)) for x, y in zip(xs, ys, strict=True)}
    return out


def _anchor(item, layer, x, y):
    """Point on the item's copper to snap a path end to: pad/via centre, nearest point on a track, else the cell."""
    try:
        return _snap(item, x, y)
    except (AttributeError, TypeError):  # a stale item (ripped this round): the cell lies on its copper anyway
        return x, y


def _snap(item, x, y):
    if item is None:
        return x, y
    c = item.GetClass()
    if c in ("PCB_VIA", "PAD"):
        p = item.GetPosition()
        return _mm(p.x), _mm(p.y)
    if c == "PCB_TRACK":
        sx, sy, ex, ey = (_mm(v) for v in (item.GetStart().x, item.GetStart().y, item.GetEnd().x, item.GetEnd().y))
        dx, dy = ex - sx, ey - sy
        L2 = dx * dx + dy * dy
        u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - sx) * dx + (y - sy) * dy) / L2))
        return sx + u * dx, sy + u * dy
    return x, y


def _emit(grid, path, net, w, via, a_item, b_item):
    """Cell path -> tracks and vias (collinear runs merged; ends snapped to the items)."""
    b = grid.board
    added = []
    pts = [(L, *grid.mm(i, j)) for L, i, j in path]
    pts[0] = (pts[0][0], *_anchor(a_item, pts[0][0], pts[0][1], pts[0][2]))
    pts[-1] = (pts[-1][0], *_anchor(b_item, pts[-1][0], pts[-1][1], pts[-1][2]))
    run = [pts[0]]

    def flush(run):
        keep = [run[0]]
        for k in range(1, len(run) - 1):
            (x0, y0), (x1, y1), (x2, y2) = keep[-1][1:], run[k][1:], run[k + 1][1:]
            if abs((x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1)) > 1e-9:
                keep.append(run[k])
        keep.append(run[-1])
        for p, q in zip(keep, keep[1:], strict=False):
            if math.hypot(q[1] - p[1], q[2] - p[2]) < 1e-6:
                continue
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcbnew.VECTOR2I_MM(p[1], p[2]))
            t.SetEnd(pcbnew.VECTOR2I_MM(q[1], q[2]))
            t.SetWidth(pcbnew.FromMM(w))
            t.SetLayer(p[0])
            t.SetNet(net)
            b.Add(t)
            added.append(t)

    for p in pts[1:]:
        if p[0] != run[-1][0]:
            flush(run) if len(run) > 1 else None
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I_MM(p[1], p[2]))
            v.SetWidth(pcbnew.FromMM(via[0]))
            v.SetDrill(pcbnew.FromMM(via[1]))
            v.SetNet(net)
            b.Add(v)
            added.append(v)
            run = [p]
        else:
            run.append(p)
    if len(run) > 1:
        flush(run)
    return added


# --- islands --------------------------------------------------------------------------------------------------
def stitch_islands(board, net, via, route_layers):
    """One via per fill island of `net` that does not overlap an island of the same net on another layer through a
    via already: put a via where the island and a fill of the same net on another layer overlap and the via fits."""
    grid = Grid(board, route_layers)
    code = board.FindNet(net).GetNetCode() if board.FindNet(net) else 0
    _, vias = grid.free(code, 0.2, 0.2, via[0])
    zones = [z for z in board.Zones() if not z.GetIsRuleArea() and _short(z.GetNetname()) == net]
    fills = {}
    for z in zones:
        for L in grid.copper:
            if z.IsOnLayer(L):
                fills.setdefault(L, np.zeros((grid.ny, grid.nx), bool))
                fills[L] |= grid.raster(z.GetFilledPolysList(L))
    viapos = np.zeros((grid.ny, grid.nx), bool)
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA" and t.GetNetCode() == code:
            i, j = grid.cell(_mm(t.GetPosition().x), _mm(t.GetPosition().y))
            viapos[j, i] = True
    n = 0
    for z in zones:
        for L in grid.copper:
            if not z.IsOnLayer(L):
                continue
            polys = z.GetFilledPolysList(L)
            for k in range(polys.OutlineCount()):
                one = pcbnew.SHAPE_POLY_SET()
                one.AddOutline(polys.Outline(k))
                for hh in range(polys.HoleCount(k)):
                    one.AddHole(polys.Hole(k, hh))
                isl = grid.raster(one)
                if (isl & Grid.dilate(viapos, int(via[0] / G) + 1)).any():
                    continue
                others = np.zeros_like(isl)
                for M, f in fills.items():
                    if M != L:
                        others |= f
                cand = isl & others & vias
                cand &= ~Grid.dilate(~isl, int(via[0] / 2 / G) + 1)  # via fully inside the island
                ys, xs = np.nonzero(cand)
                if len(xs) == 0:
                    continue
                k0 = len(xs) // 2
                x, y = grid.mm(int(xs[k0]), int(ys[k0]))
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(pcbnew.VECTOR2I_MM(x, y))
                v.SetWidth(pcbnew.FromMM(via[0]))
                v.SetDrill(pcbnew.FromMM(via[1]))
                v.SetNet(board.FindNet(net))
                board.Add(v)
                viapos[ys[k0], xs[k0]] = True
                n += 1
    return n


# --- driver ---------------------------------------------------------------------------------------------------
def unconnected(board):
    """DRC (kicad-cli, JSON) on the saved board: list of the nets with an open connection, one entry per pair."""
    path = str(Path(board.GetFileName()).resolve())
    board.Save(path)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "drc.json"
        subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "-o", str(out), path],
                       capture_output=True, text=True)  # fmt: skip
        d = json.loads(out.read_text())
    nets = []
    for u in d["unconnected_items"]:
        item = board.ResolveItem(pcbnew.KIID(u["items"][0]["uuid"]), True)
        if item is not None:
            nets.append(item.Cast().GetNetname())
    return nets


def _netclass(board, name):
    return board.GetDesignSettings().m_NetSettings.GetEffectiveNetClass(name)


def clusters(board, code):
    """Connected clusters of one net (KiCad connectivity), each a list of items; zones appear as whole zones."""
    board.BuildConnectivity()
    c = board.GetConnectivity()
    items = [p for p in board.GetPads() if p.GetNetCode() == code]
    items += [t for t in board.GetTracks() if t.GetNetCode() == code]
    seen, out = set(), []
    for it in items:
        if it.m_Uuid.AsString() in seen:
            continue
        cl = [x.Cast() for x in c.GetConnectedItems(it)] + [it]
        seen |= {x.m_Uuid.AsString() for x in cl}
        out.append(cl)
    return out


def _points(items):
    pts = []
    for it in items:
        if it.GetClass() == "PCB_TRACK":
            pts += [(it.GetLayer(), it.GetStart()), (it.GetLayer(), it.GetEnd())]
        elif it.GetClass() in ("PAD", "PCB_VIA"):
            pts += [(L, it.GetPosition()) for L in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
                    if it.IsOnLayer(L)]  # fmt: skip
    return pts


def cluster_cells(grid, cl, layers):
    """{cell: item or None} of a cluster: its pads/tracks/vias, plus the zone islands that hold one of them."""
    cells = {}
    live = {t.m_Uuid.AsString() for t in grid.board.GetTracks()} | {p.m_Uuid.AsString() for p in grid.board.GetPads()}
    plain = [x for x in cl if x.GetClass() != "ZONE" and x.m_Uuid.AsString() in live]
    for it in plain:
        for c in _cells(grid, it, layers):
            cells[c] = it.m_Uuid.AsString()
    pts = _points(plain)
    for z in (x for x in cl if x.GetClass() == "ZONE"):
        for L in layers:
            if not z.IsOnLayer(L):
                continue
            polys = z.GetFilledPolysList(L)
            for k in range(polys.OutlineCount()):
                ol = polys.Outline(k)
                if any(PL == L and ol.PointInside(P) for PL, P in pts):
                    one = pcbnew.SHAPE_POLY_SET()
                    one.AddOutline(ol)
                    for h in range(polys.HoleCount(k)):
                        one.AddHole(polys.Hole(k, h))
                    ys, xs = np.nonzero(grid.raster(one))
                    for x, y in zip(xs, ys, strict=True):
                        cells.setdefault((L, int(x), int(y)), None)
    return cells


RIP = 40.0  # cost per cell through rippable copper of another net, plus RIP_HIST per earlier rip-up there
RIP_HIST = 30.0


def _rc(d):
    return int(math.ceil(d / G + 0.5))


def _route_cluster(board, grid, name, src, dst, layers, via, allow_rip=False):
    """Route one cluster to the rest of its net. Returns (ok, ripped net names)."""
    nc = _netclass(board, name)
    w, cl = nc.GetTrackWidth() / 1e6, nc.GetClearance() / 1e6
    code = board.FindNet(name).GetNetCode()
    tracks, vias = grid.free(code, w, cl, via[0])
    path = astar(grid, tracks, vias, set(src), set(dst))
    ripped = set()
    if path is None and allow_rip:
        tracks, vias = grid.free(code, w, cl, via[0], rip=True)
        price, vblock = {}, np.zeros((grid.ny, grid.nx), bool)
        for L in grid.copper:
            softo = grid.soft[L] & (grid.label[L] != code)
            if L in tracks:
                near = grid.dilate(softo, _rc(max(cl, 0.15) + w / 2))
                price[L] = np.where(near, RIP, 0.0) + RIP_HIST * grid.hist[L]
            vblock |= grid.dilate(softo, _rc(max(cl, 0.15) + via[0] / 2))
        vprice = np.where(vblock, RIP, 0.0)
        path = astar(grid, tracks, vias, set(src), set(dst), price, vprice)
        if path is not None:
            ripped = _rip(board, grid, path, code, w, cl, via)
    if path is None:
        return False, ripped

    def resolve(uuid):
        item = board.ResolveItem(pcbnew.KIID(uuid), True) if uuid else None
        return item.Cast() if item is not None else None

    for item in _emit(grid, path, board.FindNet(name), w, via, resolve(src[path[0]]), resolve(dst[path[-1]])):
        grid.add_item(item)
    return True, ripped


def _rip(board, grid, path, code, w, cl, via):
    """Remove the rippable items of other nets that the path's copper would touch; returns their net names."""
    reach = {L: np.zeros((grid.ny, grid.nx), bool) for L in grid.copper}
    for L, i, j in path:
        reach[L][j, i] = True
    for k in range(1, len(path)):
        if path[k][0] != path[k - 1][0]:  # via: all layers
            for L in grid.copper:
                reach[L][path[k][2], path[k][1]] = True
    r = _rc(max(cl, 0.15) + max(w, via[0]) / 2 + 0.3)
    zone = {L: grid.dilate(reach[L], r) for L in grid.copper if reach[L].any()}
    names, doomed = set(), []
    for t in board.GetTracks():
        if t.GetNetCode() == code or not grid.rippable(t):
            continue
        hit = False
        for L, z in zone.items():
            if t.IsOnLayer(L):
                m = grid.shape(t, L) & z
                if m.any():
                    hit = True
                    grid.hist[L][m] += 1.0
        if hit:
            names.add(t.GetNetname())
            doomed.append(t)
    grid.rip(doomed)
    return names


def complete(board, route_layers, via, rounds=3, max_routes=400, rip=False,
             refill=lambda b: pcbnew.ZONE_FILLER(b).Fill(b.Zones())):  # fmt: skip
    """Route until every net is one cluster (or no path is found); returns the open count KiCad's DRC reports."""
    for _ in range(rounds):
        refill(board)
        for net in REFILL:
            stitch_islands(board, net, via, route_layers)
        refill(board)
        nets = sorted(set(unconnected(board)))
        if not nets:
            return 0
        grid = Grid(board, route_layers)
        failed, queue, budget = [], list(nets), max_routes
        while queue and budget > 0:
            name = queue.pop(0)
            net = board.FindNet(name)
            cls = sorted(clusters(board, net.GetNetCode()), key=len)
            cells = [cluster_cells(grid, c, route_layers) for c in cls]
            for k in range(len(cells) - 1):  # smallest first, to everything else of the net
                budget -= 1
                rest = {}
                for other in cells[k + 1 :]:
                    rest.update(other)
                ok, ripped = _route_cluster(board, grid, name, cells[k], rest, route_layers, via, rip and budget > 0)
                queue += [r for r in sorted(ripped) if r not in queue]
                if ok:
                    cells[k + 1].update(cells[k])  # merged: carry its cells on
                else:
                    failed.append(_short(name))
        print(f"maze: {len(nets)} open nets, no path for {sorted(set(failed))}, queue left {len(queue)}")
        if not failed and rounds == 1:
            break
    refill(board)
    return len(unconnected(board))
