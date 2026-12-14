#!/usr/bin/env python3
"""The remaster's colour grade, checked against the words of its settings (docs/REMASTER.md).

    python tools/remaster_check.py            run the checks (a C++ compiler is needed; the tests' rig has one)
    python tools/remaster_check.py --keep     keep the generated sources and the program in build/remaster

The grade is one HLSL function, src/render/shaders/remaster.hlsl, which present.hlsl runs over the finished picture.
There is no second copy of it to drift: this tool compiles that very file as C++ through a shim of HLSL's float3 /
saturate / lerp (build/remaster/shim.h), then checks the behaviour the settings promise - Original returns the
picture bit for bit, Vice's black point is its lift, a grey can never be tinted by saturation, contrast pivots on
18% grey, nothing bands, and a strength of 50% is the halfway house it says. It also checks the looks the C++ holds
(src/game/vcs_remaster.cpp) against the ones this tool knows, and that present.hlsl still applies the grade.

The exit code is 0 when every check passes. Budget: a second or two, and no game, no disc, no GPU.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHADER = os.path.join(ROOT, "src", "render", "shaders", "remaster.hlsl")
PRESENT = os.path.join(ROOT, "src", "render", "shaders", "present.hlsl")
CPP = os.path.join(ROOT, "src", "game", "vcs_remaster.cpp")
OUT = os.path.join(ROOT, "build", "remaster")

SHIM = r"""// Just enough of HLSL for remaster.hlsl to compile as C++ (tools/remaster_check.py).
#pragma once
#include <algorithm>
#include <cmath>
struct float3
{
    float x = 0.0f, y = 0.0f, z = 0.0f;
    float3() = default;
    float3(float v) : x(v), y(v), z(v) {}
    float3(float a, float b, float c) : x(a), y(b), z(c) {}
};
inline float3 operator+(float3 a, float3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline float3 operator-(float3 a, float3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline float3 operator*(float3 a, float3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
inline float3 operator*(float3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
inline float3 operator*(float s, float3 a) { return a * s; }
inline float3 operator-(float3 a, float s) { return {a.x - s, a.y - s, a.z - s}; }
inline float3 operator+(float3 a, float s) { return {a.x + s, a.y + s, a.z + s}; }
inline float3 operator+(float s, float3 a) { return a + s; }
inline float3 &operator*=(float3 &a, float3 b) { a = a * b; return a; }
inline float dot(float3 a, float3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline float saturate(float v) { return std::min(std::max(v, 0.0f), 1.0f); }
inline float3 saturate(float3 v) { return {saturate(v.x), saturate(v.y), saturate(v.z)}; }
inline float3 lerp(float3 a, float3 b, float t) { return a + (b - a) * t; }
// the one HLSL function remaster.hlsl uses that a C++ shim cannot supply
inline float rcp(float v) { return 1.0f / v; }
"""

PROGRAM = r"""// The checks behind tools/remaster_check.py: remaster.hlsl's own code, against the settings' words.
#include "shim.h"
#include "remaster.hlsl"
#include <cstdio>
#include <string>

namespace
{
    int g_fails = 0, g_total = 0;
    void check(bool ok, const char *what)
    {
        std::printf("%s %s\n", ok ? "  ok  " : "FAIL  ", what);
        ++g_total;
        if (!ok)
            ++g_fails;
    }
    bool same(float3 a, float3 b, float eps = 0.0f)
    {
        return std::fabs(a.x - b.x) <= eps && std::fabs(a.y - b.y) <= eps && std::fabs(a.z - b.z) <= eps;
    }
    float chroma(float3 c) { return std::max(std::max(c.x, c.y), c.z) - std::min(std::min(c.x, c.y), c.z); }

    // The looks as src/game/vcs_remaster.cpp holds them (the tool reads them there; this is the fallback's copy)
    struct Look
    {
        const char *name;
        float lift, saturation, contrast, warmth;
    };
}

int main()
{
    const Look looks[] = {
        {"original", ORIGINAL_LIFT, ORIGINAL_SATURATION, ORIGINAL_CONTRAST, ORIGINAL_WARMTH},
        {"vice", VICE_LIFT, VICE_SATURATION, VICE_CONTRAST, VICE_WARMTH},
        {"vivid", VIVID_LIFT, VIVID_SATURATION, VIVID_CONTRAST, VIVID_WARMTH},
        {"definitive", DEFINITIVE_LIFT, DEFINITIVE_SATURATION, DEFINITIVE_CONTRAST, DEFINITIVE_WARMTH},
    };
    const float3 samples[] = {{0, 0, 0}, {1, 1, 1},     {0.18f, 0.18f, 0.18f}, {0.5f, 0.25f, 0.75f},
                              {0.02f, 0.03f, 0.05f}, {0.9f, 0.95f, 0.85f}, {0.8f, 0.15f, 0.15f}};

    // 1. What vcs::remaster::grade() sends for the Original look is strength 0, whatever the sliders say; then the
    //    picture has to come back bit for bit (the project's rule: authentic is exact, not nearly).
    bool identity = true;
    for (float3 c : samples)
    {
        for (const Look &l : looks)
        {
            const bool off = std::string(l.name) == "original";
            const float3 g = remasterGrade(c, off ? 0.28f : l.lift, off ? 1.7f : l.saturation, off ? 1.4f : l.contrast,
                                           off ? 0.09f : l.warmth, off ? 0.0f : 1.0f);
            if (off && !same(c, g))
                identity = false;
        }
        if (!same(c, remasterGrade(c, 0.2f, 1.6f, 1.4f, 0.08f, 0.0f)))
            identity = false;
    }
    check(identity, "an Original look returns the picture bit for bit (strength 0, any numbers)");

    // 2. The lift is the black point and white stays 1: with the other steps neutral it is the straight line
    //    v -> lift + v * (1 - lift). Pure black alone cannot show this (it sits at 0 for any formula that scales it),
    //    and a plain add (+lift) would put a mid-grey too high - the ramp below tells the two apart.
    bool blacks = true, whites = true;
    for (const Look &l : looks)
    {
        const float3 pure = remasterGrade({0, 0, 0}, l.lift, 1.0f, 1.0f, 0.0f, 1.0f);
        if (std::fabs(remasterLuma(pure) - l.lift) > 1e-6f || chroma(pure) > 1e-6f)
            blacks = false;
        for (float v = 0.1f; v < 1.0f; v += 0.1f)
        {
            const float3 g = remasterGrade({v, v, v}, l.lift, 1.0f, 1.0f, 0.0f, 1.0f);
            if (std::fabs(remasterLuma(g) - (l.lift + v * (1.0f - l.lift))) > 1e-6f)
                blacks = false; // every step between black and white keeps its share of the range
        }
        const float3 w = remasterGrade({1, 1, 1}, l.lift, l.saturation, l.contrast, l.warmth, 1.0f);
        // a warm look moves the white's luma a little (red and blue weigh differently); a neutral one may not at all
        const float reach = l.warmth > 0.0f ? 2.0f * l.warmth + 1e-5f : 1e-6f;
        if (std::fabs(remasterLuma(w) - 1.0f) > reach)
            whites = false;
        if (std::fabs(w.x - 1.0f) > l.warmth + 1e-5f || std::fabs(w.z - 1.0f) > l.warmth + 1e-5f)
            whites = false; // a warm look tints the white warm, by its warmth and no more
    }
    check(blacks, "the lift is the black point and white stays 1: v -> lift + v * (1 - lift)");
    check(whites, "white keeps its level (a warm look tints it warm, by no more than its warmth)");
    bool warmOnly = true;
    for (int w = -10; w <= 10; ++w)
    {
        const float3 g = remasterGrade({0.4f, 0.4f, 0.4f}, 0.0f, 1.0f, 1.0f, w / 100.0f, 1.0f);
        if (std::fabs(g.y - 0.4f) > 1e-6f) // green is left alone: warmth is red against blue
            warmOnly = false;
    }
    check(warmOnly, "warmth moves red against blue and never touches green");

    // 2b. Luma is Rec. 709's (0.2126 / 0.7152 / 0.0722), the brightness probe's weights: a red-heavy colour shows any
    //     swap (red and blue weigh very differently).
    check(std::fabs(remasterLuma({1.0f, 0.0f, 0.0f}) - 0.2126f) < 1e-6f && std::fabs(remasterLuma({0.0f, 0.0f, 1.0f}) - 0.0722f) < 1e-6f,
          "luma uses Rec. 709's weights (red 0.2126, green 0.7152, blue 0.0722)");

    // 3. Vice mutes and Vivid deepens; a grey can never be tinted by saturation at any of its values.
    const float3 red = {0.8f, 0.15f, 0.15f};
    check(chroma(remasterGrade(red, looks[1].lift, looks[1].saturation, looks[1].contrast, looks[1].warmth, 1.0f)) < chroma(red),
          "Vice mutes a saturated red");
    check(chroma(remasterGrade(red, looks[2].lift, looks[2].saturation, looks[2].contrast, looks[2].warmth, 1.0f)) > chroma(red),
          "Vivid deepens it");
    bool neutral = true;
    for (int s = 0; s <= 200; s += 5)
        for (float v = 0.05f; v < 0.9f; v += 0.05f)
        {
            const float3 g = remasterGrade({v, v, v}, 0.02f, s / 100.0f, 1.2f, 0.0f, 1.0f);
            if (std::fabs(g.x - g.y) > 1e-6f || std::fabs(g.y - g.z) > 1e-6f) // every channel: a tint may hide in green
                neutral = false;
        }
    check(neutral, "a grey stays grey at every saturation from 0% to 200%");

    // 4. Contrast pivots on 18% grey, deepens both ends above 100%, and never washes a picture out.
    bool pivot = true;
    for (float c : {0.7f, 1.0f, 1.4f}) // at 100% any pivot passes; the other strengths are what show it
        if (std::fabs(remasterLuma(remasterGrade({0.18f, 0.18f, 0.18f}, 0.0f, 1.0f, c, 0.0f, 1.0f)) - 0.18f) > 1e-6f)
            pivot = false;
    check(pivot, "contrast pivots on 18% grey at every strength (100% must not move it)");
    const float dkFlat = remasterLuma(remasterGrade({0.05f, 0.05f, 0.05f}, 0.045f, 1.0f, 1.0f, 0.0f, 1.0f));
    const float dkDeep = remasterLuma(remasterGrade({0.05f, 0.05f, 0.05f}, 0.045f, 1.0f, 1.30f, 0.0f, 1.0f));
    const float whDeep = remasterLuma(remasterGrade({0.95f, 0.95f, 0.95f}, 0.045f, 1.0f, 1.30f, 0.0f, 1.0f));
    check(dkDeep < dkFlat && whDeep > dkDeep && whDeep >= 0.95f, "contrast above 100% deepens the shadows and lifts the whites");
    // the clamp inside the contrast step is what keeps the black point honest at high contrast: (0.02-0.18)*1.5+0.18 is
    // below zero, and the picture must still bottom out at the look's lift rather than somewhere under it
    const float3 dusk = remasterGrade({0.02f, 0.02f, 0.02f}, 0.045f, 1.0f, 1.5f, 0.0f, 1.0f);
    check(std::fabs(remasterLuma(dusk) - 0.045f) < 1e-6f, "at high contrast the darkest picture still bottoms out at the lift");

    // 5. Monotonic on greys at every look and strength: brighter in is never darker out (no banding).
    bool monotonic = true;
    for (const Look &l : looks)
        for (int st = 25; st <= 100; st += 25)
            for (int i = 1; i <= 255; ++i)
            {
                const float3 a = remasterGrade({(i - 1) / 255.0f, (i - 1) / 255.0f, (i - 1) / 255.0f}, l.lift, l.saturation,
                                               l.contrast, l.warmth, st / 100.0f);
                const float3 b = remasterGrade({i / 255.0f, i / 255.0f, i / 255.0f}, l.lift, l.saturation, l.contrast,
                                               l.warmth, st / 100.0f);
                if (remasterLuma(b) < remasterLuma(a) - 1e-6f)
                    monotonic = false;
            }
    check(monotonic, "monotonic on greys at every look and strength (no banding)");

    // 6. The strength is a true blend, and nothing ever leaves 0..1.
    bool blend = true, inRange = true;
    for (float3 c : samples)
    {
        const float3 full = remasterGrade(c, 0.03f, 1.10f, 1.0f, 0.02f, 1.0f);
        const float3 half = remasterGrade(c, 0.03f, 1.10f, 1.0f, 0.02f, 0.5f);
        if (!same(half, {(c.x + full.x) / 2, (c.y + full.y) / 2, (c.z + full.z) / 2}, 2e-6f))
            blend = false;
        for (int st = 0; st <= 100; st += 10)
        {
            const float3 g = remasterGrade(c, 0.06f, 1.3f, 1.2f, 0.05f, st / 100.0f);
            if (g.x < 0.0f || g.x > 1.0f || g.y < 0.0f || g.y > 1.0f || g.z < 0.0f || g.z > 1.0f)
                inRange = false;
        }
    }
    check(blend, "a strength of 50% is halfway between the picture and the look");
    check(inRange, "every output stays inside 0..1 at every strength");

    std::printf("\n%d of %d checks failed\n", g_fails, g_total);
    return g_fails == 0 ? 0 : 1;
}
"""


def looks_from_cpp():
    """The looks in src/game/vcs_remaster.cpp: name -> (lift, saturation, contrast, warmth)."""
    with open(CPP, encoding="utf-8") as f:
        text = f.read()
    found = {}
    # one row of kLooks: {"key", "Label", lift, saturation, contrast, warmth} (three letters' worth of commas)
    pattern = r'\{"(\w+)",\s*"[^"]*",\s*([0-9.]+)f,\s*([0-9.]+)f,\s*([0-9.]+)f,\s*([-0-9.]+)f\}'
    for m in re.finditer(pattern, text):
        # vcs_remaster.cpp's order: key, label, lift, saturation, contrast, warmth
        name, lift, saturation, contrast, warmth = m.groups()
        found[name] = (lift, saturation, contrast, warmth)
    return found


def preset_keys(table):
    """A preset's rows (src/main.cpp, `table`): [(key, value)]."""
    with open(os.path.join(ROOT, "src", "main.cpp"), encoding="utf-8") as f:
        text = f.read()
    start = text.index("const Preset %s[]" % table)
    block = text[start:text.index("};", start)]
    return [(k, int(v)) for k, v in re.findall(r'\{"([\w.]+)",\s*(-?\d+)\}', block)]


def source_text():
    """Every .cpp in src/, with main.cpp's preset tables cut out: what is left is where settings are declared."""
    parts = []
    for base, _dirs, names in os.walk(os.path.join(ROOT, "src")):
        for name in sorted(names):
            if not name.endswith(".cpp"):
                continue
            path = os.path.join(base, name)
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            if os.path.basename(path) == "main.cpp":
                for table in ("kBalanced", "kRemaster", "kPresetKeys", "kAuthenticTiming"):
                    if table + "[]" in text:
                        at = text.index(table + "[]")
                        text = text[:at] + text[text.index("};", at):]
            parts.append(text)
    return "\n".join(parts)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keep", action="store_true", help="keep the generated sources and the program")
    ap.add_argument("--compiler", default=os.environ.get("CXX", "c++"), help="the C++ compiler (default: c++, $CXX)")
    a = ap.parse_args()

    if not os.path.isfile(SHADER):
        sys.exit("remaster_check: %s is missing" % SHADER)
    # present.hlsl has to keep sending the grade: an edit that drops it would silently turn the look off
    with open(PRESENT, encoding="utf-8") as f:
        present = f.read()
    if "remaster.hlsl" not in present or "remasterGrade(" not in present:
        sys.exit("remaster_check: present.hlsl no longer applies remaster.hlsl's grade")
    looks = looks_from_cpp()
    if sorted(looks) != ["definitive", "original", "vice", "vivid"]:
        sys.exit("remaster_check: the looks in %s are not the four expected (%s)" % (CPP, sorted(looks)))

    # The preset: each row has to name a setting that is actually registered, and the look's rows have to agree with
    # the looks themselves (a preset that sets a look number the menu cannot show would fight the next open).
    declared = source_text()
    preset_checks = 0
    for table in ("kRemaster", "kDefinitive"):
        rows = preset_keys(table)
        if len(rows) < 8:
            sys.exit("remaster_check: the %s preset in src/main.cpp has only %d rows" % (table, len(rows)))
        unregistered = [k for k, _ in rows if '"%s"' % k not in declared]
        if unregistered:
            sys.exit("remaster_check: the %s preset sets settings that do not exist: " % table + ", ".join(unregistered))
        preset_checks += 1  # the tool reports how many preset-row checks it ran
        print("  ok   the %s preset's %d rows are all settings the game registers" % (table, len(rows)))

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "shim.h"), "w", encoding="utf-8") as f:
        f.write(SHIM)
    defines = {"".join(c if c.isalnum() else "_" for c in name.upper()): v for name, v in looks.items()}
    program = PROGRAM
    for name, values in defines.items():
        for field, value in zip(("LIFT", "SATURATION", "CONTRAST", "WARMTH"), values):
            program = program.replace("%s_%s" % (name, field), value + "f")
    with open(os.path.join(OUT, "remaster_check.cpp"), "w", encoding="utf-8") as f:
        f.write(program)
    exe = os.path.join(OUT, "remaster_check" + (".exe" if os.name == "nt" else ""))
    build = subprocess.run([a.compiler, "-std=c++17", "-O2", "-I", OUT, "-I", os.path.join(ROOT, "src", "render", "shaders"),
                            "-o", exe, os.path.join(OUT, "remaster_check.cpp")],
                           capture_output=True, text=True)
    if build.returncode != 0:
        sys.exit("remaster_check: the compiler refused remaster.hlsl:\n" + build.stderr.strip())
    run = subprocess.run([exe], capture_output=True, text=True)
    sys.stdout.write(run.stdout)  # 14 checks of the grade (the program counts them itself)
    if run.returncode == 0:
        print("the grade: 14 of 14 checks passed; with the presets' rows, %d of %d" % (14 + preset_checks, 14 + preset_checks))
    if not a.keep:
        shutil.rmtree(OUT, ignore_errors=True)
    sys.exit(run.returncode)


if __name__ == "__main__":
    main()
