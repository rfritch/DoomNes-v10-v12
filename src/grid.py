"""Every walkable 32-unit position of E1M1, with step links, from the user's WAD."""
import os, sys, math, collections, numpy as np
V10 = r'D:\RetroGameIdeas\nes_doom_v10\src'
for p in (r'D:\RetroGameIdeas\nes_v10_cindervault\src', V10): sys.path.insert(0, p)
from wadview import Level, F
ST = 32
D4 = [(1, 0), (0, 1), (-1, 0), (0, -1)]
def build(L):
    for q in L.doors: L.door(q, 1.)
    fc = {}
    def at(x, y):
        k = L.sector(x + .37, y + .41)
        return None if k < 0 or L.sec[k, 1] - L.sec[k, 0] < 56 else (int(L.sec[k, 0]), k)
    def ok(c):
        if c in fc: return fc[c]
        x, y = c[0] * ST, c[1] * ST; f = at(x, y); r = None
        if f and all((g := at(x + 17 * math.cos(a * math.pi / 4), y + 17 * math.sin(a * math.pi / 4))) and abs(g[0] - f[0]) <= 24 for a in range(8)): r = f
        fc[c] = r; return r
    def step(a, b):
        p, q = ok(a), ok(b)
        if not p or not q: return False
        f = p[0]
        for i in range(1, 9):
            g = at((a[0] + (b[0] - a[0]) * i / 8) * ST, (a[1] + (b[1] - a[1]) * i / 8) * ST)
            if not g or abs(g[0] - f) > 24: return False
            f = g[0]
        return True
    s = next(t for t in L.things if t[3] == 1); c = (round(s[0] / ST), round(s[1] / ST)); seen = {c: 0}; Q = collections.deque([c])
    while Q:
        c = Q.popleft()
        for i, d in enumerate(D4):
            n = (c[0] + d[0], c[1] + d[1])
            if step(c, n):
                seen[c] |= 1 << i
                if n not in seen: seen[n] = 0; Q.append(n)
    for q in L.doors: L.door(q, 0)
    return seen, {c: fc[c] for c in seen}
if __name__ == '__main__':
    from routes import NODES, ZONE
    L = Level(); C, info = build(L); print('positions', len(C)); X = [c[0] for c in C]; Y = [c[1] for c in C]; print('x', min(X), max(X), 'y', min(Y), max(Y))
    z = collections.Counter(ZONE[min(range(len(NODES)), key=lambda i: math.dist(NODES[i], (c[0] * ST, c[1] * ST)))] for c in C); print('per zone', dict(z))
    print('doors', {k: (int(L.sec[k, 0]), int(v), sum(1 for c in C if info[c][1] == k)) for k, v in L.doors.items()})
    T = collections.Counter(int(t[3]) for t in L.things if t[4] & 2); print('things (medium)', dict(T)); near = lambda t: min(math.dist((t[0], t[1]), (c[0] * ST, c[1] * ST)) for c in C)
    print('monsters', [(int(t[3]), int(t[0]), int(t[1]), int(t[4]), round(near(t))) for t in L.things if t[3] in (3004, 9, 3001)])
    G = [['.' if (x, y) in C else ' ' for x in range(min(X), max(X) + 1)] for y in range(max(Y), min(Y) - 1, -1)]
    for t in L.things:
        x, y = round(t[0] / ST) - min(X), max(Y) - round(t[1] / ST)
        if 0 <= y < len(G) and 0 <= x < len(G[0]) and t[3] in (3004, 9, 3001, 2035, 1): G[y][x] = {3004: 'z', 9: 's', 3001: 'i', 2035: 'b', 1: '@'}[int(t[3])]
    print('\n'.join(''.join(r) for r in G))
