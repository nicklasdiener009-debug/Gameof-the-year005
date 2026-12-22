// The colour of a flame from how hot it is. Heat: from fire.png. Rim, Core: its colours outside and inside.
if (Ember > 0.5)
{
    float Spot = saturate(1.4 - dot(Corner, Corner) * 1.4) * Shine;
    Cover = 0.0;
    return Core * Spot;
}
// Its edge is torn, its foot goes over into the coals.
float Hot = saturate(Heat * 1.25 - 0.06) * Shine;
Cover = Hot * 0.55 * Near;
return lerp(Rim, Core, Hot * Hot) * Hot * (0.55 + 0.45 * Hot) * Near;
