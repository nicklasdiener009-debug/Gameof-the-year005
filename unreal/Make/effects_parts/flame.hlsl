// Flames and embers: where a corner of one is, in centimetres from the middle of the fire.
//
// Corner -1 to 1. Own: 0 to 1, another one for each. Ember: 1 for a small glowing speck, 0 for a flame.
// I, Time, Right, Up and Wind as in puff.hlsl. Wide, High: of a flame, in centimetres.
// Moment: 0 to 64, where in fire.png it is. Shine: how bright.
float Period = 4096.0;
float Start = frac(Own + I.x * 7.31);
float Since = I.w < 0.0 ? 100.0 : fmod(Time - I.w + Period, Period);
// Without work it sinks to a small flame above the coals, and never flares up at once.
float Awake = I.z < 0.5 ? smoothstep(0.0, 1.6, Since) : 1.0 - smoothstep(0.0, 2.5, Since);
float Size = 0.45 + 0.55 * Awake;
float Round = Start * 40.0;
float3 At = float3(sin(Round * 3.0), cos(Round * 5.0), 0.0) * Wide * 0.42;
Side = frac(Round * 3.7) > 0.5 ? 1.0 : -1.0;
if (Ember > 0.5)
{
    float Lives = floor(Period / (1.3 + 0.9 * frac(Round * 1.7)));
    float Turn = Start + Time * Lives / Period;
    float Old = frac(Turn);
    float Dice = frac(sin(fmod(floor(Turn), Lives) * 12.9898 + Round) * 43758.5453);
    At += float3(sin(Old * 7.0 + Dice * 40.0), cos(Old * 6.0 + Dice * 30.0), 0.0) * Wide * 0.35 * Old;
    At.xy += Wind * Old * Old * 0.5;
    At.z += High * (0.3 + 1.1 * Dice) * Old;
    Moment = 0.0;
    // Only some of them fly at a time.
    Shine = Awake * (1.0 - Old * Old) * (Dice > 0.45 ? 1.0 : 0.0);
    return At + (Right * Corner.x + Up * Corner.y) * (Dice > 0.45 ? 0.9 : 0.0) * Awake;
}
// 1448 runs of 64 moments fit into the clock: 2.8 seconds each.
Moment = frac(Start + Time * 1448.0 / Period) * 64.0;
Shine = 0.35 + 0.65 * Awake;
float Tall = High * Size * (0.8 + 0.4 * frac(Round * 2.3));
// It stands upright and leans with the wind, more at its tip.
float Rises = Corner.y * 0.5 + 0.5;
At.z += Tall * (Rises - 0.08);
At.xy += Wind * 0.10 * Rises * Rises;
return At + Right * (Corner.x * Wide * (0.55 + 0.45 * Size));
