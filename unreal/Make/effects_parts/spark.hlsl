// Sparks of a blow or a grindstone: short streaks that fly, fall and cool. Where a corner is, in centimetres from
// where they are struck.
//
// Corner: x along the streak, y across. I.x and I.y count the blows: a whole number is one blow.
// Ahead: the way the eye looks. Fast: centimetres a second. Spread: seconds over which one blow throws them.
float Blow = I.x + I.y * Time;
float Dice = frac(sin(fmod(floor(Blow), 512.0) * 12.9898 + Own * 78.233) * 43758.5453);
float More = frac(Dice * 97.31), Third = frac(Dice * 31.77);
float Gone = frac(Blow) / max(I.y, 0.0001) - Own * Spread;
float Life = 0.28 + 0.45 * More;
float Old = saturate(Gone / Life);
Heat = Gone > 0.0 && Gone < Life && I.z < 0.5 && I.y > 0.0 ? 1.0 - Old : 0.0;
float Round = Dice * 6.2831853;
float3 Way = float3(cos(Round) * (0.45 + 0.55 * Third), sin(Round) * (0.45 + 0.55 * Third), 0.25 + 0.75 * More) * Fast;
// They are light, so the air holds them back.
float3 At = Way * Gone * (1.0 - 0.45 * Old) - float3(0.0, 0.0, 490.0 * Gone * Gone);
float3 Now = Way * (1.0 - 0.9 * Old) - float3(0.0, 0.0, 980.0 * Gone);
float3 Across = normalize(cross(Now, Ahead) + float3(0.0, 0.0, 0.001));
return Heat > 0.0 ? At + Now * (0.014 * Corner.x) + Across * (0.45 * Corner.y) : float3(0.0, 0.0, 0.0);
