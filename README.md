# DOOM NES v10 (`v10` Branch)

Real 1993 **DOOM E1M1** converted from `doom1.wad` for an unmodified **1985 NES + 1990 Nintendo MMC5** cartridge (`512 KB PRG + 1 MB CHR`).

## Highlights
- **17 E1M1 360° Panoramas** with smooth **60 FPS horizontal turning** and **12 FPS streamed walking** transitions between viewpoints.
- **Rising 3D Doors & Exploding Barrels** (chain-reaction explosions that damage nearby enemies).
- **100% Real WAD Assets:** E1M1 map geometry, textures, lighting, `SKY1`, monsters, weapons, Doomguy face, status bar, `TITLEPIC`, and DPCM sound effects.
- **Classic v1 E1M1 Music Loop** running natively on 2A03 + MMC5.

## ROMs Included
- `doom_v10.nes` — Primary v10 MMC5 ROM (1.5 MB)
- `doom_v10_clean.nes` — Clean tile-quantized variant
- `doom_v10_test.nes` — Extended debug/test variant

## Controls (Mesen 2.x recommended)
- **Left / Right:** Look (60 FPS 360° pan)
- **Up:** Walk forward (when navigation arrow appears)
- **A:** Fire weapon
- **Select:** Switch weapon
- **Start:** Pause

## Preview
![v10 Preview](shots/clean_barrel.png)
![v10 Doors](shots/doors.png)

> **Note:** Provide your own copy of shareware `doom1.wad` to rebuild from `src/`. Shared helper modules (`codec.py`, `asm.py`, `audio.py`, `art.py`, `wad_renderer.py`) are bundled in `src/shared/`.
