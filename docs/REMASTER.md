# The Remaster look

What the game looks like with the remaster turned on, and how it is kept honest. The look lives on
**Graphics > Image quality > Look** with its four colour sliders under **Graphics > Colour**; one click is
**Display > Presets > Remaster**, beside **Authentic** and **Balanced**. It is off by default: the project's rule is
that the game runs exactly as the PS2 drew it until the player asks for more (DECISIONS.md).

## Where it happens, and why there

The grade runs in the presenter's final quad (`src/render/shaders/present.hlsl`, one call to
`remasterGrade` in `src/render/shaders/remaster.hlsl`), after the whole frame is composed and before Dear ImGui:
the 3D picture, the HUD, the menus, the loading screens and the movies all pass through it, at the window's
resolution, in a single pixel shader with no extra pass and no extra texture. `src/render/presenter.cpp` sends the
numbers in the constant buffer it already had (two more 16-byte registers; the struct is 64 bytes and the shader's
offsets were checked against `spirv-cross --reflect`: `grade` at 32, `grade2` at 48).

The grade covers the picture's rectangle only: `drawWindow` and `capture` set the scissor to it, so the letterbox
bars around a 4:3 picture stay pure black and the lifted blacks cannot grey them.

Every step is a no-op at its neutral value, and the Original look sends a strength of 0, which makes the shader
return its sample bit for bit. The picture with the remaster off is therefore the picture with the remaster code
running, exactly - not nearly.

## The looks

| Look | Black level | Saturation | Contrast | Warmth | What it is |
|---|---|---|---|---|---|
| Original | 0 | 100 | 100 | 0 | The GS's picture, untouched (the default) |
| Vice | 45 (4.5%) | 86 | 106 | 35 (+3.5%) | The deep, muted, warm evening the game's art wants on a modern screen |
| Vivid | 10 (1%) | 118 | 104 | 10 (+1%) | Bright and saturated, the picture otherwise as drawn |
| Definitive | 20 (2%) | 95 | 130 | 80 (+8%) | The top tier: a Mafia 3-style filmic grade - deep shadows, warm amber, high contrast. Colour pass only: no bloom (sourced/neon glow not reproduced), HDR or real-time lighting. |

`Vice` is the one the Remaster preset picks; `Definitive` is the top tier (below). Its numbers are a starting point chosen to be easy to live with, not
measured from anything: a black point just high enough to read as a lifted shadow rather than a grey wash, a light
muting (86) that leaves the game's oranges and greens recognisable, a touch of contrast so the muting does not read
as flatness, and warmth kept far enough from a tint that a white car still looks white. They are worth a pass with
a player's eyes on real scenes (`tools/scenes.py` gives before-and-after pairs from the same spot). Change any of
them with the sliders and the look is yours; the sliders always show what is on screen, including just after a look
is chosen.

## The four sliders, and what each one promises

Each is a real control with a behaviour that `tools/remaster_check.py` checks, so the words in the menu are not
aspirations:

All four are plain integers in vcs.ini (the registry holds integers only), in thousandths where the value needs
three places: the Vice look's black level reads 45 and its warmth 35, its saturation 86 and its contrast 106.

- **Black level** (`graphics.colour_lift`, 0-250): the black point, applied last as `lift + c * (1 - lift)`. Pure
  black becomes exactly the lift, white stays white, and every value between keeps its share of the range.
- **Saturation** (`graphics.colour_saturation`, 0-200): around each pixel's own Rec. 709 luma. A grey can never be
  tinted by it, at any value.
- **Contrast** (`graphics.colour_contrast`, 50-150): around 18% grey, the photographic mid-point, clamped at both
  ends so that above 100 the blacks go down and the whites go up instead of the picture washing out.
- **Warmth** (`graphics.colour_warmth`, -100..+100): red against blue, green left alone. It is a light, not a tint.
- **Look strength** (`graphics.look_strength`, 0-100%): a true blend between the picture and the look. 50% is
  halfway; 0% is Original.

## The Remaster preset

**Display > Presets > Remaster** (`presets.remaster`, an Action like the other two, `kRemaster` in `src/main.cpp`)
sets, in one click:

| Setting | Value | Where it lives |
|---|---|---|
| Look | Vice, at 100% | Graphics > Image quality |
| Internal resolution | 4x of 640x448 | Graphics > Image quality (`display.scale`) |
| Anti-aliasing | MSAA 4x | Graphics > Image quality (`display.msaa`) |
| Texture filtering | Anisotropic 8x | Graphics > Image quality (`display.aniso`) |
| HUD | Screen edges | Display > Screen (`display.hud`) |
| Traffic density | 150% | Enhancements > World (`enhance.traffic`) |
| Pedestrian density | 120% | Enhancements > World (`enhance.peds`) |
| Draw distance | 150% | Enhancements > World (`enhance.draw_distance`) |

It is a button, not a mode: every value is an ordinary setting afterwards, and the game stays explainable one row
at a time; **Authentic** next to it puts every Display and Graphics row back to the PS2's. The resolution and
filtering rows are restart settings (they are, in the engine), so the menu says so and the next start shows the
fuller picture.

## The Definitive preset (the top tier)

**Display > Presets > Definitive** (`presets.definitive`, `kDefinitive` in `src/main.cpp`) is the "turn it all the way up"
tier: the Definitive look - a Mafia 3-style filmic grade retuned to the reference (deep shadows at a 2% black level,
95% saturation, 130% contrast, +8% warmth) - over the engine's picture settings at their caps. It is the closest this
renderer can get to Mafia 3's warm, amber, high-contrast look - a cinematic colour pass over the finished frame, not a
reconstruction of Mafia 3's lighting. It has no bloom, so the glow that surrounds Mafia 3's neon and bright sources
(and that may appear in reference images) is not reproduced here; there is no HDR output and no real-time lighting
either (see "What a remaster still wants"). It sets, in one click:

| Setting | Value | Where it lives |
|---|---|---|
| Look | Definitive, at 100% | Graphics > Image quality |
| Internal resolution | 8x of 640x448 | Graphics > Image quality (`display.scale`) |
| Anti-aliasing | MSAA 8x | Graphics > Image quality (`display.msaa`) |
| Texture filtering | Anisotropic 8x | Graphics > Image quality (`display.aniso`) |
| HUD | Screen edges | Display > Screen (`display.hud`) |
| Traffic density | 300% | Enhancements > World (`enhance.traffic`) |
| Pedestrian density | 300% | Enhancements > World (`enhance.peds`) |
| Draw distance | 300% | Enhancements > World (`enhance.draw_distance`) |
| Game timing | Frame-rate independent | Display > Frame rate (`display.timing`) |
| Frame rate cap | 60 | Display > Frame rate (`display.fps`) |
| Vertical sync | On | Display > Frame rate (`display.vsync`) |

8x internal resolution with 8x MSAA is the heavy end: on a modest GPU it will not hold 60, and vsync then shows 30 (or 20
on a 60 Hz display) rather than tearing. Drop **Internal resolution** to 4x or 6x if the rate is not steady - the look
itself costs nothing. As with the Remaster preset, every row is an ordinary setting afterwards, and **Authentic** puts
the PS2's picture back.

## A/B for one run

| Variable | Effect |
|---|---|
| `VCS_REMASTER_LOOK=original\|vice\|vivid` | picks the look for this run, without touching vcs.ini (`=original` is the picture exactly as it was before the feature) |
| `PS2X_HW_OUTPUT=1920x1080` | with `PS2X_CAPTURE_SIZE=640x448`, the fixed-size screenshots the scene comparisons use, so an A/B differs only in the look |

## What is checked, and how

- `python tools/remaster_check.py` compiles `src/render/shaders/remaster.hlsl` itself as C++ through a shim of
  HLSL's `float3` / `saturate` / `lerp` and checks the promises above (14 checks), plus one more on the preset: no
  game, no disc, no GPU, a second. It reads the looks out of `src/game/vcs_remaster.cpp` and the preset's rows out of
  `src/main.cpp`, so neither can drift from the test's copy of them; it fails if `present.hlsl` stops applying the
  grade, or if the preset names a setting the game does not register (in either direction: a key renamed in its
  module, or a row pointing at nothing).
- The checks were themselves checked, by breaking the shader on purpose: eight wrong versions of `remaster.hlsl` (a
  plain-add lift, a 50% pivot, no clamp, swapped luma weights, inverted saturation, warmth on green, strength
  ignored, and no output clamp) must each fail, and now do. Four of them passed on the first attempt - the tests were
  reading the wrong thing (pure black hides any lift that scales it, a max-min chroma hides a green tint, and a
  pivot is invisible at contrast 100%) - and were tightened until every one is caught. Two more were tried on the
  preset (a renamed key in its module, a row naming a setting that does not exist) and both are refused.
- The committed SPIR-V / MSL are rebuilt by `python tools/shaders.py build` and `check` passes. Of the 78 compiled
  files, exactly the five about the presenter changed (`present_ps` and `present_vs` in SPIR-V and MSL, and the
  manifest's hash); every other shader came out byte-identical, so no other pass is affected.
- `src/render/presenter.cpp` and `src/game/vcs_remaster.cpp` compile clean with `-Wall -Wextra` for Linux and with
  a Windows cross-compiler (the D3D11 target a player on Windows builds).
- The constant layout was read back out of the compiled shader with `spirv-cross --reflect` and compared with the
  C++ struct: 64 bytes, `grade` at 32, `grade2` at 48.

## What a remaster still wants, and is not here

Being honest about the word: this release gives the picture a modern grade and one button for the picture-quality
settings that already existed. The rest of the idea, in the order it would pay off:

1. **Audio** - the SPU2 mixes to 48 kHz through one sink (`ps2AudioPush`); a shelf and a gentle limiter there would
   make the same music and effects sound fuller without touching the game's levels. Not done: it needs a listen on
   real hardware, which the rig here cannot give.
2. **HDR** - the presenter's quad is the right place for a PQ / scRGB output pass, but the picture is 8-bit through
   the whole GS path, so the win is a correct transfer curve rather than more range.
3. **Bloom** - the game's own bloom buffers are drawn at 640x448 (game-internals 6g, `vcs_display.cpp`). A native
   bloom at the render resolution as a post pass is what would make Vice City's neon actually glow.
4. **Textures** - the uploads are sharpened by filtering, not by content: no upscaling model runs anywhere in this
   project, and adding one means an inference path in the texture decode (FULLY_NATIVE.md step 3c).

## Two things that had to be got right

- **The brightness probe stays on the scene.** `present::frameLuma` draws the picture into a 32x24 target through
  the same `drawPicture` the window uses; the probe now passes `graded = false`, so the black-frame detector
  (`PS2X_FRAME_STATS`, `tools/tour.py`'s classes) measures what the GS drew. Otherwise a lifted black point would
  quietly redefine "black" for the tests.
- **The letterbox stays black.** `drawWindow` and `capture` scissor the grade to the picture's rectangle (above), and
  the grade keeps the sample's alpha, so the presenter's alpha blend over the black clear behaves as it always did.

## Stable 60 fps

The Remaster preset locks to a steady, tear-free 60 through three settings, not one:

- **Game timing = Frame-rate independent** (`display.timing = 1`). The step the game advances each frame follows the
  host clock, so the frame rate does not rise and fall with how busy the scene is - a quiet alley and a packed
  intersection both run at 60. (Original timing holds 60 only while the game can keep up, so it wanders.)
- **Frame rate cap = 60** (`display.fps = 60`). The limiter lets exactly one frame through per 1/60 s and, crucially,
  does **not** try to catch up after a hitch: a long frame resets the schedule to now rather than queuing several to
  repay the debt, so a stutter cannot cascade into a spiral of dropped frames (`vcs_framerate.cpp`, "behind: no
  catching up").
- **Vertical sync = On** (`display.vsync = 1`). The frame waits for the monitor's refresh, so it is shown once, intact
  - no tearing, and no phase drift between the game's clock and the display's. This is the one setting the preset
  takes off the project's usual default: vertical sync is Off by default (the user's choice, 2026-11-13, kept by the
  Authentic and Balanced presets), but a software 60 fps cap with vertical sync off tears and is not locked to the
  display, which is the opposite of "stable". The remaster turns it on for its own preset only (DECISIONS.md).

### The one caveat: high-refresh monitors

On a **60 Hz** display (and 120 / 180 / 240 Hz, which are whole multiples of 60) the cap and the refresh divide evenly,
so the lock is exact. On a **144 / 165 / 75 Hz** display, 60 does not divide the refresh a whole number of times, so a
vsync-locked 60 shows some frames twice and some three times - a soft judder. Two clean fixes, both already in the menu:

- set **Display > Frame rate** to **Display refresh** (the cap follows the monitor, and vsync locks it perfectly - smooth,
  just not 60 on that hardware), or
- in the OS, set the display to **60 Hz** (the cap then divides evenly again).

### What was and was not checked

This sandbox has no compiler for the game, no disc and no GPU, so the on-screen rate is unverified here. What is
verified: the preset's three rows are real settings (`tools/remaster_check.py` refuses a preset naming a setting that
does not exist), the present modes wire up (D3D11 `Present(1)` for vsync, Vulkan `VK_PRESENT_MODE_FIFO_KHR`), and the
limiter's no-catch-up behaviour is in the code. The rate itself should be confirmed on real hardware with
`VCS_TIMING_LOG=1` (prints fps, the EE clock's share of real time, and the last frame's sleep) and `tools/cruise.py`'s
hitch report.
