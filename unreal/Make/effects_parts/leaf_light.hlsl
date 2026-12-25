// A leaf has the shape of a pointed oval with a rib; a speck is a soft dot that only the sun lights.
if (Kind > 0.5)
{
    Cover = saturate(1.0 - dot(Corner, Corner)) * Seen * 0.55;
    return Sun * 0.30;
}
float Rim = abs(Corner.y) + Corner.x * Corner.x * (1.0 - 0.25 * Corner.x) - 0.92;
Cover = Rim < 0.0 && Seen > 0.02 ? 1.0 : 0.0;
float3 Tint = Shade < 0.4 ? lerp(float3(0.30, 0.13, 0.03), float3(0.36, 0.21, 0.05), Shade * 2.5)
    : lerp(float3(0.17, 0.065, 0.025), float3(0.28, 0.09, 0.025), Shade * 1.6 - 0.6);
// Green until the year turns.
float3 Green = lerp(float3(0.07, 0.11, 0.022), float3(0.15, 0.19, 0.045), Shade);
Tint = lerp(Green, Tint, saturate(Turned));
float Rib = 1.0 - 0.35 * smoothstep(0.10, 0.02, abs(Corner.y));
return Tint * Rib * (Sun * 0.17 + Sky * 0.30);
