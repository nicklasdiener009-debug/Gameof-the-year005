// Where in the world a streak or ring of rain.hlsl is now. By itself, because the height under it is looked up in between.
float Period = 4096.0;
float3 Dice = frac(sin(float3(Own * 127.1 + 1.7, Own * 269.5 + 3.1, Own * 419.2 + 5.3)) * 43758.5453);
float3 Free;
if (Ring > 0.5)
{
    float Turn = Dice.x + Time * floor(Period / 0.42) / Period;
    float Number = fmod(floor(Turn), 4096.0);
    float2 Again = frac(sin(float2(Number * 12.9898 + Own * 78.2, Number * 39.346 + Own * 11.1)) * 43758.5453);
    Free = float3(Again.x, Again.y, 0.0) * Box * 0.6;
    float3 Low = Eye - Box * 0.3;
    return float3(Low.x + fmod(Free.x - Low.x + 40000.0 * Box, Box * 0.6), Low.y + fmod(Free.y - Low.y + 40000.0 * Box, Box * 0.6), 0.0);
}
// In winter it is a flake: far slower, and it sails from side to side. Which pieces are, rain.hlsl works out the same way.
float Flake = frac(Dice.x * 57.3 + Own * 13.7) < Snow ? 1.0 : 0.0;
float Speed = Flake > 0.5 ? 80.0 + 60.0 * Dice.y : 950.0;
// Whole falls in a period of the clock, so that nothing jumps when it starts anew.
float3 Size = Box * float3(1.0, 1.0, 0.5);
float Falls = floor(Period * Speed / Size.z);
float Down = frac(Dice.z * 7.7 + Time * Falls / Period);
float Gone = Down * Size.z / Speed;
float Round = (Dice.x + Time * floor(Period * (0.15 + 0.2 * Dice.y)) / Period) * 6.2831853;
Free = float3(Dice.x * Box + Wind.x * Gone, Dice.y * Box + Wind.y * Gone, (1.0 - Down) * Size.z);
Free += float3(sin(Round), cos(Round), 0.0) * (28.0 * Flake);
// Little of it below the eye, where the ground is.
float3 From = Eye - Size * float3(0.5, 0.5, 0.35);
return From + frac((Free - From) / Size) * Size;
