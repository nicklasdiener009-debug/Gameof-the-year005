#pragma once
// The people of the villages and the town: each walks a round of their own, stops, does something small and goes on.
// In the evening they stand together in the middle and talk, at night they are in their houses, and one keeps watch.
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
	constexpr Round VillageRounds[] = {
		{4, {{-7.0, 4.0}, {-1.2, 4.5}, {-1.2, 0.5}, {-7.0, 1.0}}},
		{4, {{-7.0, -4.0}, {-1.5, -4.5}, {-1.5, -9.0}, {-7.0, -9.0}}},
		{4, {{5.0, -1.8}, {2.2, -2.8}, {2.8, -6.0}, {2.2, -2.8}}},
		{4, {{1.5, 5.0}, {6.0, 6.0}, {6.5, 0.8}, {2.0, 1.0}}},
		{3, {{-7.6, 9.0}, {-7.0, 5.2}, {-3.2, 6.5}}},
		{4, {{-11.4, 2.8}, {-9.5, 2.5}, {-9.5, -6.0}, {-9.5, 2.2}}},
		{3, {{3.4, 12.5}, {7.0, 13.0}, {4.0, 8.5}}},
		{4, {{2.0, -8.0}, {8.0, -8.5}, {8.0, -10.8}, {2.0, -10.8}}},
	};
	constexpr Round TownRounds[] = {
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
		{3, {{-14.0, 24.0}, {-6.0, 20.0}, {-14.0, 12.0}}},
		{3, {{8.0, -20.5}, {18.0, -20.0}, {18.0, -14.0}}},
		{3, {{-8.0, -20.5}, {-18.0, -20.0}, {-18.0, -14.0}}},
		{3, {{14.0, 24.0}, {6.0, 21.5}, {12.0, 22.0}}},
		{3, {{-20.0, 6.0}, {-18.0, 10.0}, {-16.5, 4.0}}},
	};

	/// Round the outside of a farmstead of `world/small_places.py`, whichever way it was turned.
	constexpr Round FarmRounds[] = {
		{4, {{-14.5, -14.5}, {14.5, -14.5}, {14.5, 14.5}, {-14.5, 14.5}}},
	};

	/// As `FfSettlement::town` counts.
	enum class Kinds : uint32_t { Village = 0, Town = 1, Farm = 2 };

	inline int Count(Kinds Is) { return Is == Kinds::Town ? int(sizeof(TownRounds) / sizeof(Round)) : Is == Kinds::Farm ? 1 : int(sizeof(VillageRounds) / sizeof(Round)); }

	inline const Round& RoundOf(Kinds Is, int Index) { return Is == Kinds::Town ? TownRounds[Index] : Is == Kinds::Farm ? FarmRounds[0] : VillageRounds[Index]; }

	/// The end of the day: from the first stop of the round to the talk (the one with the number `Talk`), and on through
	/// a door. In the morning they come back the same way. The last of each place has none and keeps watch.
	struct Evening
	{
		int Count, Talk;
		Point At[5];
	};
	constexpr Evening VillageEvenings[] = {
		{4, 1, {{-7, 4}, {-1.56, 1.25}, {-8, 9}, {-9.3, 9}}},
		{5, 2, {{-7, -4}, {-5, 0}, {-1.95, -0.45}, {-2, -4}, {-11.8, -4}}},
		{4, 1, {{5, -1.8}, {1.95, -0.45}, {3, -6}, {10.3, -5}}},
		{4, 1, {{1.5, 5}, {0, 2}, {9, 10}, {9.8, 10}}},
		{4, 1, {{-7.6, 9}, {1.56, 1.25}, {-6, 8}, {-9.3, 9}}},
		{5, 2, {{-11.4, 2.8}, {-3, 0}, {-0.87, -1.8}, {-3, -4}, {-11.8, -4}}},
		{5, 2, {{3.4, 12.5}, {3, 9}, {0.87, -1.8}, {7, 9}, {9.8, 10}}},
	};
	constexpr Evening TownEvenings[] = {
		{3, 1, {{-10, 2}, {-2.76, 0.9}, {-23.9, 2}}},
		{3, 1, {{4, 2}, {2.76, 0.9}, {23.9, 2}}},
		{4, 1, {{-5, 10}, {-1.18, 2.65}, {-17, 17}, {-20.4, 18}}},
		{3, 1, {{-20, 2}, {-2.88, -0.3}, {-23.9, 2}}},
		{3, 1, {{16, 2}, {2.88, -0.3}, {23.9, 2}}},
		{5, 2, {{-3, -12.5}, {-2, -4}, {-0.6, -2.84}, {-10, -11}, {-13, -23.9}}},
		{5, 2, {{2.5, -13}, {2, -4}, {0.6, -2.84}, {8, -9}, {13, -23.9}}},
		{5, 2, {{-10, -16}, {-8, -9}, {-1.7, -2.35}, {-10, -11}, {-13, -23.9}}},
		{4, 1, {{-18, 11}, {-2.16, 1.94}, {-12, 15}, {-20.4, 18}}},
		{5, 2, {{10, 11}, {7, 8}, {2.16, 1.94}, {12, 15}, {20.4, 18}}},
		{5, 2, {{-6, 22}, {-4, 12}, {0, 2.9}, {-11, 24}, {-12, 28.4}}},
		{4, 1, {{-14, 24}, {1.18, 2.65}, {-11, 24}, {-12, 28.4}}},
		{5, 2, {{8, -20.5}, {4, -10}, {1.7, -2.35}, {8, -9}, {13, -23.9}}},
		{5, 2, {{-8, -20.5}, {-4, -10}, {-2.51, -1.45}, {-10, -12}, {-13, -23.9}}},
		{3, 1, {{14, 24}, {2.51, -1.45}, {12, 28.4}}},
	};
	/// In the evening one speaks for some breaths, then another: 2 for who speaks now, 1 for who listens.
	inline int Talks(uint32_t Place, int Count, int Who, double Time)
	{
		const double Turn = std::floor(Time / 4.3);
		return int(FFAnimal::Chance(Place, uint32_t(int64_t(Turn)), 50) * Count) == Who ? 2 : 1;
	}

	/// Not for the last of a place.
	inline const Evening& EveningOf(Kinds Is, int Index) { return Is == Kinds::Town ? TownEvenings[Index] : VillageEvenings[Index]; }
	static_assert(sizeof(VillageEvenings) / sizeof(Evening) + 1 == sizeof(VillageRounds) / sizeof(Round));
	static_assert(sizeof(TownEvenings) / sizeof(Evening) + 1 == sizeof(TownRounds) / sizeof(Round));

	/// Seconds from one dawn to the next, and to dusk (crates/weather/src/day.rs).
	constexpr double DayLong = 2880.0, Dusk = 2160.0;
	/// Seconds since dawn, by the hour that the sky shows. The hours of the night pass faster.
	inline double SinceDawn(double Hour)
	{
		const double Into = std::fmod(Hour - 5.0 + 24.0, 24.0);
		return Into < 16.0 ? Into / 16.0 * Dusk : Dusk + (Into - 16.0) / 8.0 * (DayLong - Dusk);
	}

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
		bool bTalks = false; // stands with the others in the evening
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

	/// What they wear over their shirts, in the order of the models that AFFPeople loads.
	enum class Folk : int { Hat, Straw, Headcloth, Coif, Hood, Cape, Shawl, Kirtle, Basket, Bundle, Hair, Bun, Beard, LongBeard, Tunic, /* only players */ Cropped, Bob, Braid, Moustache, WorkCap, Many };
	enum class Face : int { Man, Woman, Old, Many };
	/// Dyes of wool and linen; after them come the colours of hair.
	constexpr int Dyes = 8, Hairs = 5;
	struct Clothes
	{
		int Head, Back, Hips; // a `Folk`; the back may have nothing, -1
		int Chin;             // a beard, or -1
		Face Looks;           // whose head and body
		int Dye[4];           // of each of them
		double Tall, Wide;    // against the worker
		uint32_t Skin;        // as in `FfBody.look`
	};

	inline Clothes ClothesOf(uint32_t Place, uint32_t Who)
	{
		constexpr int Heads[] = {int(Folk::Hat), int(Folk::Headcloth), int(Folk::Hair), int(Folk::Hood), int(Folk::Bun), int(Folk::Straw), int(Folk::Coif), int(Folk::Hair)};
		constexpr int Backs[] = {-1, int(Folk::Cape), int(Folk::Basket), int(Folk::Shawl), int(Folk::Bundle)};
		Clothes Is;
		// Eight and five have no common part, so nobody of one place is like another before the forty-first.
		Is.Head = Heads[(Place + Who) % 8];
		Is.Back = Backs[(Place * 3 + Who) % 5];
		if (Is.Head == int(Folk::Hood) && Is.Back != int(Folk::Bundle)) { Is.Back = -1; }
		const bool bWoman = Is.Head == int(Folk::Headcloth) || Is.Head == int(Folk::Coif) || Is.Head == int(Folk::Bun) || (Is.Head == int(Folk::Hood) && Who % 2);
		Is.Hips = int(bWoman ? Folk::Kirtle : Folk::Tunic);
		constexpr int Chins[] = {int(Folk::Beard), -1, int(Folk::LongBeard)};
		Is.Chin = bWoman ? -1 : Chins[(Place + Who + Who / 3) % 3];
		// The long beard is made for the old man; hats have the hair of a young one.
		const bool bHair = Is.Head == int(Folk::Hair), bHat = Is.Head == int(Folk::Hat) || Is.Head == int(Folk::Straw);
		Is.Chin = Is.Chin == int(Folk::LongBeard) && bHat ? int(Folk::Beard) : Is.Chin;
		Is.Looks = bWoman ? Face::Woman : Is.Chin == int(Folk::LongBeard) ? Face::Old : Face::Man;
		// Only the old are grey, and hair and beard are of one colour.
		constexpr int Grey = Hairs - 1;
		const int Hair = Dyes + (Is.Looks == Face::Old ? Grey : bHat ? 0 : int((Place + Who / 3) % Grey));
		Is.Dye[0] = bHair || Is.Head == int(Folk::Bun) ? Hair : int((Place + Who + Who / 8 * 3) % Dyes);
		Is.Dye[1] = int((Place + Who * 3 + 2) % Dyes);
		Is.Dye[2] = int((Place * 5 + Who * 5 + 5) % Dyes);
		Is.Dye[3] = Hair;
		Is.Tall = (bWoman ? 0.91 : 0.95) + 0.09 * FFAnimal::Chance(Place, Who, 40);
		Is.Wide = (bWoman ? 0.93 : 0.95) + 0.10 * FFAnimal::Chance(Place, Who, 41);
		constexpr uint32_t Skins[] = {0, 1, 0, 2, 0, 0, 3};
		Is.Skin = Skins[(Place * 2 + Who) % 7];
		return Is;
	}

	inline double SpeedOf(uint32_t Place, uint32_t Who) { return 0.9 + 0.4 * FFAnimal::Chance(Place, Who, 1); }

	/// The round of the day. `Time` is the clock that everybody shares, in seconds; `Place` tells one village from the
	/// next. `Next`, if asked for, gets the seconds until the round begins anew at its first stop.
	template <class Ways = Straight>
	inline Pose ByDay(Kinds Kind, uint32_t Place, int Index, double Time, const Ways& Way = Ways(), double* Next = nullptr)
	{
		const Round& Is = RoundOf(Kind, Index);
		const uint32_t Who = uint32_t(Index);
		const double Speed = SpeedOf(Place, Who);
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
		if (Next)
		{
			*Next = Period - Into;
			return {};
		}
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
		if (Path.size() < 2 || Length(Path) > 2.0 * Long[Leg] + 1.0)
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

	/// From stop `From` to stop `To` of an evening, round what was built. Empty: no way.
	template <class Ways>
	inline std::vector<Point> Through(const Evening& Is, int From, int To, const Ways& Way)
	{
		std::vector<Point> All;
		const int Step = From < To ? 1 : -1;
		for (int I = From; I != To; I += Step)
		{
			const std::vector<Point> Part = Way(Is.At[I], Is.At[I + Step]);
			if (Part.size() < 2)
			{
				return {};
			}
			All.insert(All.end(), Part.begin() + (All.empty() ? 0 : 1), Part.end());
		}
		return All;
	}

	/// The way one looks there on a way with sharp corners: round each corner over some steps, never at once.
	inline double Bending(const std::vector<Point>& Path, double Far)
	{
		const auto Of = [&Path](size_t I) { return std::atan2(Path[I].East - Path[I - 1].East, Path[I].North - Path[I - 1].North); };
		const auto Long = [&Path](size_t I) { return std::hypot(Path[I].East - Path[I - 1].East, Path[I].North - Path[I - 1].North); };
		double Before = 0;
		for (size_t I = 1; I < Path.size(); ++I)
		{
			const double Mine = Long(I);
			if (Far <= Before + Mine || I + 1 == Path.size())
			{
				const double Into = Far - Before, Left = Mine - Into;
				const bool bLast = I + 1 == Path.size() || (Into < Left && I > 1);
				const size_t Corner = bLast ? I - 1 : I; // between this piece and the next
				if (Corner < 1 || Corner + 1 >= Path.size())
				{
					return Of(I);
				}
				const double Wide = std::min({0.8, Long(Corner) / 2, Long(Corner + 1) / 2});
				const double From = Of(Corner), Past = bLast ? Into : -Left;
				return From + std::remainder(Of(Corner + 1) - From, 6.283185307179586) * FFAnimal::Smooth(-Wide, Wide, Past);
			}
			Before += Mine;
		}
		return 0.0;
	}

	/// How somebody does on a walk that takes `Lasts` seconds, `T` seconds after it began: turning from `Came` first and
	/// to `Then` last.
	inline Pose OnTheWay(const std::vector<Point>& Path, double T, double Lasts, double Speed, double Came, double Then, double Time)
	{
		const double Long = Length(Path);
		const double Gone = T < Ramp ? Speed * T * T / (2 * Ramp)
			: T < Lasts - Ramp     ? Speed * (T - Ramp / 2)
			                       : Long - Speed * (Lasts - T) * (Lasts - T) / (2 * Ramp);
		const Point Here = Along(Path, Gone);
		double Heading = Bending(Path, Gone);
		Heading = Came + std::remainder(Heading - Came, 6.283185307179586) * FFAnimal::Smooth(0.0, Turns, T);
		Heading += std::remainder(Then - Heading, 6.283185307179586) * FFAnimal::Smooth(Lasts - Turns, Lasts, T);
		return {Here.East, Here.North, Heading, Busy::Nothing, Time - T, true};
	}

	/// Where somebody is, `Since` seconds after dawn. Below 0: nobody knows the hour, and it is day.
	template <class Ways = Straight>
	inline Pose At(Kinds Kind, uint32_t Place, int Index, double Time, double Since, const Ways& Way = Ways())
	{
		if (Since < 0 || Index >= Count(Kind) - 1)
		{
			return ByDay(Kind, Place, Index, Time, Way);
		}
		const Evening& Is = EveningOf(Kind, Index);
		const uint32_t Who = uint32_t(Index);
		const double Speed = SpeedOf(Place, Who);
		const double Dawn = std::round(Time - Since);
		// They leave and join their round where it begins, so nobody jumps.
		const auto Begins = [&](double After)
		{
			double Next = 0;
			ByDay(Kind, Place, Index, After, Straight(), &Next);
			return After + Next;
		};
		const auto Lasts = [&](const std::vector<Point>& Path) { return Length(Path) / Speed + Ramp; };
		const auto RoundAt = [&](double When) { return ByDay(Kind, Place, Index, When, Way).Heading; };
		Pose Inside{Is.At[Is.Count - 1].East, Is.At[Is.Count - 1].North, 0.0, Busy::Nothing, Time, false, true};

		const double Joins = Begins(Dawn + 90.0 + 120.0 * FFAnimal::Chance(Place, Who, 40));
		const double Leaves = Begins(Dawn + Dusk - 330.0 + 120.0 * FFAnimal::Chance(Place, Who, 41));
		if (Time >= Joins && Time < Leaves)
		{
			return ByDay(Kind, Place, Index, Time, Way);
		}
		if (Time < Joins)
		{
			const std::vector<Point> Out = Through(Is, Is.Count - 1, 0, Way);
			if (Out.empty() || Time < Joins - Lasts(Out))
			{
				return Inside;
			}
			const double T = Time - Joins + Lasts(Out);
			return OnTheWay(Out, T, Lasts(Out), Speed, Bending(Out, 0.0), RoundAt(Joins + 0.01), Time);
		}
		const std::vector<Point> There = Through(Is, 0, Is.Talk, Way), Home = Through(Is, Is.Talk, Is.Count - 1, Way);
		if (There.empty() || Home.empty())
		{
			return Inside;
		}
		const Point& Spot = Is.At[Is.Talk];
		const double Middle = std::atan2(-Spot.East, -Spot.North);
		const double Comes = Leaves + Lasts(There);
		const double Goes = std::max(Comes + 60.0, Dawn + Dusk + 60.0 + 180.0 * FFAnimal::Chance(Place, Who, 42));
		if (Time < Comes)
		{
			return OnTheWay(There, Time - Leaves, Lasts(There), Speed, RoundAt(Leaves + 0.01), Middle, Time);
		}
		if (Time < Goes)
		{
			// Looking now at this one, now at that one.
			const double Calm = FFAnimal::Smooth(Comes, Comes + 4.0, Time) * (1.0 - FFAnimal::Smooth(Goes - 4.0, Goes, Time));
			const double Look = 0.5 * std::sin(Time * 0.37 + Who * 2.1) * std::sin(Time * 0.11 + Who) * Calm;
			return {There.back().East, There.back().North, Middle + Look, Busy::Nothing, Comes, false, false, true};
		}
		if (Time < Goes + Lasts(Home))
		{
			return OnTheWay(Home, Time - Goes, Lasts(Home), Speed, Middle, Bending(Home, Length(Home)), Time);
		}
		return Inside;
	}
}
