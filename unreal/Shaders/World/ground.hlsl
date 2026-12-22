//! in: float3 P, float3 N, float Far, Texture2D Kinds, Texture2D Regions, Texture2D Soft, Texture2D Blades, Texture2D Slabs; out: float3 Normal, float Rough, float Open
// The ground: broad calm strokes, each kind of soil in its own tones, the higher one
// pushing through where two meet.
float2 at = P.yx * 0.01;
float2 place = at * 0.5 + 2048.0;
float w[5];
tools.regions(Regions, RegionsSampler, at, w);

// Far off the strokes grow with the distance, so that they never turn into grain.
float reach = max(1.0, Far * 0.01 / 14.0);
float step_ = log2(reach);
float low = exp2(floor(step_)), between = frac(step_);
between = smoothstep(0.2, 0.8, between);
float2 bent = place + 0.9 * (float2(tools.noise(place * 0.9), tools.noise(place * 0.9 + 40.0)) - 0.5);
int2 p = int2(floor(bent));
float2 f = frac(bent);
float share[4] = {(1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y};

float3 colour = 0.0, near_ = 0.0;
float2 lean = 0.0;
float sum = 0.0, high = 0.0;
for (int i = 0; i < 4; i++) {
    int kind = int(tools.soil(Kinds, p + int2(i & 1, i >> 1)).x);
    float size = MARKS[kind].y;
    int brush = int(MARKS[kind].x);
    float2 u = at / size;
    float4 a, b;
    if (brush == 0) {
        a = Soft.SampleGrad(SoftSampler, u / low, ddx(at) / size / low, ddy(at) / size / low);
        b = Soft.SampleGrad(SoftSampler, u / low * 0.5 + 0.31, ddx(at) / size / low * 0.5, ddy(at) / size / low * 0.5);
    } else if (brush == 1) {
        a = Blades.SampleGrad(BladesSampler, u / low, ddx(at) / size / low, ddy(at) / size / low);
        b = Blades.SampleGrad(BladesSampler, u / low * 0.5 + 0.31, ddx(at) / size / low * 0.5, ddy(at) / size / low * 0.5);
    } else {
        a = Slabs.SampleGrad(SlabsSampler, u / low, ddx(at) / size / low, ddy(at) / size / low);
        b = Slabs.SampleGrad(SlabsSampler, u / low * 0.5 + 0.31, ddx(at) / size / low * 0.5, ddy(at) / size / low * 0.5);
    }
    float4 m = lerp(a, b, between);
    float3 dark = 0.0, light = 0.0;
    for (int r = 0; r < 5; r++) {
        dark += w[r] * DARK[r * 12 + kind];
        light += w[r] * LIGHT[r * 12 + kind];
    }
    float much = pow(share[i] * (0.35 + m.g), 3.0) + 1e-5;
    colour += much * lerp(dark, light, m.r);
    lean += much * (m.ba * 2.0 - 1.0);
    high += much * m.g;
    sum += much;
}
colour /= sum;
lean /= sum;
high /= sum;

// Roads lie on top, with a worn edge: two tracks, damp in places, a strip of grass between.
int2 q = int2(floor(place));
float2 g = frac(place);
float road = lerp(lerp(tools.soil(Kinds, q).y, tools.soil(Kinds, q + int2(1, 0)).y, g.x),
                  lerp(tools.soil(Kinds, q + int2(0, 1)).y, tools.soil(Kinds, q + int2(1, 1)).y, g.x), g.y);
road += 0.6 * (tools.noise(place * 1.3) - 0.5);
float way = smoothstep(2.9, 1.9, road + 0.8 * (high - 0.5));
if (way > 0.0) {
    float4 m = Soft.SampleGrad(SoftSampler, at / 3.4 / low, ddx(at) / 3.4 / low, ddy(at) / 3.4 / low);
    float3 dark = 0.0, light = 0.0;
    for (int r = 0; r < 5; r++) {
        dark += w[r] * DARK[r * 12 + 5];
        light += w[r] * LIGHT[r * 12 + 5];
    }
    float track = smoothstep(0.65, 0.2, abs(road - 1.05));
    way *= 1.0 - 0.8 * smoothstep(0.5, 0.1, road) * smoothstep(0.35, 0.7, tools.noise(place * 0.5));
    colour = lerp(colour, lerp(dark, light, m.r) * lerp(1.0, 0.72, track), way);
    lean = lerp(lean, m.ba * 2.0 - 1.0, way);
}
float strength = 0.55 / reach + 0.12;
float3 n = normalize(N + float3(lean.y, lean.x, 0.0) * strength);
Rough = 0.94;
Open = lerp(0.72, 1.0, high);

// Bare rock on what is too steep for soil, painted from the side in heavy slabs.
float steep = smoothstep(0.80, 0.66, N.z + 0.10 * (tools.noise(place * 0.45) - 0.5));
if (steep > 0.0) {
    float side = smoothstep(0.4, 0.6, abs(N.x) / (abs(N.x) + abs(N.y) + 1e-4));
    float large = 9.0 * low;
    float2 u = float2(at.y, -P.z * 0.01), v = float2(at.x, -P.z * 0.01);
    float4 a = Slabs.SampleGrad(SlabsSampler, u / large, ddx(u) / large, ddy(u) / large);
    float4 b = Slabs.SampleGrad(SlabsSampler, v / large, ddx(v) / large, ddy(v) / large);
    float4 m = lerp(a, b, side);
    float3 dark = 0.0, light = 0.0;
    for (int r = 0; r < 5; r++) {
        dark += w[r] * CLIFF_DARK[r];
        light += w[r] * CLIFF_LIGHT[r];
    }
    // Layers of older and younger stone, bent a little.
    float layer = tools.noise(float2(P.z * 0.0022 + 1.6 * tools.noise(place * 0.02), 3.0));
    float3 stone = lerp(dark, light, saturate(m.r * 0.75 + layer * 0.45 - 0.1));
    colour = lerp(colour, stone, steep);
    float2 push = (m.ba * 2.0 - 1.0) * (0.75 / reach + 0.25) * steep;
    n = normalize(n + float3(push.x * (1.0 - side), push.x * side, -push.y));
    Rough = lerp(Rough, 0.86, steep);
    Open = lerp(Open, lerp(0.6, 1.0, m.g), steep);
}

// Slow changes over the hills, as a painter would lay the first coat.
float slow = Soft.SampleLevel(SoftSampler, mul(float2x2(0.8, 0.6, -0.6, 0.8), at) / 410.0, 2).r * 0.6
           + Soft.SampleLevel(SoftSampler, at.yx / 73.0, 3).r * 0.4;
colour *= 0.74 + 0.52 * slow;
colour = lerp(colour, colour * float3(1.10, 1.02, 0.84), smoothstep(0.35, 0.65, slow));

// Snow, where the winter stopped: on what is flat, in drifts, never on the trodden way.
float cold = 0.0, tar = 0.0;
for (int r = 0; r < 5; r++) { cold += w[r] * SNOW[r]; tar += w[r] * TAR[r]; }
float drift = smoothstep(0.62, 0.86, N.z) * (1.0 - 0.75 * way);
float lies = smoothstep(0.35, 0.65, cold * drift * 1.25 + 0.55 * (slow - 0.5) + 0.25 * (0.5 - high));
colour = lerp(colour, lerp(float3(0.19, 0.24, 0.34), float3(0.52, 0.59, 0.68), saturate(0.35 + 0.5 * high + 0.3 * slow)), lies);
Rough = lerp(Rough, 0.6, lies);
n = normalize(lerp(n, N, lies * 0.7));

// Wet and dark along the water; black and shining where it is tar.
float deep = tools.soil(Kinds, q).z;
float wet = saturate(deep * 4.0) + tar * smoothstep(0.62, 0.45, slow) * smoothstep(0.90, 0.98, N.z) * (1.0 - way);
wet = saturate(wet);
colour *= lerp(1.0, 0.5, wet);
Rough = lerp(Rough, lerp(0.55, 0.22, tar), wet);
Normal = n;
return colour;
