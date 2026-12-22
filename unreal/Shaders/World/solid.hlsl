//! in: float3 P, float3 N, float4 Paint, float3 Tint, float Sort, Texture2D Regions, Texture2D Slabs; out: float Rough, float Metal
// Bark, stone and ore. Sort: 0 bark, 1 stone, 2 ore, whose Tint is the metal in it.
float w[5];
tools.regions(Regions, RegionsSampler, P.yx * 0.01, w);
float cold = 0.0, tar = 0.0;
float3 cliff = 0.0;
for (int r = 0; r < 5; r++) {
    cold += w[r] * SNOW[r];
    tar += w[r] * TAR[r];
    cliff += w[r] * lerp(CLIFF_DARK[r], CLIFF_LIGHT[r], 0.6);
}
Rough = 0.9;
Metal = 0.0;
float3 c = Paint.rgb;
float side = smoothstep(0.4, 0.6, abs(N.x) / (abs(N.x) + abs(N.y) + 1e-4));
float2 u = lerp(float2(P.x, -P.z), float2(P.y, -P.z), side) * 0.01;
float4 m = Slabs.Sample(SlabsSampler, u / 3.7);
if (Sort < 0.5) {
    c *= Tint * 1.2;
} else {
    // Stone takes the colour of the cliffs around it.
    c = lerp(c, cliff * dot(c, float3(2.2, 2.2, 2.2)), 0.7) * (0.72 + 0.5 * m.r);
    c *= Sort < 1.5 ? Tint * 1.2 : 0.7;
}
if (Sort > 1.5) {
    // The metal runs in broad veins and stains the stone around them.
    float3 q = P * 0.011;
    float vein = abs(tools.noise(q.xy + q.z * 0.7) + 0.5 * tools.noise(q.yz * 2.1 + 9.0) - 0.75);
    float stain = smoothstep(0.42, 0.10, vein);
    float pure = smoothstep(0.13, 0.05, vein);
    c = lerp(c, Tint * (0.35 + 0.5 * m.r), stain * 0.55);
    c = lerp(c, Tint * (0.75 + 0.5 * m.r), pure);
    Rough = lerp(Rough, 0.42, pure);
    Metal = 0.55 * pure;
} else {
    // Moss on top, damp below.
    float up = N.z + 0.5 * (tools.noise(P.xy * 0.017) - 0.5);
    float moss = smoothstep(0.62, 0.95, up) * (Sort < 0.5 ? 0.5 : 0.8) * (1.0 - cold);
    c = lerp(c, float3(0.072, 0.085, 0.028) * (0.7 + 0.6 * m.r), moss);
}
c *= 1.0 - 0.45 * tar;
float lies = smoothstep(0.50, 0.80, N.z + 0.3 * (tools.noise(P.xy * 0.02) - 0.5)) * saturate(cold * 1.1);
Rough = lerp(Rough, 0.6, lies);
return lerp(c, float3(0.58, 0.66, 0.77), lies);
