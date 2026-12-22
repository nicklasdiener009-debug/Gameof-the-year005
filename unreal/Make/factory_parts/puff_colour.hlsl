// What a flame, spark or puff looks like; see puffs.hlsl. Gives its light, and `Cover` how much it hides.
float Far = length(Corner);
float Side = Own * 40.0;
if (Spark > 0.5)
{
    Cover = Fade * step(Far, 0.8);
    return float3(6.0, 2.6, 0.6);
}
// Ragged noise; in a flame it runs upwards.
float2 P = Flame > 0.5 ? Corner * float2(2.2, 1.4) + float2(Side, Side - Old * 2.5) : Corner * 1.7 + Side;
float Bite = 0.0;
float Share = 0.55;
for (int i = 0; i < 3; i++)
{
    float2 K = floor(P);
    float2 F = frac(P);
    F = F * F * (3.0 - 2.0 * F);
    float4 X = float4(K.x, K.x + 1.0, K.x, K.x + 1.0) * 127.1 + float4(K.y, K.y, K.y + 1.0, K.y + 1.0) * 311.7;
    float4 S = frac(sin(X) * 43758.5453);
    Bite += Share * lerp(lerp(S.x, S.y, F.x), lerp(S.z, S.w, F.x), F.y);
    Share *= 0.53;
    P = P * 2.1 + 5.0;
}
if (Flame > 0.5)
{
    // It eats the flame from its edge.
    float Heat = saturate((1.15 - Far) * 1.5 - Bite * (0.7 + 0.9 * Old));
    Cover = Fade * smoothstep(0.0, 0.35, Heat);
    return lerp(float3(1.6, 0.22, 0.03), float3(4.2, 2.1, 0.6), Heat * (1.0 - 0.5 * Old));
}
// It eats the puff from its edge, more as it gets older, and lights it from above.
float Thick = saturate((1.0 - Far) * 1.7 - Bite * (0.6 + 0.6 * Old));
Cover = Fade * smoothstep(0.0, 0.6, Thick);
return lerp(float3(0.15, 0.135, 0.125), float3(0.50, 0.46, 0.43), Old) * (0.8 + 0.5 * (Bite - 0.4));
