//! in: float3 P, float3 N, float4 Paint, float3 Tint, float Sort, float Front, Texture2D Regions; out:
// Leaves, needles and blades. The colour is on the corners of the shape; the region turns
// it to its season. Sort: 0 broad leaves, 1 fir, 2 grass.
float w[5];
tools.regions(Regions, RegionsSampler, P.yx * 0.01, w);
float3 season = 0.0;
float cold = 0.0;
for (int r = 0; r < 5; r++) {
    season += w[r] * (Sort < 0.5 ? LEAF[r] : Sort < 1.5 ? FIR[r] : GRASS[r]);
    cold += w[r] * SNOW[r];
}
float3 c = Paint.rgb * season * Tint * 1.25;
// No two trees quite alike, in patches wider than one tree.
float patch_ = tools.noise(P.yx * 0.0009);
c *= 0.86 + 0.28 * patch_;
if (Sort < 0.5) { c = lerp(c, c * float3(1.25, 0.86, 0.62), smoothstep(0.55, 0.85, tools.noise(P.yx * 0.0021 + 5.0)) * 0.7); }
if (Front < 0.5) { c *= 0.75; }
// Snow lies on the boughs.
float lies = smoothstep(0.45, 0.75, N.z + 0.35 * (tools.noise(P.xy * 0.02 + P.z * 0.013) - 0.5)) * saturate(cold * 1.1) * (Sort < 1.5 ? 0.9 : 0.25);
return lerp(c, float3(0.58, 0.66, 0.77), lies);
