// Where in the world a leaf or speck of leaf.hlsl is now.
float Period = 4096.0;
float3 Dice = frac(sin(float3(Own * 127.1 + 2.7, Own * 269.5 + 4.1, Own * 419.2 + 6.3)) * 43758.5453);
float Speed = Kind > 0.5 ? 6.0 : 70.0 + 50.0 * Dice.y;
float3 Size = Box * float3(1.0, 1.0, 0.5);
float Down = frac(Dice.z * 7.7 + Time * floor(max(Period * Speed / Size.z, 1.0)) / Period);
float Sway = Kind > 0.5 ? 14.0 : 55.0;
float Round = (Dice.x + Time * floor(Period * (0.12 + 0.18 * Dice.y)) / Period) * 6.2831853;
float Gone = Down * Size.z / Speed;
float3 Free = float3(Dice.x * Box, Dice.y * Box, (1.0 - Down) * Size.z) + float3(sin(Round), cos(Round), 0.0) * Sway;
Free.xy += Wind * min(Gone, 30.0) * (Kind > 0.5 ? 0.25 : 0.8);
// Little of it below the eye, where the ground is.
float3 From = Eye - Size * float3(0.5, 0.5, 0.35);
return From + frac((Free - From) / Size) * Size;
