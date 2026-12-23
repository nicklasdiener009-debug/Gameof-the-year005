#pragma once
// The people of the villages and the town: each walks a round of their own, stops, does something small and goes on.
// Plain C++, so that it is tested without the engine (unreal/Make/test_people.py). Out of the place, the number of the
// villager and the clock alone: everybody who watches sees the same, and nothing is kept or sent. They are only to
// look at; no rule of the game knows them. Where players have built across a round, the library gives the way round.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

#include "FFAnimalMoves.h" // Chance and Smooth

namespace FFVillage
{
	/// Metres east and north of the middle of the place.
	struct Point { double East, North; };

	struct Round
	{
		int Count;
		Point At[4];
	};

	/// Between the houses, the tower, the well, the stall and the cart of `world/places_blocks.py`.
	constexpr Round Village[] = {
		{4, {{-7.0, 4.0}, {-1.2, 4.5}, {-1.2, 0.5}, {-7.0, 1.0}}},
		{4, {{-7.0, -4.0}, {-1.5, -4.5}, {-1.5, -9.0}, {-7.0, -9.0}}},
		{4, {{5.0, -1.8}, {2.2, -2.8}, {2.8, -6.0}, {2.2, -2.8}}},
		{4, {{1.5, 5.0}, {6.0, 6.0}, {6.5, 0.8}, {2.0, 1.0}}},
		{3, {{-7.6, 9.0}, {-7.0, 5.2}, {-3.2, 6.5}}},
		{4, {{2.0, -8.0}, {8.0, -8.5}, {8.0, -10.8}, {2.0, -10.8}}},
	};
	constexpr Round Town[] = {
		{4, {{-10.0, 2.0}, {-4.0, 2.0}, {-4.0, -2.0}, {-10.0, -2.0}}},
		{4, {{4.0, 2.0}, {10.0, 2.0}, {10.0, -2.0}, {4.0, -2.0}}},
		{4, {{-5.0, 10.0}, {5.0, 10.0}, {5.0, 6.0}, {-5.0, 6.0}}},
		{4, {{-20.0, 2.0}, {-16.0, 2.0}, {-16.0, -10.0}, {-20.0, -10.0}}},
		{4, {{16.0, 2.0}, {20.0, 2.0}, {20.0, -10.0}, {16.0, -10.0}}},
		{3, {{-3.0, -12.5}, {-3.0, -7.5}, {-1.8, -10.0}}},
		{4, {{2.5, -13.0}, {8.0, -13.0}, {8.0, -15.5}, {2.5, -15.5}}},
		{4, {{-10.0, -16.0}, {-4.0, -20.5}, {4.0, -20.5}, {10.0, -16.0}}},
		{4, {{-18.0, 11.0}, {-10.0, 11.0}, {-10.0, 18.0}, {-18.0, 18.0}}},
		{4, {{10.0, 11.0}, {18.0, 11.0}, {18.0, 18.0}, {10.0, 18.0}}},
		{3, {{-6.0, 22.0}, {0.0, 25.0}, {6.0, 22.0}}},
		{3, {{-20.0, 6.0}, {-18.0, 10.0}, {-16.5, 4.0}}},
	};

	inline int Count(bool bTown) { return bTown ? int(sizeof(Town) / sizeof(Town[0])) : int(sizeof(Village) / sizeof(Village[0])); }

	/// What somebody does while standing, as the library counts it (`FF_IDLE` and so on).
	enum class Busy : uint32_t { Nothing = 0, Gathering = 5, Crafting = 6 };

	struct Pose
	{
		double East, North;
		double Heading; // radians, clockwise from north
		Busy What;
		double Since;   // the clock when that began
		bool bWalks;
		bool bGone = false; // no way there: not to be seen on this leg
	};

	/// Nothing built: straight there.
	struct Straight
	{
		std::vector<Point> operator()(const Point& From, const Point& To) const { return {From, To}; }
	};

	inline double Length(const std::vector<Point>& Path)
	{
		double All = 0;
		for (size_t I = 1; I < Path.size(); ++I)
		{
			All += std::hypot(Path[I].East - Path[I - 1].East, Path[I].North - Path[I - 1].North);
		}
		return All;
	}

	/// Where one is who has gone `Far` metres along the way.
	inline Point Along(const std::vector<Point>& Path, double Far)
	{
		for (size_t I = 1; I < Path.size(); ++I)
		{
			const Point &A = Path[I - 1], &B = Path[I];
			const double Long = std::hypot(B.East - A.East, B.North - A.North);
			if (Far < Long)
			{
				const double Part = std::max(Far, 0.0) / Long;
				return {A.East + (B.East - A.East) * Part, A.North + (B.North - A.North) * Part};
			}
			Far -= Long;
		}
		return Path.back();
	}

	/// The way one looks at that place on the way: from a little behind to a little ahead, so that corners are turned.
	inline double Facing(const std::vector<Point>& Path, double Far)
	{
		const double All = Length(Path);
		const Point A = Along(Path, std::min(Far - 0.3, All - 0.6)), B = Along(Path, std::max(Far + 0.3, 0.6));
		return std::atan2(B.East - A.East, B.North - A.North);
	}

	/// Seconds to get up to speed, and to turn to where one goes next.
	constexpr double Ramp = 0.5, Turns = 1.2;

	/// `Time` is the clock that everybody shares, in seconds; `Place` tells one village from the next.
	template <class Ways = Straight>
	inline Pose At(bool bTown, uint32_t Place, int Index, double Time, const Ways& Way = Ways())
	{
		const Round& Is = bTown ? Town[Index] : Village[Index];
		const uint32_t Who = uint32_t(Index);
		const double Speed = 0.9 + 0.4 * FFAnimal::Chance(Place, Who, 1);
		double Wait[4], Walk[4], Long[4], Period = 0;
		for (int I = 0; I < Is.Count; ++I)
		{
			const Point& A = Is.At[I];
			const Point& B = Is.At[(I + 1) % Is.Count];
			Long[I] = std::hypot(B.East - A.East, B.North - A.North);
			Wait[I] = 4.0 + 10.0 * FFAnimal::Chance(Place, Who, 10u + uint32_t(I));
			Walk[I] = Long[I] / Speed + Ramp;
			Period += Wait[I] + Walk[I];
		}
		double Into = std::fmod(Time + Period * FFAnimal::Chance(Place, Who, 2), Period);
		int Leg = 0;
		while (Leg < Is.Count - 1 && Into >= Wait[Leg] + Walk[Leg])
		{
			Into -= Wait[Leg] + Walk[Leg];
			++Leg;
		}
		const Point& From = Is.At[Leg];
		const std::vector<Point> Path = Way(From, Is.At[(Leg + 1) % Is.Count]);
		Pose Now{From.East, From.North, 0.0, Busy::Nothing, Time - Into, false};
		// Nobody runs: a way more than twice as long as the leg is not walked.
		if (Path.size() < 2 || Length(Path) > 2.0 * Long[Leg] + 2.0)
		{
			Now.bGone = true;
			return Now;
		}
		// Beside where it was, if somebody has built there.
		Now.East = Path[0].East;
		Now.North = Path[0].North;
		Now.Heading = Facing(Path, 0.0);
		if (Into < Wait[Leg])
		{
			// Still the way they came, then round to the way they go.
			const std::vector<Point> Last = Way(Is.At[(Leg + Is.Count - 1) % Is.Count], From);
			const double Came = Last.size() < 2 ? Now.Heading : Facing(Last, Length(Last));
			const double Turn = std::remainder(Now.Heading - Came, 6.283185307179586);
			Now.Heading = Came + Turn * FFAnimal::Smooth(Wait[Leg] - Turns, Wait[Leg], Into);
			const double Pick = FFAnimal::Chance(Place, Who, 20u + uint32_t(Leg));
			if (Into > 0.4 && Into < Wait[Leg] - Turns - 0.4)
			{
				Now.What = Pick < 0.4 ? Busy::Nothing : Pick < 0.7 ? Busy::Gathering : Busy::Crafting;
				Now.Since = Time - (Into - 0.4);
			}
			return Now;
		}
		const double T = Into - Wait[Leg], Lasts = Walk[Leg];
		const double Gone = T < Ramp ? Speed * T * T / (2 * Ramp)
			: T < Lasts - Ramp     ? Speed * (T - Ramp / 2)
			                       : Long[Leg] - Speed * (Lasts - T) * (Lasts - T) / (2 * Ramp);
		// A way round takes the same time, so that the rounds stay in step for everybody.
		const double Far = Gone / Long[Leg] * Length(Path);
		const Point Here = Along(Path, Far);
		Now.East = Here.East;
		Now.North = Here.North;
		Now.Heading = Facing(Path, Far);
		Now.Since = Time - T;
		Now.bWalks = true;
		return Now;
	}
}
