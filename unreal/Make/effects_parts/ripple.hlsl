// Rings on still water, from a swimmer or something that falls in: where a corner of one is, in centimetres from its
// middle. It lies flat a little above the water and grows, fast at first.
//
// Corner -1 to 1. I: how wide it gets to each side, how strong it is (0 to 1), any number of its own, and when it began
// (below 0: not there). Time: the clock that this moment belongs to. Lasts: seconds. Old: its age, 0 to 1.
float Period = 4096.0;
float Since = I.w < 0.0 ? 100.0 : fmod(Time - I.w + Period, Period);
Old = saturate(Since / Lasts);
float Wide = Since < Lasts ? I.x * (0.22 + 0.78 * sqrt(Old)) : 0.0;
Strong = I.y * (1.0 - Old) * smoothstep(0.0, 0.05, Old);
Own = I.z;
return float3(Corner.x * Wide, Corner.y * Wide, 3.0);
