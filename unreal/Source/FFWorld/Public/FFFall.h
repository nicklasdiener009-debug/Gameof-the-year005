#pragma once
#include <algorithm>
#include <cmath>

/// How a felled tree tips over and a broken rock bursts, by the seconds since. Plain numbers, tested without Unreal
/// (unreal/Tests/fall.cpp); FFFelled.h draws it.
namespace FFFall
{
	/// The crown meets the ground when the sound `tree_falls` has its thud.
	constexpr double Hit = 2.35;
	/// It lies there for a moment, then sinks in: its wood is in the bag of whoever felled it.
	constexpr double Lies = 7.0, Gone = 9.0;
	/// So long the bits of a rock lie about.
	constexpr double BitsLie = 4.5, BitsGone = 6.0;
	constexpr int Bits = 6;

	/// Degrees from upright, for a tree that comes to rest at `Rest`: slowly at first, then ever faster, and it springs
	/// up a little when it lands.
	inline double Tilt(double Seconds, double Rest)
	{
		if (Seconds <= 0.0)
		{
			return 0.0;
		}
		if (Seconds < Hit)
		{
			return Rest * std::pow(Seconds / Hit, 3.2);
		}
		const double Since = Seconds - Hit;
		return Rest - 3.0 * std::exp(-4.0 * Since) * std::abs(std::sin(9.0 * Since));
	}

	/// Where a tree rests whose ground rises by `Up` over `Ahead`: on the slope, not in it or above it.
	inline double RestOn(double Up, double Ahead)
	{
		return std::clamp(90.0 - std::atan2(Up, Ahead) * 57.29577951308232, 55.0, 125.0);
	}

	/// The share of its height that has gone into the ground.
	inline double Sunk(double Seconds, double From, double Until)
	{
		const double Part = std::clamp((Seconds - From) / (Until - From), 0.0, 1.0);
		return Part * Part * (3.0 - 2.0 * Part);
	}

	/// A bit of a rock: how far from the middle, to which side and how high, in sizes of the rock, and how far it has
	/// tumbled, in degrees.
	struct Bit
	{
		double Out, Side, Up, Turn, Size;
	};
	inline Bit BitAt(int Number, double Seconds)
	{
		const double Dice = std::fmod(Number * .618034 + .31, 1.0), More = std::fmod(Number * .414214 + .17, 1.0);
		// Up and down again in a bow, and then no further.
		const double Flight = .45 + .3 * More, Part = std::clamp(Seconds / Flight, 0.0, 1.0);
		return {(.18 + (.55 + .5 * Dice) * Part), (Number + .5 * More) * (360.0 / Bits), .35 * (1.0 - Part) + (.5 + .6 * More) * 4.0 * Part * (1.0 - Part) * .5,
			(90.0 + 160.0 * Dice) * Part * (2.0 - Part), .34 + .2 * More};
	}
}
