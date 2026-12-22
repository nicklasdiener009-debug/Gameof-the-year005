#pragma once
// A recorded duel, to look at: what the rules in `crates/combat` said in every step. Data/duel.txt holds, for each
// step and fighter, the difference to the step before. Plain C++, tested without the engine.
#include <sstream>

#include "FFCostume.h"
#include "FFFighterRow.h"

namespace FFFight
{
	struct Happened
	{
		enum { Clash, Slap, Wound, Missed, Block, Parry, Death };
		int Step = 0, What = 0, Who = 0, Part = 0;
		Vec At, Way;
		int Damage = 0;
	};

	struct Replay
	{
		static constexpr int Rate = 60;
		float Strike = 0;                          // steps from the swing to the blow and through it
		std::vector<std::array<Row, 2>> Steps;
		std::vector<Happened> Events;

		bool Read(const std::string& Text)
		{
			std::istringstream In(Text);
			int Many = 0, Things = 0;
			if (!(In >> Many >> Things >> Strike) || Many < 2 || Many > 100000 || Things < 0 || Things > 100000) { return false; }
			Steps.resize(Many);
			std::array<Row, 2> Now;
			for (std::array<Row, 2>& Step : Steps)
			{
				for (Row& One : Now)
				{
					for (double& N : One.N) { double D = 0; In >> D; N += D; }
				}
				Step = Now;
			}
			Events.resize(Things);
			for (Happened& One : Events)
			{
				double V[6];
				In >> One.Step >> One.What >> One.Who >> One.Part;
				for (double& N : V) { In >> N; }
				In >> One.Damage;
				One.At = Metres(V[0], V[1], V[2]);
				One.Way = Vec{float(V[3]), float(V[4]), float(V[5])};
				One.Way = One.Way.Unit();
			}
			return bool(In);
		}
	};

	/// One fighter of a replay: its body and what it wears.
	class Shown
	{
	public:
		explicit Shown(const Costume& Suit) : Body(Suit.Body), Wear(Suit) {}

		/// From one step to the next: `Part` of it is over. `Time` is the time since the last picture.
		void Go(const Row& A, const Row& B, double Part, float Strike, float Time)
		{
			const Row Now = B.N[Row::Alive] ? Between(A, B, Part) : B;
			At = Stand(Now);
			const Vec Point = Metres(Now.N[Row::TipX], Now.N[Row::TipY], Now.N[Row::TipZ]);
			const float Tip = bBefore ? (Point - Last).Length() / Time : 0;
			Last = Point;
			bBefore = true;
			Body.Step(See(Now, At, Strike, Tip), At, Time);
			Wear.Step(Body.Now, At, Time);
		}
		void Feel(const Happened& What, int Me)
		{
			const Vec Way = At.R.Back() * What.Way;
			if (What.What == Happened::Wound) { if (What.Who == Me) { Body.Push(What.Part, Way, 0.9f); } }
			else if (What.What == Happened::Clash) { Body.Shake(Way, 0.6f); }
			else if (What.What == Happened::Block || What.What == Happened::Parry) { Body.Shake(What.Who == Me ? Way : -Way, 0.6f); }
		}

		BodyPose Body;
		Dressed Wear;
		Place At;

	private:
		Vec Last;
		bool bBefore = false;
	};
}
