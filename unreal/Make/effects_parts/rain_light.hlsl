// Streaks and rings of water: they show the sky, and the sun when it stands behind them. A flake of snow is a soft
// white dot, brighter than water.
if (Flake > 0.5)
{
    Cover = saturate((1.0 - dot(Corner, Corner)) * 1.6) * saturate(Seen) * 0.85;
    return Sky * 0.75 + Sun * 0.20;
}
float Shape = Ring > 0.5 ? smoothstep(0.35, 0.8, length(Corner)) * smoothstep(1.0, 0.85, length(Corner))
    : (1.0 - Corner.x * Corner.x) * (1.0 - Corner.y * Corner.y);
Cover = saturate(Shape * Seen * (Ring > 0.5 ? 0.34 : 0.42));
return (Sky * 0.55 + Sun * 0.10) * 0.8;
