// The light on rings on the water: a few round waves behind each other, the outermost first. The side of a wave that
// looks up shows the sky, the other one the dark of the water. Where it began there is some foam for a moment.
float Away = length(Corner);
float Round = atan2(Corner.y, Corner.x);
// No water is so even that a ring is as if drawn with compasses.
float Bent = Away + 0.022 * sin(Round * 3.0 + Own * 40.0) + 0.012 * sin(Round * 7.0 + Own * 90.0 + Old * 4.0);
float Wave = sin((Bent - Old * 0.6) * 25.0);
float Edge = smoothstep(1.0, 0.86, Bent) * smoothstep(0.55 * Old, 0.25 + 0.55 * Old, Bent);
// Bubbles and broken water, in no pattern.
float2 At = Corner * 9.0 + float2(sin(Corner.y * 17.0 + Own * 60.0), sin(Corner.x * 19.0 + Own * 80.0)) * 0.9;
At += float2(sin(At.y * 2.3 + Own * 30.0), sin(At.x * 2.9 + Own * 10.0)) * 0.7;
float Torn = sin(At.x * 1.7 + At.y * 0.6) * sin(At.y * 2.1 - At.x * 0.9) + 0.5 * sin(At.x * 4.3) * sin(At.y * 3.7);
float Foam = smoothstep(0.1, 1.0, Torn + 0.35 - Old * 2.0) * smoothstep(0.60, 0.10, Away) * saturate(1.0 - Old * 2.0);
Cover = saturate((Wave * Wave * Edge * 0.27 + Foam * 0.42) * Strong);
float3 Water = Wave > 0.0 ? Sky * 0.55 + Sun * 0.10 : Sky * 0.07;
return lerp(Water, Sky * 0.60 + Sun * 0.22, saturate(Foam * 2.0)) * 0.8;
