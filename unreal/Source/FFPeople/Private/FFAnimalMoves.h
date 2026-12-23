#pragma once
// How the animals in their yards move. Plain C++, so that it is tested without the engine (unreal/Make/test_people.py).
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
		double Walked;      // metres of this walk, for the legs
		double Head;        // 0 up, 1 down at the ground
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

		const auto Spot = [&](int64_t N, double& East, double& North)
		{
			const uint32_t Seed = uint32_t(N) * 2u + 1u;
			East = std::min(std::max(HomeEast + (Chance(Yard, Index, Seed) * 2.0 - 1.0) * Is.Roam, -In), In);
			North = std::min(std::max(HomeNorth + (Chance(Yard, Index, Seed + 1u) * 2.0 - 1.0) * Is.Roam, -In), In);
		};
		double PastE, PastN, FromE, FromN, ToE, ToN;
		Spot(Round - 1, PastE, PastN);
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
		const double Old = std::atan2(FromE - PastE, FromN - PastN);
		const double New = std::atan2(ToE - FromE, ToN - FromN);
		const double Turn = std::remainder(New - Old, 6.283185307179586);
		Now.Heading = Old + Turn * Smooth(0.0, 1.2, Into);
		Now.Gait = 6.0 * Part * (1.0 - Part) * Far / Lasts / Is.Speed;
		Now.Walked = Far * S;
		Now.Head = Smooth(Ahead + Lasts, Ahead + Lasts + 0.8, Into) * (1.0 - Smooth(Is.Period - 0.8, Is.Period, Into));
		return Now;
	}

	/// How the legs, the body and the neck are held. Angles in degrees, lengths in metres. Legs in the order left and
	/// right of the front, then of the back; a goose has only the first two.
	struct Limbs
	{
		double Swing[4];                // of the hip, forward
		double Lift[4];                 // of a foot that is on its way forward
		double Bob;                     // the body, down while the legs stand wide
		double Roll;                    // to the side: a goose waddles
		double NeckDown, NeckTurn;
	};

	/// `Hip` is how high the legs begin. A foot that stands stays where it is while the body goes over it.
	inline Limbs Move(Kind What, int Index, const Pose& Now, double Hip, double Time)
	{
		// The ground that one step covers: a leg swings 22 degrees to each side.
		const double Stride = 2.0 * Hip * 0.3746;
		const double Fade = std::min(Now.Gait * 5.0, 1.0);
		const double Down = What == Kind::Dog ? 25.0 : What == Kind::Goose ? 115.0 : 80.0;
		const double Own = Index * 2.1;
		Limbs Is{};
		for (int Leg = 0; Leg < 4; ++Leg)
		{
			// Across from each other together.
			const double Phase = std::fmod(Now.Walked / Stride + (Leg == 0 || Leg == 3 ? 0.0 : 1.0), 2.0);
			const bool bStands = Phase < 1.0;
			const double Along = bStands ? Stride / 2 - Phase * Stride : Stride * (Smooth(0.0, 1.0, Phase - 1.0) - 0.5);
			Is.Swing[Leg] = std::asin(Along / Hip) * 57.29577951308232 * Fade;
			Is.Lift[Leg] = bStands ? 0.0 : std::sin((Phase - 1.0) * 3.141592653589793) * Hip * 0.12 * Fade;
		}
		// A straight leg that stands at an angle reaches less far down.
		const double Wide = (std::fmod(Now.Walked / Stride, 1.0) - 0.5) * Stride;
		Is.Bob = -Hip * (1.0 - std::sqrt(1.0 - Wide * Wide / (Hip * Hip))) * Fade;
		const double Step = std::sin(Now.Walked / Stride * 3.141592653589793);
		Is.Roll = What == Kind::Goose ? 7.0 * Step * Fade : 0.0;
		// Breathing; a nod at every step; and grazing is never quite still.
		const double Nibble = What == Kind::Dog ? 0.0 : 5.0 * Now.Head * std::sin(Time * 5.0 + Own) * (0.5 + 0.5 * std::sin(Time * 0.7 + Own));
		Is.NeckDown = Down * Now.Head + Nibble + 1.5 * std::sin(Time * 1.7 + Own) + 4.0 * Step * Step * Fade;
		// A dog that stands looks about.
		Is.NeckTurn = What == Kind::Dog ? 40.0 * std::sin(Time * 0.6 + Own) * std::sin(Time * 0.23 + Own) * (1.0 - Fade) * (1.0 - Now.Head) : 0.0;
		return Is;
	}
}
