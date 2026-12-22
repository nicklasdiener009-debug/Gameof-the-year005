//! in: float3 P, float3 Root, float Much, float Time; out:
// How far the wind pushes a corner, in cm. Gusts walk over the land; every tree has its own beat.
float2 r = Root.xy * 0.01;
float gust = 0.6 + 0.4 * sin(Time * 0.5 + (r.x + r.y) * 0.03);
float2 slow = float2(sin(Time * 1.2 + r.x * 0.35), cos(Time * 1.0 + r.y * 0.35));
float2 quick = float2(sin(Time * 2.4 + P.y * 0.021 + r.x), cos(Time * 2.1 + P.x * 0.023 + r.y));
float3 push = float3(slow * 14.0 + quick * 5.0 + float2(6.0, 10.0), quick.x * 3.0);
return push * Much * Much * gust;
