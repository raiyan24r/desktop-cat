"""Gizmo pixel-art renderer.

Body parts are rasterized as shapes onto a 48x48 grid (with depth), then
coloured with cel shading, tabby stripes and white socks/bib, outlined
(outer outline + inner lines where a nearer part overlaps a farther one), and
finished with hand-made face stamps. Every pose/view of every animation goes
through this, so the look stays consistent.
"""
import math

W = H = 48

PAL = {
    'K': '#3B2314',   # outline
    'L': '#8A4A1E',   # inner line
    'O': '#F0913A', 'OS': '#D06E22', 'OL': '#FFB566', 'OSS': '#B85E1C',
    'ST': '#B4561A', 'ST2': '#96440F',
    'W': '#FFF8F0', 'WS': '#E3D5CA', 'WSS': '#C9B8AB',
    'PK': '#F28C9C', 'IE': '#F7B3BC', 'IES': '#E3929D', 'BE': '#F08C9A',
    'IR': '#6FB7E8', 'IRS': '#3E86C0', 'PU': '#1E1410', 'SH': '#FFFFFF',
    'MO': '#8A3B3B', 'TO': '#F2828F', 'BL': '#F7A1A8',
    # props
    'CB': '#C8995A', 'CBS': '#A6773E', 'CBL': '#E2B97A', 'CBSS': '#87602F',   # cardboard
    'CU': '#7C9BE0', 'CUS': '#5C78C2', 'CUL': '#A9C0F2', 'CUSS': '#4A62A3',   # cushion
    'GR': '#A9A4B5', 'GRS': '#85809A', 'GRL': '#CAC6D4', 'GRSS': '#6B6680',   # toy mouse
    'YN': '#E2557A', 'YNS': '#B83A5C', 'YNL': '#F28AA6', 'YNSS': '#942E4B',   # yarn
    'TR': '#B8733A', 'TRS': '#8E5226', 'TRL': '#D99456', 'TRSS': '#6E3E1B',   # treats / kibble
    'CR': '#D9C4F2', 'CRS': '#B39BD6', 'CRL': '#EDE0FA', 'CRSS': '#9A80C2',   # creamy treat tube
    'FE': '#3FB8A8', 'FES': '#2B8F82', 'FEL': '#7FDACE', 'FESS': '#1F6E64',   # feather
    'JB': '#F2C744', 'JBS': '#C99A22', 'JBL': '#FFE38A', 'JBSS': '#A07A14',   # jingle ball
}
RGB = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in PAL.items()}

SHADE = {'O': 'OS', 'OL': 'O', 'OS': 'OSS', 'W': 'WS', 'WS': 'WSS', 'ST': 'ST2', 'IE': 'IES'}
LIGHT = {'O': 'OL'}


class Canvas:
    def __init__(self, mirror=False):
        self.mirror = mirror
        self.z = [[None] * W for _ in range(H)]
        self.part = [[None] * W for _ in range(H)]
        self.mat = [[None] * W for _ in range(H)]
        self.far = set()
        self.noline = set()

    # coordinates are continuous; pixel (x, y) covers [x, x+1)
    def X(self, x):
        return W - x if self.mirror else x

    def put(self, x, y, part, z, mat):
        if 0 <= x < W and 0 <= y < H and mat and (self.z[y][x] is None or z >= self.z[y][x]):
            self.z[y][x] = z
            self.part[y][x] = part
            self.mat[y][x] = mat

    def _mat(self, matf, x, y, *extra):
        if callable(matf):
            # hand the material function cat-space (unmirrored) coordinates
            return matf(W - 1 - x if self.mirror else x, y, *extra)
        return matf

    def ellipse(self, cx, cy, rx, ry, part, z, matf='O'):
        cx = self.X(cx)
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                dx = (x + 0.5 - cx) / rx
                dy = (y + 0.5 - cy) / ry
                if dx * dx + dy * dy <= 1.0:
                    self.put(x, y, part, z, self._mat(matf, x, y))

    def poly(self, pts, part, z, matf='O'):
        pts = [(self.X(px), py) for px, py in pts]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)) - 1, int(max(ys)) + 2):
            for x in range(int(min(xs)) - 1, int(max(xs)) + 2):
                if _inside(pts, x + 0.5, y + 0.5):
                    self.put(x, y, part, z, self._mat(matf, x, y))

    def stroke(self, ctrl, r0, r1, part, z, matf='O', steps=120):
        """Thick cubic (4 pts) or straight (2 pts) stroke with radius r0 -> r1."""
        ctrl = [(self.X(px), py) for px, py in ctrl]
        for i in range(steps + 1):
            t = i / steps
            px, py = _bez(ctrl, t)
            r = r0 + (r1 - r0) * t
            for y in range(int(py - r - 1), int(py + r + 2)):
                for x in range(int(px - r - 1), int(px + r + 2)):
                    if (x + 0.5 - px) ** 2 + (y + 0.5 - py) ** 2 <= r * r:
                        self.put(x, y, part, z + t * 0.001, self._mat(matf, x, y, t))

    def filled(self, x, y):
        return 0 <= x < W and 0 <= y < H and self.part[y][x] is not None

    def same(self, x, y, part):
        return 0 <= x < W and 0 <= y < H and self.part[y][x] == part

    # ------------------------------------------------------------ finishing
    def finish(self):
        """Return a 48x48 grid of palette keys (None = transparent)."""
        out = [[None] * W for _ in range(H)]
        for y in range(H):
            for x in range(W):
                p = self.part[y][x]
                if p is None:
                    continue
                m = self.mat[y][x]
                if m in ('PK', 'BE', 'K', 'L'):
                    out[y][x] = m
                    continue
                below = not self.same(x, y + 1, p)
                right = not self.same(x + 1, y, p)
                above = not self.same(x, y - 1, p)
                if p in self.far:
                    m = SHADE.get(m, m)
                    if below:
                        m = SHADE.get(m, m)
                elif below or (right and not above):
                    m = SHADE.get(m, m)
                elif above and m in LIGHT and not self.same(x, y - 2, p):
                    m = LIGHT[m]
                out[y][x] = m
        # inner lines where a nearer part overlaps
        for y in range(H):
            for x in range(W):
                p = self.part[y][x]
                if p is None:
                    continue
                z = self.z[y][x]
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if self.filled(nx, ny):
                        q = self.part[ny][nx]
                        if q != p and self.z[ny][nx] > z + 0.25 and (p, q) not in self.noline \
                                and (q, p) not in self.noline:
                            out[y][x] = 'L'
                            break
        # outer outline (4-connected, gives softly rounded corners)
        res = [row[:] for row in out]
        for y in range(H):
            for x in range(W):
                if out[y][x] is None:
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= nx < W and 0 <= ny < H and out[ny][nx] is not None:
                            res[y][x] = 'K'
                            break
        return res


def stamp(grid, x, y, rows, mirror=False, keys=None):
    """Draw a small pixel pattern. x,y = top-left in cat-space; '.' = skip."""
    keys = keys or {}
    rows = [r for r in rows]
    w = max(len(r) for r in rows)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == '.' or ch == ' ':
                continue
            k = keys.get(ch, ch)
            px = x + i
            if mirror:
                px = W - 1 - px
            py = y + j
            if 0 <= px < W and 0 <= py < H:
                grid[py][px] = k


def _inside(pts, x, y):
    c = False
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            if x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
    return c


def _bez(c, t):
    if len(c) == 2:
        return c[0][0] + (c[1][0] - c[0][0]) * t, c[0][1] + (c[1][1] - c[0][1]) * t
    u = 1 - t
    x = u ** 3 * c[0][0] + 3 * u * u * t * c[1][0] + 3 * u * t * t * c[2][0] + t ** 3 * c[3][0]
    y = u ** 3 * c[0][1] + 3 * u * u * t * c[1][1] + 3 * u * t * t * c[2][1] + t ** 3 * c[3][1]
    return x, y


def in_ellipse(x, y, cx, cy, rx, ry):
    dx = (x + 0.5 - cx) / rx
    dy = (y + 0.5 - cy) / ry
    return dx * dx + dy * dy <= 1.0


def to_rgba_bytes(grid):
    """ARGB32 (premultiplied, little-endian BGRA) bytes for a cairo ImageSurface."""
    out = bytearray()
    for row in grid:
        for k in row:
            if k is None:
                out += b'\x00\x00\x00\x00'
            else:
                r, g, b = RGB[k]
                out += bytes((b, g, r, 255))
    return bytes(out)
