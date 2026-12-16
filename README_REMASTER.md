# Vice City Stories — Remaster Preset

A remaster of *Grand Theft Auto: Vice City Stories*, built as **options on top of the native recompilation
port** — a colour grade over the whole picture, plus one click that also turns on the picture-quality
settings the port already had. It is **off by default**, like every enhancement in this port; switch it on
when you want the upgrade.

## What you get

**Display → Presets → Remaster** does everything in one click:

- the **Vice** colour look,
- **4× internal resolution**, **4× anti-aliasing (MSAA)**, **8× texture filtering**,
- the **HUD moved to the screen's edges** (real widescreen, not stretched),
- a **wider, busier city** — 150% traffic and draw distance, 120% pedestrians,
- a **locked, tear-free 60 fps** (see below).

**Display -> Presets -> Definitive** is the same idea turned all the way up: the **Definitive** colour look - a
Mafia 3-style filmic grade (deep shadows, strong warm amber, high contrast) - over the engine's picture settings at
their caps: 8x internal resolution, 8x anti-aliasing, three-times traffic, pedestrians and draw distance. The most
this renderer can do as a colour pass - it evokes Mafia 3's warm, cinematic look but cannot reproduce its bloom
(neon / bright-source glow) or real-time lighting; no HDR output either.

Every value it sets stays a normal setting you can change afterwards, and **Display → Presets → Authentic**
puts the PS2's original picture and frame rate back.

### The look itself

**Graphics → Look:** **Original** (the default — exactly the PS2 picture), **Vice** (deep, muted, warm — the
evening Vice City wants on a modern screen), or **Vivid** (brighter and more saturated, otherwise as drawn), or **Definitive** (the top tier — a Mafia 3-style filmic grade: deep shadows, strong warm amber, high contrast; a colour pass that evokes Mafia 3, without its bloom or real-time lighting).
**Look strength** blends the chosen look over the game's own picture, so 50% is halfway there.

Four sliders under **Graphics → Colour** shape it:

- **Black level** — where black sits; leaves white at white.
- **Saturation** — colour against grey; never touches true greys.
- **Contrast** — pivots on the picture's mid-grey.
- **Warmth** — red against blue.

## Stable 60 fps

The Remaster preset holds a steady 60 through three settings:

- **Game timing = Frame-rate independent** — the rate doesn't rise and fall with how busy the scene is.
- **Frame rate cap = 60** — and the limiter doesn't try to catch up after a hitch, so a stutter can't cascade
  into dropped frames.
- **Vertical sync = On** — the frame waits for the monitor's refresh: no tearing, no drift. (Vertical sync
  stays off by default in this port; the remaster turns it on for its own preset only.)

On a **60 Hz** monitor (and 120 / 180 / 240 Hz, which divide evenly into 60) the lock is exact. On a
**144 / 165 / 75 Hz** monitor, 60 doesn't divide the refresh a whole number of times, so set
**Display → Frame rate** to **Display refresh** (smooth, just not 60 on that hardware) or set the OS display
to 60 Hz.

## Honest about the word "remaster"

This is a **colour grade and a one-click set of picture options the port already had** — not a from-scratch
remake. What it is *not* yet, and what's written up as the next steps:

- fuller **audio** (a soft-clip / limiter on the mix),
- a native **bloom** at the render resolution (the game's own bloom is drawn at the PS2's resolution),
- an **HDR** output pass.

## For the curious / builders

- The grade is one shader function run in the presenter's final pass, so it reaches the 3D, HUD, menus and
  movies at your window's resolution, on every backend (D3D11 / Vulkan / Metal), with no extra pass.
- `tools/remaster_check.py` checks the grade's maths (15 checks) by compiling the shader's own code — no game
  or disc needed.
- See `docs/REMASTER.md` for the full write-up.

*Original is bit-exact: with the look off, the picture is the one before this change, not a re-grade of it.*
