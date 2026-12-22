# DOOM NES v11 (`v11` Branch — Free-Roam Grid Prototype)

**DOOM NES v11** is the architectural R&D bridge between **v10** (17-node panorama graph) and **v12** (full 668-position free-roam MMC5 slice engine).

## What's Here
- `src/grid.py` — Flood-fills real 1993 **E1M1 Hangar** from `doom1.wad` on a uniform **32-unit walkable grid** with:
  - 8-point sub-stepped stair/step height checks (`<= 24` Doom map units)
  - 56-unit player headroom & 17-unit collision-ring clearance checks
  - Door-sector opening analysis & monster/thing placement mapping across E1M1 zones

This grid & sector-traversal foundation directly evolved into the full playable **v12** free-roaming engine (see the [`v12`](../../tree/v12) and [`main`](../../tree/main) branches).
