// White-hot when struck, then orange, then gone. Corner as in spark.hlsl.
float Edge = saturate(1.0 - Corner.y * Corner.y) * saturate(1.0 - 0.6 * Corner.x * Corner.x);
return lerp(Rim, Core, Heat) * Edge * smoothstep(0.0, 0.35, Heat);
