// Light on a puff. Its picture says what it sends on from the right, the left and above; from there comes
// how it looks with the sun anywhere.
//
// Picture: the two moments mixed. ToSun and the axes of the eye in the world, Sun and Sky as light that arrives.
// Fire: light from below, near the mouth. Near: 0 to 1, less when the eye is almost inside. Cover: what it hides.
float Across = dot(ToSun, Right) * Side;
float High = dot(ToSun, Up);
float Behind = dot(ToSun, Ahead);
float Middle = (Picture.x + Picture.y + Picture.z) / 3.0;
float Lit = Across * Across * (Across > 0.0 ? Picture.x : Picture.y);
Lit += High * High * (High > 0.0 ? Picture.z : Middle * 0.7);
// With the sun in front of the eye only the thin parts shine, with it behind all of it does.
float Thin = 1.0 - Picture.w;
Lit += Behind * Behind * (Behind > 0.0 ? 0.25 + 1.3 * Thin * Thin : 0.35 + 0.8 * Middle);
Cover = saturate(Picture.w * Dense * Fade) * Near;
float3 Light = Sun * Lit * 0.36 + Sky * (0.45 + 0.75 * Picture.z) * 0.36;
return Tint * Light + Fire * (1.0 - Old) * (1.0 - Old) * (1.1 - Picture.z);
