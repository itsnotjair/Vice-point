// See vcs_remaster.h. The grade's numbers, its settings, and the one-click Remaster preset.
#include "game/vcs_remaster.h"

#include "settings/settings.h"

#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace vcs::remaster
{
    namespace
    {
        // The looks (vcs_remaster.h). Every number of the Original look is neutral: the grade is then the identity,
        // and the picture is the GS's - the default.
        const Look kLooks[LookCount] = {
            // key,         label,        lift,  saturation, contrast, warmth
            {"original", "Original", 0.000f, 1.00f, 1.00f, 0.000f},
            {"vice", "Vice", 0.045f, 0.86f, 1.06f, 0.035f},
            {"vivid", "Vivid", 0.010f, 1.18f, 1.04f, 0.010f},
            // Definitive: the top tier - a Mafia 3-style filmic grade (deep shadows, warm amber, high contrast).
            // Evokes Mafia 3's cinematic look as a colour pass only; no bloom (sourced/neon glow), HDR or
            // real-time lighting.
            {"definitive", "Definitive", 0.020f, 0.95f, 1.30f, 0.080f},
        };

        std::atomic<int> g_look{LookOriginal};  // LookId
        std::atomic<int> g_strength{100};       // percent
        std::atomic<float> g_lift{kLooks[LookOriginal].lift};
        std::atomic<float> g_saturation{kLooks[LookOriginal].saturation};
        std::atomic<float> g_contrast{kLooks[LookOriginal].contrast};
        std::atomic<float> g_warmth{kLooks[LookOriginal].warmth};
        std::atomic<uint64_t> g_revision{0};

        void changed() { g_revision.fetch_add(1, std::memory_order_relaxed); }

        // The four sliders: the vcs.ini key, the look's field, the live value, and the setting's range and scale.
        // The settings registry holds integers only, so a slider is saved as an integer of `per` units per 1.0: the
        // lift and the warmth need three places nought-point-nought-fort (4.5% = 45, 3.5% = 35), so they are saved in
        // 1/1000 and the saturation and contrast in 1/100.
        struct Slider
        {
            const char *key;
            float Look::*field;
            std::atomic<float> *value;
            int min, max;
            float per;
        };
        const Slider kSliders[4] = {
            {"graphics.colour_lift", &Look::lift, &g_lift, 0, 250, 1000.0f},           // saved 0 .. 250 = 0 .. 25%
            {"graphics.colour_saturation", &Look::saturation, &g_saturation, 0, 200, 100.0f}, // 0 .. 200%
            {"graphics.colour_contrast", &Look::contrast, &g_contrast, 50, 150, 100.0f},      // 50 .. 150%
            {"graphics.colour_warmth", &Look::warmth, &g_warmth, -100, 100, 1000.0f},          // -0.1 .. 0.1
        };

        int toUnits(int i, float v) { return static_cast<int>(std::lround(v * kSliders[i].per)); }
        float fromUnits(int i, int v) { return static_cast<float>(v) / kSliders[i].per; }

        int sliderIndex(const char *key)
        {
            for (int i = 0; i < 4; ++i)
                if (std::strcmp(kSliders[i].key, key) == 0)
                    return i;
            return -1;
        }

        // Puts the look's numbers in place (a look changed). The settings of the four sliders follow when the player
        // has them saved differently, so vcs.ini always says what is on screen.
        void adopt(int id, bool updateSettings)
        {
            if (id < 0 || id >= LookCount)
                id = LookOriginal;
            const Look &l = kLooks[id];
            g_lift.store(l.lift);
            g_saturation.store(l.saturation);
            g_contrast.store(l.contrast);
            g_warmth.store(l.warmth);
            g_look.store(id);
            changed();
            if (!updateSettings)
                return;
            for (int i = 0; i < 4; ++i)
            {
                const int v = toUnits(i, l.*(kSliders[i].field));
                if (settings::value(kSliders[i].key) != v)
                    settings::set(kSliders[i].key, v);
            }
        }
    }

    const Look *looks() { return kLooks; }

    int lookId() { return g_look.load(std::memory_order_relaxed); }

    void setLook(int id)
    {
        adopt(id, false); // the menu's own onChange already saved "graphics.look"
    }

    void setStrength(int percent)
    {
        const int v = percent < 0 ? 0 : percent > 100 ? 100 : percent;
        g_strength.store(v, std::memory_order_relaxed);
        changed();
    }

    void setSetting(const char *key, int value)
    {
        const int i = sliderIndex(key);
        if (i < 0)
            return;
        kSliders[i].value->store(fromUnits(i, value), std::memory_order_relaxed);
        changed();
    }

    int setting(const char *key)
    {
        const int i = sliderIndex(key);
        if (i < 0)
            return 0;
        return toUnits(i, kSliders[i].value->load(std::memory_order_relaxed));
    }

    void grade(float out[5])
    {
        // Original is the picture untouched, whatever the sliders say - not "very nearly" but exactly: the shader's
        // strength is 0 there, and the blend returns the sample it was given.
        const int id = g_look.load(std::memory_order_relaxed);
        const bool off = id == LookOriginal;
        out[0] = off ? kLooks[LookOriginal].lift : g_lift.load(std::memory_order_relaxed);
        out[1] = off ? 1.0f : g_saturation.load(std::memory_order_relaxed);
        out[2] = off ? 1.0f : g_contrast.load(std::memory_order_relaxed);
        out[3] = off ? 0.0f : g_warmth.load(std::memory_order_relaxed);
        out[4] = off ? 0.0f : static_cast<float>(g_strength.load(std::memory_order_relaxed)) / 100.0f;
    }

    uint64_t revision() { return g_revision.load(std::memory_order_relaxed); }

    void registerSettings()
    {
        using settings::Type;
        settings::Spec s;

        // ---- the look --------------------------------------------------------------------------------------------
        s.key = "graphics.look";
        s.page = "Graphics";
        s.section = "Image quality";
        s.help = "The colour grade over the whole picture, at the window's resolution: Vice is the deep, muted, warm "
                 "evening of the game's art on a modern screen; Vivid is bright and saturated; Definitive is the top "
                 "tier, a Mafia 3-style filmic grade (deep shadows, strong warm amber, high contrast). Original is the "
                 "picture exactly as the GS draws it. The colour sliders below shape whichever look is chosen.";
        s.type = Type::Choice;
        s.choices = {{"Original", LookOriginal}, {"Vice", LookVice}, {"Vivid", LookVivid}, {"Definitive", LookDefinitive}};
        s.defaultValue = LookOriginal;
        s.env = "VCS_REMASTER_LOOK";
        s.onChange = [](int v) { adopt(v, true); };
        settings::add(s);

        s = {};
        s.key = "graphics.look_strength";
        s.page = "Graphics";
        s.section = "Image quality";
        s.label = "Look strength";
        s.help = "How much of the look over the game's own picture: 100% is all of it, 0% none (the same as Original). "
                 "Half strength suits players who want the colour but not the change.";
        s.type = Type::Integer;
        s.min = 0;
        s.max = 100;
        s.format = "%d%%";
        s.defaultValue = 100;
        s.onChange = [](int v) { setStrength(v); };
        settings::add(s);

        // ---- the four sliders (section "Colour") ------------------------------------------------------------------
        struct Row
        {
            int index;
            const char *key, *label, *help;
            int min, max, def;
            const char *format;
        };
        const Row rows[4] = {
            {0, "graphics.colour_lift", "Black level",
             "How much the deepest blacks open up: 0 is pure black, 45 a soft shadow (4.5%, the Vice look). Only the "
             "very dark end moves, so the picture keeps its contrast.",
             0, 250, 0, "%d"},
            {1, "graphics.colour_saturation", "Saturation",
             "Colour strength: 100 is as drawn, below it muted (the Vice look's 86), above it deeper.",
             0, 200, 100, "%d"},
            {2, "graphics.colour_contrast", "Contrast",
             "Light against dark around the picture's mid-grey: 100 is as drawn, below it flatter, above it deeper.",
             50, 150, 100, "%d"},
            {3, "graphics.colour_warmth", "Warmth",
             "Warm (orange, to the right) or cool (blue, to the left) light over the whole picture: in thousandths, 35 "
             "is the Vice look's warmth.",
             -100, 100, 0, "%+d"},
        };
        for (const Row &r : rows)
        {
            s = {};
            s.key = r.key;
            s.page = "Graphics";
            s.section = "Colour";
            s.label = r.label;
            s.help = r.help;
            s.type = Type::Integer;
            s.min = r.min;
            s.max = r.max;
            s.format = r.format;
            s.defaultValue = r.def;
            s.onChange = [key = r.key](int v) { setSetting(key, v); };
            s.read = [key = r.key] { return setting(key); }; // a look sets them too
            settings::add(s);
        }
    }
}
