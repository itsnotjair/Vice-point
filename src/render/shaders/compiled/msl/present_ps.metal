#pragma clang diagnostic ignored "-Wmissing-prototypes"

#include <metal_stdlib>
#include <simd/simd.h>

using namespace metal;

struct VSOut
{
    float4 pos;
    float2 uv;
};

struct Params
{
    float4 rect;
    float2 uvMax;
    float4 grade;
    float4 grade2;
};

struct vcs_main_out
{
    float4 _entryPointOutput [[color(0)]];
};

struct vcs_main_in
{
    float2 i_uv [[user(locn0)]];
};

static inline __attribute__((always_inline))
float remasterLuma(thread const float3& c)
{
    return dot(c, float3(0.2125999927520751953125, 0.715200006961822509765625, 0.072200000286102294921875));
}

static inline __attribute__((always_inline))
float3 remasterGrade(thread const float3& rgb, thread const float& lift, thread const float& saturation, thread const float& contrast, thread const float& warmth, thread const float& strength)
{
    if (strength <= 0.0)
    {
        return rgb;
    }
    float3 c = fast::clamp(rgb, float3(0.0), float3(1.0));
    c = fast::clamp(((c - float3(0.180000007152557373046875)) * contrast) + float3(0.180000007152557373046875), float3(0.0), float3(1.0));
    float3 param = c;
    float l = remasterLuma(param);
    c = mix(float3(l), c, float3(saturation));
    c *= float3(1.0 + warmth, 1.0, 1.0 - warmth);
    c = float3(lift) + (c * (1.0 - lift));
    return fast::clamp(mix(rgb, c, float3(fast::clamp(strength, 0.0, 1.0))), float3(0.0), float3(1.0));
}

static inline __attribute__((always_inline))
float4 _main(thread const VSOut& i, texture2d<float> picture, sampler pictureSampler, constant Params& _119)
{
    float4 c = picture.sample(pictureSampler, i.uv);
    float3 param = c.xyz;
    float param_1 = _119.grade.x;
    float param_2 = _119.grade.y;
    float param_3 = _119.grade.z;
    float param_4 = _119.grade.w;
    float param_5 = _119.grade2.x;
    return float4(remasterGrade(param, param_1, param_2, param_3, param_4, param_5), c.w);
}

fragment vcs_main_out vcs_main(vcs_main_in in [[stage_in]], constant Params& _119 [[buffer(0)]], texture2d<float> picture [[texture(0)]], sampler pictureSampler [[sampler(0)]], float4 gl_FragCoord [[position]])
{
    vcs_main_out out = {};
    VSOut i;
    i.pos = gl_FragCoord;
    i.uv = in.i_uv;
    VSOut param = i;
    out._entryPointOutput = _main(param, picture, pictureSampler, _119);
    return out;
}

