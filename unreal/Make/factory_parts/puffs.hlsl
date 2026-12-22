// Fire and smoke: one mesh of many small squares, each reborn again and again. Gives the place of a
// corner from the middle of the fire or the mouth of the chimney, in centimetres.
//
// Corner -1 to 1, Own a number from 0 to 1 for each square, I the four numbers of the copy, Time the
// factory's clock, Flame 1 or 0. `Old` is its age from 0 to 1, `Fade` how much of it is seen,
// `Spark` whether it is one.
const float Period = 4096.0;
// A whole number of lives fits in the period.
float Life = Flame > 0.5 ? Period / 5600.0 : Period / 640.0;
float Start = frac(Own + I.x);
Old = frac(Start + Time / Life);
Spark = 0.0;
bool bOn = I.z < 0.5;
if (I.w >= 0.0 && Old * Life > fmod(Time - I.w + Period, Period))
{
    // Puffs that left before the switch finish their rise.
    bOn = !bOn;
}
float Side = Start * 40.0;
float2 Flat = Corner;
float3 Middle = 0.0;
if (Flame > 0.5)
{
    // Every flame starts somewhere else and gets thinner as it rises.
    Middle = float3(sin(Side * 3.0) * 20.0, cos(Side * 5.0) * 20.0, Old * 62.0);
    Flat = Corner * float2(1.0 - 0.7 * Old, 1.5) * 28.0 * (1.0 - 0.5 * Old);
    Flat.x += sin(Old * 7.0 + Side) * 4.2 * Old;
    Fade = smoothstep(0.0, 0.15, Old) * (1.0 - Old);
    if (frac(Side * 7.31) < 0.25)
    {
        // A spark: small, bright, and it flies higher.
        Spark = 1.0;
        Middle += float3(sin(Old * 9.0 + Side) * 28.0 * Old, cos(Old * 8.0 + Side) * 28.0 * Old, Old * 84.0);
        Flat = Corner * 1.2;
        Fade = 1.0 - Old * Old;
    }
}
else
{
    Middle = float3(35.0 * Old * sin(Old * 9.0 + Side), 400.0 * Old * Old, Old * 850.0);
    float2 SC;
    sincos(Side + Old * 1.5, SC.x, SC.y);
    Flat = float2(Corner.x * SC.y - Corner.y * SC.x, Corner.x * SC.x + Corner.y * SC.y) * 95.0 * (0.45 + 2.0 * Old);
    Fade = 0.42 * smoothstep(0.0, 0.08, Old) * pow(1.0 - Old, 1.4);
}
if (!bOn)
{
    Flat = 0.0;
}
return Middle + ResolvedView.ViewRight * Flat.x + ResolvedView.ViewUp * Flat.y;
