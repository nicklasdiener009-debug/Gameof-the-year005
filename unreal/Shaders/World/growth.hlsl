//! in: float3 P, float3 N, float What, Texture2D Kinds, Texture2D Regions; out:
// How much of one plant grows here. What: 0 grass, 1 dry grass, 2 flowers, 3 fern, 4 reed,
// 5 bush, 6 pebble. Unreal asks this once for every point of the land.
float2 at = P.yx * 0.01;
float2 place = at * 0.5 + 2048.0;
float3 soil = tools.soil(Kinds, int2(round(place)));
int kind = int(soil.x);
float w[5];
tools.regions(Regions, RegionsSampler, at, w);
float patch_ = tools.noise(at * 0.045);
float lush = tools.noise(at * 0.021 + 9.0);
// Rows: the 12 kinds of ground. Columns: the 7 plants.
static const float MANY[84] = {
    0.95, 0.20, 0.06, 0.02, 0.00, 0.10, 0.03,
    0.16, 0.14, 0.00, 0.40, 0.00, 0.30, 0.05,
    0.35, 0.70, 0.02, 0.04, 0.00, 0.22, 0.12,
    0.05, 0.12, 0.00, 0.00, 0.00, 0.02, 0.55,
    0.02, 0.06, 0.00, 0.00, 0.02, 0.00, 0.30,
    0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.05,
    0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.35,
    0.35, 0.35, 0.00, 0.03, 0.55, 0.08, 0.03,
    0.70, 0.10, 0.70, 0.00, 0.00, 0.04, 0.02,
    0.08, 0.10, 0.02, 0.00, 0.00, 0.02, 0.50,
    0.04, 0.12, 0.00, 0.00, 0.00, 0.02, 0.55,
    0.00, 0.05, 0.00, 0.00, 0.00, 0.00, 0.10
};
int what = int(What + 0.5);
float many = MANY[kind * 7 + what];
if (what == 1) { many *= 0.4 + 1.2 * patch_; }
if (what == 0) { many *= 1.15 - 0.5 * patch_; }
if (what == 2) { many *= smoothstep(0.45, 0.75, lush); }
if (what == 5) { many *= 2.0 * smoothstep(0.40, 0.75, lush); }
float cold = 0.0;
for (int r = 0; r < 5; r++) { cold += w[r] * SNOW[r]; }
if (what != 6) {
    // Low beside the road, none in its tracks, none under water or on cliffs, little in snow.
    many *= smoothstep(1.8, 4.0, soil.y) * step(0.72, N.z) * (soil.z > (what == 4 ? 0.7 : 0.02) ? 0.0 : 1.0);
    many *= what == 1 ? 1.0 - 0.6 * cold : 1.0 - 0.95 * cold;
}
float2 north_east = P.xy * 0.01;
bool bare = all(north_east > BARE.xy) && all(north_east < BARE.zw);
bool mown = all(north_east > MOWN.xy) && all(north_east < MOWN.zw);
if (bare) { many = 0.0; }
if (mown && (what == 1 || what >= 3)) { many = 0.0; }
return saturate(many);
