// The game's picture letterboxed into the target: one quad from the vertex id (triangle strip of 4), with the
// remaster's colour grade over it (docs/REMASTER.md: shaders/remaster.hlsl, src/game/vcs_remaster.cpp).
#include "remaster.hlsl"

cbuffer Params : register(b0)
{
    float4 rect;   // NDC: left, top, right, bottom
    float2 uvMax;  // the used part of the texture
    // The remaster's grade (vcs::remaster::grade): four numbers and the strength's blend, in two registers. All
    // neutral (and strength 0) = the picture exactly as the GS drew it.
    float4 grade;   // lift, saturation, contrast, warmth
    float4 grade2;  // strength, 0, 0, 0
};

struct VSOut
{
    float4 pos : SV_Position;
    float2 uv : TEXCOORD0;
};

VSOut vs_main(uint id : SV_VertexID)
{
    const float2 c = float2(id & 1, id >> 1);
    VSOut o;
    o.pos = float4(lerp(rect.x, rect.z, c.x), lerp(rect.y, rect.w, c.y), 0.0, 1.0);
    o.uv = c * uvMax;
    return o;
}

Texture2D picture : register(t0);
SamplerState pictureSampler : register(s0);

float4 ps_main(VSOut i) : SV_Target
{
    const float4 c = picture.Sample(pictureSampler, i.uv);
    // the alpha stays the sample's: the pipeline blends with it over the letterbox's black
    return float4(remasterGrade(c.rgb, grade.x, grade.y, grade.z, grade.w, grade2.x), c.a);
}
