// The Remaster look (render/presenter.cpp, present.hlsl): the colour grade over the finished picture.
//
// One function, no resources of its own - present.hlsl includes it inside its pixel shader, and
// tools/remaster_check.py compiles the same maths as C++ to check it against the settings' words (identity at 0,
// Vice only muting what is muted, ...). The order of the steps is what makes each control honest:
//
//   contrast  around 18% grey, then clamped at both ends (so contrast above 100% deepens blacks and whites alike);
//   saturation around each pixel's own luma (a grey can never be tinted by it);
//   temperature  red against blue, green left alone (a warm or cool light);
//   lift      the black point, last, as `lift + c * (1 - lift)`: pure black becomes exactly `lift` and white stays
//             white, whatever the steps before it did.
//
// `strength` blends the finished look over the untouched picture, and at 0 the function returns the sample bit for
// bit - the Original look is the GS's picture exactly, not nearly.

#ifndef VCS_REMASTER_HLSL
#define VCS_REMASTER_HLSL

// Rec. 709 luma, the weights the brightness probe uses (render/presenter.cpp, frameLuma).
float remasterLuma(float3 c) { return dot(c, float3(0.2126, 0.7152, 0.0722)); }

// `lift`: what pure black becomes (0.045: a soft shadow). `saturation`: 1 as drawn, below 1 muted. `contrast`: 1 as
// drawn, around 18% grey. `warmth`: + warm, - cool, 0 as drawn. `strength`: 0 off, 1 all of it.
float3 remasterGrade(float3 rgb, float lift, float saturation, float contrast, float warmth, float strength)
{
    if (strength <= 0.0)
        return rgb; // Original: the picture exactly as the GS drew it
    float3 c = saturate(rgb);
    c = saturate((c - 0.18) * contrast + 0.18); // the white and black ends of the curve
    const float l = remasterLuma(c);
    c = lerp(float3(l, l, l), c, saturation);
    c *= float3(1.0 + warmth, 1.0, 1.0 - warmth);
    c = lift + c * (1.0 - lift);
    return saturate(lerp(rgb, c, saturate(strength)));
}

#endif
