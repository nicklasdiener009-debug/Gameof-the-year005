#pragma once
// How a place with ore looks: stained ground, and flat ledges of rock with the ore in their cracks.
// Nobody bumps into them and a mine stands on them, so nothing is higher than a knee. Plain C++, see FFCover.h.
#include <cmath>
#include <cstdint>
#include <cstring>

namespace FFOre
{
	/// How an ore looks: its colour as light adds up, and how much it stains the ground, 0 to 1.
	struct Look
	{
		const char* Name;
		float Colour[3], Stain;
	};
	constexpr Look Looks[] = {
		{"iron_ore_vein", {.200f, .052f, .018f}, .95f},
		{"copper_ore_vein", {.060f, .330f, .190f}, .60f},
		{"tin_ore_vein", {.300f, .315f, .345f}, .35f},
		{"lead_ore_vein", {.090f, .098f, .135f}, .40f},
		{"gold_ore_vein", {.680f, .390f, .060f}, .35f},
		{"coal_vein", {.012f, .012f, .014f}, .90f},
		{"limestone_vein", {.560f, .500f, .350f}, .60f},
		{"marble_vein", {.720f, .690f, .680f}, .50f},
		{"clay_vein", {.400f, .150f, .066f}, .90f},
		{"sand_vein", {.580f, .420f, .190f}, .95f},
		{"brimstone_vein", {.640f, .520f, .035f}, .70f},
		{"cinnabar_vein", {.420f, .030f, .022f}, .55f},
		{"amber_vein", {.640f, .230f, .020f}, .30f},
		{"rock_salt_vein", {.700f, .520f, .500f}, .55f},
		{"rough_garnet_vein", {.190f, .010f, .028f}, .35f},
		{"sky_iron_vein", {.070f, .180f, .460f}, .40f},
		{"calamine_vein", {.480f, .390f, .290f}, .45f},
	};
	/// Nothing for what is no ore: fields, pastures and springs.
	inline const Look* LookOf(const char* Name)
	{
		for (const Look& One : Looks)
			if (!std::strcmp(One.Name, Name)) return &One;
		return nullptr;
	}

	/// Metres from its middle to where the ground no longer shows it.
	constexpr float Reach = 13;

	/// An ore place, in metres from the tile's south-west corner.
	struct Lode
	{
		float North, East, Colour[3], Stain;
	};

	/// How much of the ground at so many metres from the middle belongs to the ore; Rough is any noise from 0 to 1.
	inline float Much(float Far, float Rough)
	{
		const float T = std::fmin(1.f, std::fmax(0.f, (Reach - Far - Rough * 5) / 4.5f));
		return T * T * (3 - 2 * T);
	}

	/// One ledge: metres from the middle, degrees, size, and any number that picks a shape.
	struct Ledge
	{
		float North, East, Yaw, Size;
		uint32_t Pick;
	};
	/// A rich place has more of them.
	inline int LedgesOf(uint32_t Purity) { return 7 + int(Purity / 50) * 3; }
	inline Ledge LedgeAt(int Index, uint32_t Place)
	{
		const uint32_t Any = (Place * 2654435761u) ^ (uint32_t(Index + 1) * 0x45d9f3bu);
		const auto Part = [Any](int Shift) { return float((Any >> Shift) & 255) / 255.f; };
		// A sunflower's spacing: even, but in no rows. The largest are in the middle.
		const float Turn = float(Index) * 2.399963f + float(Place % 63) * .1f, Far = 1.75f * std::sqrt(float(Index) + .2f) + .5f * Part(3);
		return {Far * std::cos(Turn), Far * std::sin(Turn), 360 * Part(9), 1.8f / (1 + .11f * float(Index)) * (.75f + .5f * Part(16)), Any >> 5};
	}
}
