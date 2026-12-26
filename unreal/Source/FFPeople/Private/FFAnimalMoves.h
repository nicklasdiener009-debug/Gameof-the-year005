#pragma once
// Where the animals in their yards are; how they walk there is FFBeast's. Plain C++, so that it is tested without the engine (unreal/Make/test_people.py).
// Out of the yard, the number of the animal and the time alone: everybody who watches sees the same, and nothing is
// kept or sent. They are only to look at; no rule of the game knows them.
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace FFAnimal
{
	enum class Kind { Sheep, Goose, Dog };

	struct Habit
	{
		int Count;
		double Period; // seconds from one walk to the next
		double Roam;   // metres it goes from its own spot, east and north
		double Speed;  // metres a second at the fastest
		double Wall;   // metres it keeps from the edge of the yard
	};

	inline Habit Of(Kind What)
	{
		switch (What)
		{
		case Kind::Sheep: return {5, 16.0, 1.8, 0.6, 1.3};
		case Kind::Goose: return {4, 9.0, 0.8, 0.5, 0.95};
		default: return {2, 8.0, 1.5, 1.2, 1.1};
		}
	}

	struct Pose
	{
		double East, North; // metres from the middle of the yard
		double Heading;     // radians, clockwise from north
		double Gait;        // 0 stands, 1 at its fastest
		double Head;        // 0 up, 1 down at the ground
		double Rest;        // 0 on its feet, 1 lies down, 0.5 a dog that sits
	};

	/// 0 to 1 out of three numbers, the same on every machine.
	inline double Chance(uint32_t A, uint32_t B, uint32_t C)
	{
		uint32_t H = A * 0x9e3779b1u ^ (B * 0x85ebca6bu) ^ (C * 0xc2b2ae35u);
		H = (H ^ (H >> 16)) * 0x7feb352du;
		H = (H ^ (H >> 15)) * 0x846ca68bu;
		return (H ^ (H >> 16)) / 4294967296.0;
	}

	inline double Smooth(double From, double To, double V)
	{
		const double S = std::min(std::max((V - From) / (To - From), 0.0), 1.0);
		return S * S * (3.0 - 2.0 * S);
	}

	/// Somebody whose way changed because something was built across it is put on the new one at once. They are shown on their
	/// way over there instead, no faster than `Most` metres a second more than they go anyway.
	struct Aside
	{
		double East = 0, North = 0; // from where they are to where they are shown
		double WasEast = 0, WasNorth = 0;
		bool bKnown = false;

		void Step(double ToEast, double ToNorth, double Most, double Seconds)
		{
			const double AwayE = ToEast - WasEast, AwayN = ToNorth - WasNorth, Far = std::hypot(AwayE, AwayN);
			// Farther than a way round is: another place, and nobody walks there.
			if (!bKnown || Far > 12.0 || Seconds > 0.5) { East = North = 0; }
			else if (Far > Most * Seconds)
			{
				const double Over = 1.0 - Most * Seconds / Far;
				East -= AwayE * Over;
				North -= AwayN * Over;
			}
			bKnown = true;
			WasEast = ToEast;
			WasNorth = ToNorth;
			const double Off = std::hypot(East, North);
			if (Off > 12.0 || Off < 0.005) { East = North = 0; return; }
			const double Less = std::max(1.0 - std::min(Most * 0.4 * Seconds, Off * (1.0 - std::exp(-3.0 * Seconds)) + 0.002) / Off, 0.0);
			East *= Less;
			North *= Less;
		}
	};

	/// `Half` is half the side of the square yard, `Time` the clock that everybody shares, in seconds.
	inline Pose At(Kind What, uint32_t Yard, int Index, double Half, double Time)
	{
		const Habit Is = Of(What);
		const double In = std::max(Half - Is.Wall, 0.1);
		const int Columns = int(std::ceil(std::sqrt(double(Is.Count))));
		const int Rows = (Is.Count + Columns - 1) / Columns;
		const double HomeEast = ((Index % Columns + 0.5) / Columns * 2.0 - 1.0) * In;
		const double HomeNorth = ((Index / Columns + 0.5) / Rows * 2.0 - 1.0) * In;
		// Not all of them start to walk at once.
		const double Clock = Time / Is.Period + Chance(Yard, Index, 0);
		const int64_t Round = int64_t(std::floor(Clock));
		const double Into = (Clock - Round) * Is.Period;

		// Now and then one stays where it is for some rounds and lies down.
		constexpr int64_t Long = 6;
		const auto Begins = [&](int64_t N)
		{
			const int64_t Shift = Index * 2, Block = (N + Shift) / Long;
			return Chance(Yard ^ 0x5bd1u, uint32_t(Index), uint32_t(Block)) < 0.4 ? Block * Long - Shift : N;
		};
		const auto Spot = [&](int64_t N, double& East, double& North)
		{
			N = Begins(N);
			const uint32_t Seed = uint32_t(N) * 2u + 1u;
			East = std::min(std::max(HomeEast + (Chance(Yard, Index, Seed) * 2.0 - 1.0) * Is.Roam, -In), In);
			North = std::min(std::max(HomeNorth + (Chance(Yard, Index, Seed + 1u) * 2.0 - 1.0) * Is.Roam, -In), In);
		};
		// The way it went in a round, or the last time that it went at all.
		const auto Looks = [&](int64_t N)
		{
			double E0, N0, E1, N1;
			for (int64_t Back = N;; --Back)
			{
				Spot(Back, E0, N0);
				Spot(Back + 1, E1, N1);
				if (std::hypot(E1 - E0, N1 - N0) > 1e-6 || Back <= N - Long) { return std::atan2(E1 - E0, N1 - N0); }
			}
		};
		double FromE, FromN, ToE, ToN;
		Spot(Round, FromE, FromN);
		Spot(Round + 1, ToE, ToN);

		const double Far = std::hypot(ToE - FromE, ToN - FromN);
		// Eased in and out, so the middle of the walk is 1.5 times its average.
		const double Lasts = std::max(1.5 * Far / Is.Speed, 0.5);
		// It turns round first, and walks then.
		constexpr double Ahead = 1.0;
		const double Gone = std::max(Into - Ahead, 0.0);
		const double S = Smooth(0.0, Lasts, Gone);
		const double Part = std::min(Gone / Lasts, 1.0);

		Pose Now;
		Now.East = FromE + (ToE - FromE) * S;
		Now.North = FromN + (ToN - FromN) * S;
		const double Old = Looks(Round - 1), New = Looks(Round);
		const double Turn = std::remainder(New - Old, 6.283185307179586);
		Now.Heading = Old + Turn * Smooth(0.0, 1.2, Into);
		Now.Gait = 6.0 * Part * (1.0 - Part) * Far / Lasts / Is.Speed;
		Now.Head = Smooth(Ahead + Lasts, Ahead + Lasts + 0.8, Into) * (1.0 - Smooth(Is.Period - 0.8, Is.Period, Into));
		Now.Rest = 0;
		if (const int64_t First = Begins(Round); Begins(Round + 1) == First || Begins(Round - 1) == First)
		{
			// It is up again before it goes on.
			const double Since = (Clock - First) * Is.Period, Left = (Long - 1) * Is.Period - Since;
			const bool bDog = What == Kind::Dog, bSits = bDog && (Since < 6.0 || Chance(Yard, uint32_t(Index), uint32_t(First) ^ 0x77u) < 0.35);
			Now.Rest = Since < 1.5 || Left < 3.5 ? 0.0 : bSits ? 0.5 : 1.0;
			// A dog that lies puts its head down.
			Now.Head = bDog && !bSits ? 0.75 * Smooth(11.0, 12.5, Since) * Smooth(5.0, 6.5, Left) : 0.0;
		}
		else if (What == Kind::Dog) { Now.Head = 0.0; }
		return Now;
	}
}
