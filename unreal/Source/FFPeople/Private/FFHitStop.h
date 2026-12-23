#pragma once
// The weight of a blow, as it is drawn: the weapon sticks for a moment where it met something and then catches up, and who
// was struck jerks away. Only pictures: the rules go on. Plain C++, tested without the engine (unreal/Tests/feel.cpp).
#include "FFPersonPose.h"

namespace FFPerson
{
	class HitStop
	{
	public:
		/// The weapon met something. `Hard`: 0 to 1.
		void Stick(float Hard)
		{
			Stuck = Still + (StillHard - Still) * std::clamp(Hard, 0.f, 1.f);
			Late = CatchUp;
		}
		/// What to draw instead of `Is`, `Seconds` later.
		Fighting Step(const Fighting& Is, float Seconds)
		{
			if (!Is.bHeld || !Last.bHeld || Is.Weapon != Last.Weapon || Is.bLies)
			{
				Stuck = Late = 0;
			}
			Fighting Out = Is;
			if (Stuck > 0)
			{
				Stuck -= Seconds;
				Blend(Out, Last, 1);
				At = Out;
			}
			else if (Late > 0)
			{
				Late -= Seconds;
				const float Behind = std::max(Late, 0.f) / CatchUp;
				Blend(Out, At, Behind * Behind);
			}
			Last = Out;
			return Out;
		}

	private:
		/// Seconds that it sticks, for a light and for a hard blow, and in which it is where the rules have it again.
		static constexpr float Still = 0.045f, StillHard = 0.085f, CatchUp = 0.10f;

		static void Blend(Fighting& To, const Fighting& From, float Much)
		{
			To.Hand = To.Hand + (From.Hand - To.Hand) * Much;
			const Vec Way = To.Way + (From.Way - To.Way) * Much;
			To.Way = Way.Length() > 0.05f ? Way.Unit() : To.Way;
			To.Turn += (From.Turn - To.Turn) * Much;
		}
		Fighting Last, At;
		float Stuck = 0, Late = 0;
	};

	/// The body jerks away from a blow and comes back. In radians: how far it leans, forward and to the right.
	struct Flinch
	{
		float Ahead = 0, Right = 0;
		float ToAhead = 0, ToRight = 0;

		/// `From`: where the blow came from, in radians to the right of ahead.
		void Struck(float From, float Hard)
		{
			const float Much = 0.10f + 0.16f * std::clamp(Hard, 0.f, 1.f);
			ToAhead = -std::cos(From) * Much;
			ToRight = -std::sin(From) * Much;
		}
		void Step(float Seconds)
		{
			const float Soon = 1 - std::exp(-45 * Seconds), Fades = std::exp(-9 * Seconds);
			Ahead += (ToAhead - Ahead) * Soon;
			Right += (ToRight - Right) * Soon;
			ToAhead *= Fades;
			ToRight *= Fades;
		}
	};
}
