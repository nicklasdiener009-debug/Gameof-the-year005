// Rain around the eye: where a corner of one streak or of one ring on the ground is, in centimetres from the eye.
//
// The drops hang in the world, not on the eye: walking goes through them. Every drop that leaves the box on one side
// comes in again on the other. Corner -1 to 1. Own: 0 to 1, another one for each. Ring: 1 for a ring where a drop lands.
// Eye: its place. Box: size of the box. Wind: centimetres a second. Much: how hard it rains, 0 to 1.
// Top: height of land or roof under the streak or ring, from the map that Cover hands over (rain_spot.hlsl).
float Period = 4096.0;
float3 Dice = frac(sin(float3(Own * 127.1 + 1.7, Own * 269.5 + 3.1, Own * 419.2 + 5.3)) * 43758.5453);
Seen = Dice.z * 0.96 < Much ? 1.0 : 0.0;
if (Ring > 0.5)
{
    // Each lands again and again, always somewhere else.
    float Turn = Dice.x + Time * floor(Period / 0.42) / Period;
    Age = frac(Turn);
    float3 Mesh = float3(Spot.x, Spot.y, Top + 1.5);
    float Wide = 1.0 + 6.5 * sqrt(Age);
    Seen *= 1.0 - Age;
    return Mesh - Eye + float3(Corner.x, Corner.y, 0.0) * Wide * Seen;
}
Age = 0.0;
float3 Fall = float3(Wind.x, Wind.y, -950.0);
float High = Spot.z;
// Under a roof there is none, and it ends where it lands.
Seen *= High > Top + 10.0 ? 1.0 : 0.0;
float3 At = float3(Spot.x, Spot.y, High) - Eye;
float Away = length(At);
// Never thinner than about a pixel, but fainter instead.
float Thin = max(0.30, Away * 0.0010);
Seen *= saturate((Away - 40.0) / 120.0) * saturate((Box * 0.5 - length(At.xy)) / 200.0) * (0.30 / Thin * 0.5 + 0.5);
float3 Across = normalize(cross(Fall, At));
return At + Fall * (0.019 * Corner.y) * (0.7 + 0.6 * Dice.y) * min(Seen * 9.0, 1.0) + Across * (Corner.x * Thin * min(Seen * 9.0, 1.0));
