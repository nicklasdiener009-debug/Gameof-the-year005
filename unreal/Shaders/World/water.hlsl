//! in: float3 P, float3 N, float Far, float Time, Texture2D Regions, Texture2D Soft; out: float3 Normal, float Rough, float3 Scatter, float3 Absorb
// Slow dark water with a few broad strokes of light. In the Tar Marsh it is tar.
float w[5];
float2 at = P.yx * 0.01;
tools.regions(Regions, RegionsSampler, at, w);
float tar = 0.0, cold = 0.0;
for (int r = 0; r < 5; r++) { tar += w[r] * TAR[r]; cold += w[r] * SNOW[r]; }
tar = smoothstep(0.3, 0.7, tar);
// Water runs downhill: the steeper, the faster. Two drifts in turn, so nothing stretches.
float fall = saturate(length(N.xy) * 3.0);
float2 down = N.yx / (length(N.xy) + 0.02);
float t = Time * lerp(0.45, 0.05, tar);
float ta = frac(t), tb = frac(t + 0.5), turn = abs(ta * 2.0 - 1.0);
float2 speed = down * (0.8 + 1.8 * fall);
float2 drift = Time * float2(0.05, 0.035) * (1.0 - tar);
float2 ua = (at - speed * ta) / 5.0 + drift, ub = (at - speed * tb) / 5.0 + 0.37 + drift;
float2 ddx_ = ddx(at) / 5.0, ddy_ = ddy(at) / 5.0;
float4 a = Soft.SampleGrad(SoftSampler, ua, ddx_, ddy_), b = Soft.SampleGrad(SoftSampler, ub, ddx_, ddy_);
float4 m = lerp(a, b, turn);
float calm = 1.0 / (1.0 + Far * 0.00012);
Normal = normalize(N + float3(m.a * 2.0 - 1.0, m.b * 2.0 - 1.0, 0.0) * (0.10 + 0.5 * fall) * calm * (1.0 - 0.6 * tar));
float foam = smoothstep(0.62, 0.85, m.r) * smoothstep(0.12, 0.5, fall);
Rough = lerp(lerp(0.12, 0.6, foam), 0.05, tar);
// Per centimetre: what the water throws back and what it swallows.
Scatter = lerp(float3(0.0004, 0.0008, 0.0007), float3(0.00002, 0.000015, 0.00001), tar) + foam * 0.02;
Absorb = lerp(float3(0.020, 0.009, 0.010), float3(0.9, 1.0, 1.1), tar);
return lerp(0.0, 0.7, foam * (1.0 - tar)).xxx;
