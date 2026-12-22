// Leaves that sail down around the eye, and specks of dust that hang in low sunlight. As rain.hlsl: they stay in the
// world, and come in again on the other side.
//
// Kind: 0 a leaf, 1 a speck. Much: how many there are, 0 to 1. Shade: which of its colours, 0 to 1.
float Period = 4096.0;
float3 Dice = frac(sin(float3(Own * 127.1 + 2.7, Own * 269.5 + 4.1, Own * 419.2 + 6.3)) * 43758.5453);
Shade = frac(Dice.x * 31.7);
Seen = Dice.z * 0.96 < Much ? 1.0 : 0.0;
float3 At = Spot - Eye;
float Away = length(At);
Seen *= saturate((Away - 50.0) / 150.0) * saturate((Box * 0.5 - length(At.xy)) / 300.0) * (Spot.z > Top + 6.0 ? 1.0 : 0.0);
if (Kind > 0.5)
{
    return At + (Right * Corner.x + Up * Corner.y) * max(0.35, Away * 0.0009) * min(Seen * 9.0, 1.0);
}
// It rocks from side to side while it turns.
float Turns = floor(Period * (0.25 + 0.35 * Dice.y));
float Round = (Dice.x + Time * Turns / Period) * 6.2831853;
float Tilt = sin(Round * 1.0 + Dice.z * 6.0) * 1.1;
float3 Long = float3(cos(Round * 1.0), sin(Round * 1.0), 0.0);
float3 Flat = normalize(cross(Long, float3(0.0, 0.0, 1.0)));
float3 Side = Flat * cos(Tilt) + float3(0.0, 0.0, 1.0) * sin(Tilt);
return At + (Long * Corner.x * 4.4 + Side * Corner.y * 2.7) * (0.7 + 0.6 * Dice.y) * min(Seen * 9.0, 1.0);
