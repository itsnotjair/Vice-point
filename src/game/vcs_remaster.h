// The Remaster look (docs/REMASTER.md): the colour grade over the finished picture, and the "Remaster" preset that
// turns the other pictures-quality settings on with it.
//
// Off by default (the project's rule: authentic unless the player asks). Graphics > Image quality > Look picks the
// grade; its four sliders under "Colour" adjust whichever look is picked. The Remaster preset (Display > Presets,
// next to Authentic and Balanced) sets the look and the picture-quality settings in one click - it lives with the
// other presets in src/main.cpp, which owns them. The grade itself is one function in
// src/render/shaders/remaster.hlsl, run by the presenter's final quad (src/render/presenter.cpp), so it reaches the
// whole frame - the 3D picture, the HUD, the menus and the movies alike - at the window's resolution, and costs one
// pixel shader with no extra passes.
//
// The values reach the presenter through the plain atomics below (the settings menu is on the main thread, the
// presenter too, but the tools' control channel can change a look mid-frame), and `revision()` lets the presenter
// know when its constant buffer needs writing again.
//
// VCS_REMASTER=0|1 forces the look off or on for one run (the tests' A/B), VCS_REMASTER_LOOK=<key> picks one.
#pragma once

#include <cstdint>

namespace vcs::remaster
{
    // A look: the grade's four numbers (remaster.hlsl), as one preset. `key` is its value in vcs.ini.
    struct Look
    {
        const char *key;
        const char *label;
        float lift;       // what pure black becomes
        float saturation; // 1 = as drawn
        float contrast;   // 1 = as drawn (around 18% grey)
        float warmth;     // + warm, - cool, 0 = as drawn
    };

    enum LookId
    {
        LookOriginal = 0, // the picture as the GS draws it (every number neutral)
        LookVice,         // the deep, muted, warm evening the name promises
        LookVivid,        // saturated and crisp, the picture left as it was otherwise
        LookDefinitive,   // the top tier: a filmic, cinematic grade (lifted blacks, strong contrast, rich warm colour)
        LookCount,
    };

    // The looks, in menu order (index = LookId).
    const Look *looks();
    // The look in effect: 0 (Original) unless chosen; a look key for VCS_REMASTER_LOOK.
    int lookId();
    // Called by the settings (main thread): the look, and its strength when not Original.
    void setLook(int id);
    void setStrength(int percent);
    void setSetting(const char *key, int value); // one of the four colour sliders, by its vcs.ini key
    int setting(const char *key);                // its current value

    // What the presenter sends the shader: the grade's four numbers, then the strength's blend 0..1 (the Original
    // look's are all neutral and its strength 0). Writes `out[5]` = {lift, saturation, contrast, warmth, strength}.
    void grade(float out[5]);
    // Changes whenever grade() could return something new (the presenter's constant buffer).
    uint64_t revision();

    // Graphics > Image quality > Look and its strength, Graphics > Colour: the four sliders.
    void registerSettings();
}
