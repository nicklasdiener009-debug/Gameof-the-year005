// Smoke, steam and dust: where a corner of one puff is, in centimetres from the mouth it comes out of.
//
// Corner -1 to 1. Own: 0 to 1, another one for each puff. Wide: larger where a mesh has fewer of them.
// I: the four numbers of the copy, as in ff_draw.h; Time: the clock they belong to. Right, Up: of the eye.
// Wind: centimetres a second. Lives: how often a puff is born again before the clock starts anew.
// Old: its age, 0 to 1. Fade: how much of it is seen. Side: 1, or -1 when its picture is mirrored.
float Period = 4096.0;
float Life = Period / Lives;
float Start = frac(Own + I.x * 7.31);
float Turn = Start + Time / Life;
Old = frac(Turn);
// Every life goes another way. The number starts anew with the clock.
float Number = fmod(floor(Turn), Lives);
float Dice = frac(sin(Number * 12.9898 + Start * 78.233) * 43758.5453);
float More = frac(Dice * 97.31);
Side = Dice > 0.5 ? 1.0 : -1.0;
// A machine that stops: what has left goes on rising. One that starts: nothing is there yet.
float On = I.z < 0.5 ? 1.0 : 0.0;
if (I.w >= 0.0 && Old * Life > fmod(Time - I.w + Period, Period))
{
    On = 1.0 - On;
}
float Slow = Old * (1.35 - 0.35 * Old);
float Round = (Dice + Start) * 6.2831853;
float3 At = float3(cos(Round), sin(Round), 0.0) * Mouth * (0.4 + 0.6 * More);
At.z += Rise * Slow * (0.85 + 0.3 * More);
// It is slow to follow the wind, and wanders.
At.xy += Wind * Life * Old * Old * 0.55 + float2(sin(Turn * 5.0 + Round), cos(Turn * 4.0 + Round)) * Large * 0.22 * Old;
float Size = lerp(Small, Large, sqrt(Old)) * (0.85 + 0.3 * More) * Wide * On;
Fade = On * smoothstep(0.0, 0.07, Old) * pow(1.0 - Old, 1.3);
return At + (Right * Corner.x + Up * Corner.y) * Size;
