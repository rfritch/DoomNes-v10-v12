# DOOM NES v12.1 — Stock 1985 NES + 1990 MMC5 Free-Roam E1M1

Real **1993 John Romero DOOM E1M1 (Hangar)** running natively in **full 360° free-roam** on an unmodified **1985 NES (Ricoh 2A03 6502 + 2C02 PPU + 2 KB RAM)** with a **stock 1990 Nintendo MMC5 (Mapper 5)** cartridge (`1 MB PRG + 1 MB CHR + 8 KB WRAM + 1 KB ExRAM`) — **zero Raspberry Pi, ARM, or FPGA coprocessor cheats**.

## Repository Branches (v10 -> v12 Evolution)

| Branch | Version | ROM Size | Architecture Highlights |
| :--- | :--- | :--- | :--- |
| **`main`** / **`v12`** | **DOOM NES v12.1** | `2 MB` MMC5 | **Full 668-position Free-Roam E1M1 Slice Engine**, Zombiemen + Imps, fixed Curved Armor Staircase, authentic `STBAR` HUD, v1 E1M1 music |
| **[`v11`](../../tree/v11)** | **DOOM NES v11** | R&D Prototype | 32-unit E1M1 walkable grid & stair/door flood-fill prototype bridging v10 -> v12 |
| **[`v10`](../../tree/v10)** | **DOOM NES v10** | `1.5 MB` MMC5 | 17-node 360° E1M1 panoramas, 12 FPS streamed walking, rising 3D doors, exploding barrels, WAD DPCM SFX |

## Key Features (v12.1)
- **Full 668-Position Free-Roam E1M1 Hangar:** Walk freely across the entire level — Hangar Blue Carpet, up the curved **West Armor Staircase into the Green Armor Room**, Computer Room, outdoor `SKY1` Courtyard, Zig-Zag Nukage Bridge, and Exit Antechamber (`668/668` cells connected).
- **MMC5 Slice-Codec Engine (48,384 Unique BG Tiles):** 3-zone scanline-split CHR (`$5130` HBlank switches) + 9,990 GPU-clustered vertical slices + per-column hardware Z-buffering for 3D sprite occlusion.
- **Authentic 1993 E1M1 Enemies & Weapons (from `DOOM1.WAD`):**
  - **Zombiemen (`POSSA1..POSSL0`)** in Hangar, Armor Balcony, Computer Room, & Courtyard (`5` scales × `10` frames)
  - **Imps (`TROOA1..TROOM0`)** on the Nukage Bridge & Exit Antechamber (`5` scales × `10` frames) + fiery `BAL1A0` bolts
  - **Pitch-Black / Dark Gunmetal Shotgun (`SHTGA0`)** with blazing muzzle blast (`SHTFA0`) & walking bob
- **Authentic 1993 `STBAR` Riveted Steel Status Bar:** Extracted directly from `DOOM1.WAD` (`STBAR`, `STTNUM0..9` beveled digits, dead-center `STFST01` Doomguy face, `ARMS 2 3`): **`AMMO | HEALTH | FACE | ARMS | KILLS`**.
- **Real 1993 `TITLEPIC`** with Bayer4 linear-light dithering & animated ember sparks.
- **Classic v1 *At Doom's Gate* E1M1 Music:** Ported directly from v1's iconic 32-step riff (`8` frames/step, Triangle bass + 25%-duty Pulse guitar + drums + MMC5 5th power chord).

## Cycle-Accurate Mesen 2.1.1 Hardware Verification
- **MMC5 `$5130` HBlank Zone-Switch Dots:** `275–295` (strictly inside HBlank `257–319`)
- **VBlank Work End:** Scanline `259` (`<= 260`)
- **Line-176 ExRAM Copy End:** Scanline `227` (`<= 235`)
- **ROM:** `doom_v12_mmc5.nes` (2,097,168 bytes, iNES Mapper 5)

## Controls (Mesen 2.x recommended)
- **Up / Down:** Walk forward / backward
- **Left / Right:** Smooth 360° turn
- **B + Left / Right:** Strafe
- **A:** Fire Shotgun
- **Start:** Start game (from `TITLEPIC`)

## Screenshots
### Title Screen & E1M1 Free-Roam Walk (Hangar, Curved Armor Staircase & Green Armor Room)
![E1M1 Walk](shots/walk_v12.png)

### Live Zombieman Combat & Real `STBAR` HUD
![E1M1 Combat](shots/combat_v12.png)

### Sprite Sheet (Zombiemen, Imps, Shotgun & `STBAR`)
![Sprites](shots/sprites.png)

## Rebuilding from Source
Provide your own copy of shareware `doom1.wad` and update the WAD path in `src/level.py` & `src/sprites.py` (shared helpers are bundled in `src/shared/`):
```bash
python src/world.py
python src/sprites.py
python src/title.py
python src/music.py
python src/build.py
```
