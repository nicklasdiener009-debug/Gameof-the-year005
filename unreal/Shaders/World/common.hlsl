struct Tools {
    float hash(float2 p) {
        float3 q = frac(float3(p.xyx) * 0.1031);
        q += dot(q, q.yzx + 33.33);
        return frac((q.x + q.y) * q.z);
    }
    float noise(float2 p) {
        float2 i = floor(p), f = frac(p);
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(hash(i), hash(i + float2(1, 0)), f.x), lerp(hash(i + float2(0, 1)), hash(i + float2(1, 1)), f.x), f.y);
    }
    // Shares of the five regions at a place in metres (east, north).
    void regions(Texture2D t, SamplerState s, float2 at, out float w[5]) {
        float4 a = t.SampleLevel(s, at / 8192.0 + 0.5, 0);
        w[0] = a.r; w[1] = a.g; w[2] = a.b; w[3] = a.a;
        w[4] = saturate(1.0 - a.r - a.g - a.b - a.a);
    }
    // Kind of ground, metres to the middle of a road, metres under water.
    float3 soil(Texture2D t, int2 p) {
        float3 v = t.Load(int3(clamp(p, 0, 4095), 0)).rgb * 255.0;
        return float3(v.r + 0.5, v.g * 0.04, v.b * 0.04);
    }
};
Tools tools;
