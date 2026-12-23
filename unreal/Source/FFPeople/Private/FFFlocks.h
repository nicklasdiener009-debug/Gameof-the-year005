#pragma once
// The birds of the land: small ones that wheel over a wood, crows that sit in the grass until somebody comes, and geese
// that pass high above. Plain C++, so that it is tested without the engine (unreal/Make/test_people.py). Which birds
// live where comes out of the place alone. They are only to look at; nothing of them is kept or sent.
#include <algorithm>
#include <cmath>
#include <cstdint>

#include "FFAnimalMoves.h" // Chance and Smooth

namespace FFFlock
{
	enum class Kind { None, Small, Crows, Geese };

	/// The land is divided into squares of this side in metres, each with a flock or none.
	constexpr double Square = 160.0;
	constexpr int Most = 16;
	constexpr double Round = 6.283185307179586;

	/// `East` and `North` count squares.
	inline uint32_t Name(int32_t East, int32_t North) { return uint32_t(East) * 73856093u ^ uint32_t(North) * 19349663u; }

	inline Kind Of(int32_t East, int32_t North, bool bNight)
	{
		const double Pick = FFAnimal::Chance(Name(East, North), 1, 2);
		if (bNight)
		{
			return Kind::None;
		}
		return Pick < 0.30 ? Kind::Small : Pick < 0.58 ? Kind::Crows : Pick < 0.66 ? Kind::Geese : Kind::None;
	}

	inline int Count(Kind What, uint32_t Flock)
	{
		const double Many = FFAnimal::Chance(Flock, 3, 4);
		return What == Kind::Small ? 9 + int(Many * 7.0) : What == Kind::Crows ? 4 + int(Many * 4.0) : What == Kind::Geese ? 9 : 0;
	}

	/// Half of its wings from tip to tip, in metres.
	inline double Wide(Kind What) { return What == Kind::Small ? 0.13 : What == Kind::Crows ? 0.42 : 0.75; }

	struct Pose
	{
		double East, North; // metres from the middle of the square
		double Up;          // metres above the ground there; geese and small birds fly above the middle's
		double Heading;     // radians, clockwise from north
		double Climb;       // radians, nose up
		double Wing;        // radians, up from level; folded wings are down at the sides
		bool bFolded;
	};

	struct Spot { double East, North, Up; };

	inline Spot SmallAt(uint32_t Flock, int Index, double Time)
	{
		const auto Own = [&](uint32_t N) { return FFAnimal::Chance(Flock, uint32_t(Index), 10u + N); };
		const double Turns = FFAnimal::Chance(Flock, 5, 6) * Round;
		// The flock drifts about, and each circles in it.
		const double East = 45.0 * std::sin(Time * 0.071 + Turns), North = 45.0 * std::sin(Time * 0.053 + Turns * 1.7);
		const double Wide = 4.0 + 7.0 * Own(0), Angle = Time * (0.75 + 0.25 * Own(1)) + Own(2) * Round;
		return {East + Wide * std::sin(Angle), North + Wide * std::cos(Angle), 17.0 + 5.0 * std::sin(Time * 0.11 + Turns) + 5.0 * Own(3) + 1.2 * std::sin(Time * 0.9 + Own(4) * Round)};
	}

	/// Once in a while they come over, in a wedge. Metres along the way from the middle; outside of it nobody sees them.
	constexpr double GeeseSpeed = 15.0, GeeseFar = 700.0, GeeseEvery = 300.0;
	inline double GeeseAlong(uint32_t Flock, double Time)
	{
		return std::fmod(Time + GeeseEvery * FFAnimal::Chance(Flock, 7, 8), GeeseEvery) * GeeseSpeed - GeeseFar;
	}

	inline Spot GooseAt(uint32_t Flock, int Index, double Time)
	{
		const double Way = FFAnimal::Chance(Flock, 9, 9) * Round;
		const int Row = (Index + 1) / 2;
		const double Side = Index % 2 ? 1.0 : -1.0;
		const double Along = GeeseAlong(Flock, Time) - Row * 2.6 + 0.4 * std::sin(Time * 0.5 + Index), Aside = Side * Row * 2.0;
		return {Along * std::sin(Way) + Aside * std::cos(Way), Along * std::cos(Way) - Aside * std::sin(Way), 62.0 + 0.7 * std::sin(Time * 0.6 + Index * 1.3)};
	}

	/// A crow `Gone` seconds after somebody frightened it.
	inline Spot CrowAt(uint32_t Flock, int Index, double Time, double Gone, double AwayFrom)
	{
		const auto Own = [&](uint32_t N) { return FFAnimal::Chance(Flock, uint32_t(Index), 30u + N); };
		const double Angle = (Index + 0.6 * Own(0)) * 2.4, Wide = 1.2 + 1.1 * std::sqrt(double(Index)) + 0.8 * Own(1);
		// A hop now and then.
		const double Hops = Time * (0.12 + 0.1 * Own(2)) + Own(3) * 50.0, Hop = std::floor(Hops), Into = Hops - Hop;
		const auto Off = [&](double N, uint32_t C) { return 0.35 * (FFAnimal::Chance(uint32_t(int64_t(N)), uint32_t(Index), 40u + C) * 2.0 - 1.0); };
		const double S = FFAnimal::Smooth(0.0, 0.06, Into);
		Spot Is{Wide * std::sin(Angle) + Off(Hop - 1, 0) * (1 - S) + Off(Hop, 0) * S, Wide * std::cos(Angle) + Off(Hop - 1, 1) * (1 - S) + Off(Hop, 1) * S, 0.14 * 4.0 * S * (1.0 - S)};
		// Not all of them at once.
		const double T = std::max(Gone - 0.7 * Own(4), 0.0);
		const double Way = AwayFrom + 0.9 * (Own(5) - 0.5);
		const double Far = 11.0 * T * T / (T + 1.2);
		Is.East += Far * std::sin(Way + 0.04 * T);
		Is.North += Far * std::cos(Way + 0.04 * T);
		Is.Up += 26.0 * (1.0 - std::exp(-T * T / (4.0 + 2.6 * T)));
		return Is;
	}

	/// After so many seconds a frightened flock is out of sight.
	constexpr double Fled = 14.0;

	/// `Gone`: seconds since the crows were frightened, below 0 while they sit; `AwayFrom`: the way they fly, in radians.
	inline Pose At(Kind What, uint32_t Flock, int Index, double Time, double Gone = -1.0, double AwayFrom = 0.0)
	{
		const bool bSits = What == Kind::Crows && Gone < 0.7 * FFAnimal::Chance(Flock, uint32_t(Index), 34u);
		const auto Then = [&](double Later) -> Spot
		{
			return What == Kind::Small ? SmallAt(Flock, Index, Time + Later)
				: What == Kind::Geese  ? GooseAt(Flock, Index, Time + Later)
				                       : CrowAt(Flock, Index, Time + Later, Gone < 0 ? Gone : Gone + Later, AwayFrom);
		};
		const Spot Now = Then(0.0);
		Pose Is{Now.East, Now.North, Now.Up, 0.0, 0.0, 0.0, bSits};
		if (bSits)
		{
			Is.Heading = FFAnimal::Chance(Flock, uint32_t(Index), 35u) * Round + 0.6 * std::sin(Time * 0.3 + Index);
			// It pecks.
			Is.Climb = -0.5 * std::max(0.0, std::sin(Time * 0.8 + Index * 2.0)) * (0.6 + 0.4 * std::sin(Time * 9.0));
			return Is;
		}
		const Spot Next = Then(0.1);
		const double East = Next.East - Now.East, North = Next.North - Now.North;
		Is.Heading = std::atan2(East, North);
		Is.Climb = std::atan2(Next.Up - Now.Up, std::max(std::hypot(East, North), 0.05)) * 0.7;
		const double Beats = What == Kind::Small ? 9.0 : What == Kind::Crows ? 4.0 : 2.6;
		// Small birds and crows glide in between.
		const double Glide = What == Kind::Geese || Gone >= 0 ? 1.0 : FFAnimal::Smooth(-0.3, 0.2, std::sin(Time * 1.1 + Index * 1.9));
		Is.Wing = 0.12 + 0.75 * Glide * std::sin(Time * Beats * Round + Index);
		return Is;
	}
}
