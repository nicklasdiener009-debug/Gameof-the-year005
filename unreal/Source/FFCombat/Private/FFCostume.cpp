#include "FFCostume.h"

#include <map>
#include <sstream>

namespace FFFight
{
	namespace
	{
		constexpr float Gravity = 9.81f;
		constexpr float Lost = 0.06f;      // of the speed, in 1/60 second
		constexpr float Along = 0.55f;     // how much of the body's own way the cloth is carried along
		constexpr float Air = 0.012f;      // between cloth and body

		/// Which limbs a piece of cloth can touch.
		std::vector<std::string> Touches(const std::string& Piece)
		{
			std::vector<std::string> All{"thigh_l", "thigh_r", "tasset_l", "tasset_r", "between", "hips"};
			const auto Add = [&All](std::initializer_list<const char*> More) { All.insert(All.end(), More.begin(), More.end()); };
			if (Piece != "belt") { Add({"knee_l", "knee_r", "calf_l", "calf_r", "belly"}); }
			if (Piece == "cloak")
			{
				All.erase(All.begin() + 2, All.begin() + 4);
				Add({"shoulders", "chest", "waist", "upperarm_l", "upperarm_r"});
			}
			return All;
		}

		template <class F> Rot Frame(const Costume::Point& Point, int I, F At)
		{
			const auto Or = [&](int K) { return At(K >= 0 ? K : I); };
			Vec Y = Or(Point.Down) - Or(Point.Up), X = Or(Point.Right) - Or(Point.Left);
			Y = Y.Length() < 1e-5f ? -Up : Y.Unit();
			X = X.Beside(Y);
			X = X.Length() < 1e-5f ? Y.Cross({0, 0, 1}).Unit() : X.Unit();
			return {X, Y, X.Cross(Y)};
		}
	}

	int Costume::Find(const std::string& Name) const
	{
		for (size_t I = 0; I < Joints.size(); ++I)
		{
			if (Joints[I].Name == Name) { return int(I); }
		}
		return -1;
	}

	bool Costume::Read(const std::string& Text)
	{
		std::istringstream In(Text);
		std::string Word;
		const auto Next = [&](const char* What, int& Count) { return In >> Word >> Count && Word == What && Count >= 0 && Count < 10000; };
		const auto Seven = [&](Place& Out)
		{
			Quat Q;
			In >> Q.X >> Q.Y >> Q.Z >> Q.W >> Out.P.X >> Out.P.Y >> Out.P.Z;
			Out.R = Rot::Of(Q);
		};
		const auto Three = [&](Vec& V) { In >> V.X >> V.Y >> V.Z; };

		int Count = 0;
		if (!Next("joints", Count)) { return false; }
		Joints.resize(Count);
		std::vector<std::string> Names;
		for (int I = 0; I < Count; ++I)
		{
			In >> Joints[I].Name >> Joints[I].Parent;
			Seven(Joints[I].Rest);
			if (Joints[I].Parent >= I) { return false; }
			Names.push_back(Joints[I].Name);
		}
		Own.assign(Count, -1);
		for (const Joint& One : Joints) { Beside.push_back(One.Parent < 0 ? One.Rest : Joints[One.Parent].Rest.Back() * One.Rest); }
		for (int B = 0; B < Bones; ++B)
		{
			const int I = Find(BoneNames[B]);
			if (I < 0) { return false; }
			Own[I] = B;
			Body.Rest[B] = Joints[I].Rest;
		}
		if (!Next("guard", Count) || !(In >> Body.GuardRate)) { return false; }
		Body.Guard.resize(Count);
		for (std::array<Place, Bones>& Picture : Body.Guard)
		{
			for (Place& Bone : Picture) { Seven(Bone); }
		}
		bool bAll = true;
		Body.Prepare([&](const std::string& Name)
		{
			const int I = Find(Name);
			bAll &= I >= 0;
			return I >= 0 ? Joints[I].Rest : Place{};
		});
		for (const Finger& One : Body.Fingers) { if (Find(One.Name) >= 0) { Beside[Find(One.Name)].R = One.Local; } }

		if (!Next("limbs", Count)) { return false; }
		for (int I = 0; I < Count; ++I)
		{
			Limb One;
			std::string From, To;
			In >> One.Name >> From >> To;
			Three(One.A);
			Three(One.B);
			In >> One.RA >> One.RB;
			One.From = Find(From);
			One.To = Find(To);
			if (One.From < 0 || One.To < 0) { return false; }
			One.A = Joints[One.From].Rest.Back() * One.A;
			One.B = Joints[One.To].Rest.Back() * One.B;
			Limbs.push_back(One);
		}
		// the hem of the coat hangs between the legs
		Limb Middle;
		Middle.Name = "between";
		if (!(In >> Word >> Between >> Middle.RA >> Middle.RB >> CoatA >> CoatB) || Word != "between") { return false; }
		Limbs.push_back(Middle);

		if (!Next("plates", Count)) { return false; }
		for (int I = 0; I < Count; ++I)
		{
			Plate One;
			int Corners = 0;
			In >> Word >> Corners;
			One.Joint = Find(Word);
			if (One.Joint < 0 || Corners > 100) { return false; }
			One.Corners.resize(std::max(Corners, 0));
			const Place Rest = Joints[One.Joint].Rest;
			for (Vec& V : One.Corners)
			{
				Three(V);
				V = Rest.Back() * V;
			}
			One.Hip = Joints[One.Joint].Parent;
			const std::string Side = Word.substr(Word.size() - 2);
			One.Thigh = Find("thigh" + Side);
			const int Shin = Find("calf" + Side);
			if (One.Hip < 0 || One.Thigh < 0 || Shin < 0) { return false; }
			One.Knee = Joints[One.Thigh].Rest.Back() * Joints[Shin].Rest.P;
			const Vec Leg = (Joints[Shin].Rest.P - Joints[One.Thigh].Rest.P).Unit();
			One.Out0 = std::atan2(Leg.X, -Leg.Y);
			One.Forward0 = std::atan2(Leg.Z, -Leg.Y);
			Plates.push_back(One);
		}
		if (!In || !bAll) { return false; }
		Weave(Names);
		return true;
	}

	void Costume::Weave(const std::vector<std::string>& Names)
	{
		// cloth hangs on joints cloth_PIECE_COLUMN_ROW; row 0 is sewn on
		struct Where { std::string Piece; int Column, Row; };
		std::map<std::string, int> At;
		std::vector<Where> Of;
		for (size_t I = 0; I < Names.size(); ++I)
		{
			std::string Name = Names[I];
			if (Name.rfind("cloth_", 0) != 0) { continue; }
			At[Name] = int(Cloth.size());
			std::replace(Name.begin(), Name.end(), '_', ' ');
			std::istringstream In(Name);
			Where W;
			std::string Word;
			In >> Word >> W.Piece >> W.Column >> W.Row;
			Of.push_back(W);
			Point One{};
			One.Joint = int(I);
			Cloth.push_back(One);
		}
		const auto Get = [&](const std::string& Piece, int Column, int Row)
		{
			const auto Found = At.find("cloth_" + Piece + "_" + std::to_string(Column) + "_" + std::to_string(Row));
			return Found == At.end() ? -1 : Found->second;
		};
		const auto Resting = [&](int K) { return Joints[Cloth[K].Joint].Rest.P; };
		for (size_t I = 0; I < Cloth.size(); ++I)
		{
			Point& One = Cloth[I];
			const Where& W = Of[I];
			One.Up = Get(W.Piece, W.Column, W.Row - 1);
			One.Down = Get(W.Piece, W.Column, W.Row + 1);
			One.Left = Get(W.Piece, W.Column - 1, W.Row);
			One.Right = Get(W.Piece, W.Column + 1, W.Row);
			One.Top = Get(W.Piece, W.Column, 0);
			One.Anchor = Joints[Cloth[One.Top].Joint].Parent;
			One.AtAnchor = Joints[One.Anchor].Rest.Back() * Joints[One.Joint].Rest;
			const bool bAhead = W.Piece == "front" || W.Piece == "belt";
			One.Out = Joints[One.Anchor].Rest.R.Back() * Vec{0, 0, bAhead ? 1.f : -1.f};
			One.Gap = Air + (W.Piece == "belt" ? 0.010f : W.Piece == "cloak" ? 0.014f : 0.003f);
			for (const std::string& Name : Touches(W.Piece))
			{
				for (size_t K = 0; K < Limbs.size(); ++K)
				{
					if (Limbs[K].Name == Name) { One.Limbs.push_back(int(K)); }
				}
			}
		}
		for (size_t I = 0; I < Cloth.size(); ++I)
		{
			Point& One = Cloth[I];
			One.Turn = Frame(One, int(I), Resting).Back() * Joints[One.Joint].Rest.R;
			const auto Tie = [&](int B, float Hard)
			{
				if (B >= 0) { Links.push_back({int(I), B, (Resting(B) - Resting(int(I))).Length(), Hard}); }
			};
			Tie(One.Down, 1);
			Tie(One.Right, 1);
			if (One.Down >= 0)
			{
				Tie(Cloth[One.Down].Down, 0.22f);
				Tie(Cloth[One.Down].Right, 0.35f);
				Tie(Cloth[One.Down].Left, 0.35f);
			}
			if (One.Right >= 0) { Tie(Cloth[One.Right].Right, 0.25f); }
			for (int K = int(I); Cloth[K].Up >= 0; K = Cloth[K].Up) { One.Tether += (Resting(K) - Resting(Cloth[K].Up)).Length() * 1.02f; }
		}
	}

	Dressed::Dressed(const Costume& InCostume) : C(InCostume)
	{
		Now.resize(C.Joints.size());
		P.resize(C.Cloth.size());
		Before = Goal = Out = P;
		Bars.resize(C.Limbs.size());
		Hinges.resize(C.Plates.size());
	}

	void Dressed::Step(const std::array<Place, Bones>& Body, const Place& At, float Time)
	{
		for (size_t I = 0; I < C.Joints.size(); ++I)
		{
			const Costume::Joint& J = C.Joints[I];
			Now[I] = C.Own[I] >= 0 ? Body[C.Own[I]] : J.Parent < 0 ? C.Beside[I] : Now[J.Parent] * C.Beside[I];
		}
		Hang(Time);

		int Thighs[2] = {-1, -1};
		for (size_t K = 0; K + 1 < C.Limbs.size(); ++K)
		{
			const Costume::Limb& L = C.Limbs[K];
			Bars[K] = {At * (Now[L.From] * L.A), At * (Now[L.To] * L.B)};
			if (L.Name == "thigh_l") { Thighs[0] = int(K); }
			if (L.Name == "thigh_r") { Thighs[1] = int(K); }
		}
		if (Thighs[0] >= 0 && Thighs[1] >= 0)
		{
			const Bar &A = Bars[Thighs[0]], &B = Bars[Thighs[1]];
			const Vec Top = (A.A + B.A) * 0.5f;
			Bars.back() = {Top, Top + ((A.B - A.A) + (B.B - B.A)) * C.Between};
		}

		for (size_t I = 0; I < P.size(); ++I)
		{
			const Costume::Point& One = C.Cloth[I];
			Goal[I] = At * (Now[One.Anchor] * One.AtAnchor.P);
			Out[I] = At.R * (Now[One.Anchor].R * One.Out);
		}
		if (Fresh || (Was.P - At.P).Length() > 1.5f)
		{
			Fresh = false;
			Was = At;
			P = Before = Goal;
			for (int K = 0; K < 30; ++K) { Solve(1 / 60.f, 3); }
		}
		const Place Moved = At * Was.Back();
		Was = At;
		for (size_t I = 0; I < P.size(); ++I)
		{
			const Vec D = (Moved * P[I] - P[I]) * Along;
			P[I] += D;
			Before[I] += D;
		}
		const int Steps = int(Clamp(std::ceil(Time * 60 - 0.01f), 1, 4));
		for (int K = 0; K < Steps; ++K) { Solve(Time / Steps, 5); }

		const Place Back = At.Back();
		const auto Here = [&](int K) { return Back * P[K]; };
		for (size_t I = 0; I < P.size(); ++I)
		{
			Now[C.Cloth[I].Joint] = {Frame(C.Cloth[I], int(I), Here) * C.Cloth[I].Turn, Here(int(I))};
		}
	}

	void Dressed::Solve(float Time, int Rounds)
	{
		const float Keep = std::pow(1 - Lost, Time * 60);
		const Vec Fall = Up * (-Gravity * Time * Time);
		for (size_t I = 0; I < P.size(); ++I)
		{
			const Vec Old = P[I];
			P[I] = C.Cloth[I].Up < 0 ? Goal[I] : (Old + (Old - Before[I]) * Keep + Fall).To(Goal[I], 0.004f);
			Before[I] = Old;
		}
		for (int Round = 0; Round < Rounds; ++Round)
		{
			for (const Costume::Link& L : C.Links)
			{
				const Vec D = P[L.B] - P[L.A];
				const float Long = D.Length();
				if (Long < 1e-6f) { continue; }
				const Vec E = D * ((Long - L.Long) / Long * L.Hard);
				const bool A = C.Cloth[L.A].Up >= 0, B = C.Cloth[L.B].Up >= 0;
				if (A) { P[L.A] += E * (B ? 0.5f : 1.f); }
				if (B) { P[L.B] -= E * (A ? 0.5f : 1.f); }
			}
			if (Round < Rounds - 3) { continue; }
			for (size_t I = 0; I < P.size(); ++I)
			{
				const Costume::Point& One = C.Cloth[I];
				if (One.Up < 0) { continue; }
				Vec Q = P[I];
				bool bHit = false;
				for (const int K : One.Limbs)
				{
					const Vec Way = Bars[K].B - Bars[K].A;
					const float T = Clamp((Q - Bars[K].A).Dot(Way) / Way.Dot(Way), 0, 1);
					const float R = Mix(C.Limbs[K].RA, C.Limbs[K].RB, T) + One.Gap;
					const Vec Middle = Bars[K].A + Way * T;
					Vec D = Q - Middle;
					if (D.Dot(D) >= R * R) { continue; }
					const float S = D.Dot(Out[I]);
					if (S < R * 0.35f) { D += Out[I] * (R * 0.35f - S); } // never round to the wrong side of a leg
					Q = Middle + D * (R / std::max(D.Length(), 1e-5f));
					bHit = true;
				}
				if (Q.Y < Air) { Q.Y = Air; bHit = true; } // the ground
				P[I] = Q;
				if (bHit) { Before[I] += (Q - Before[I]) * 0.12f; }
			}
		}
		for (size_t I = 0; I < P.size(); ++I)
		{
			const Costume::Point& One = C.Cloth[I];
			if (One.Up >= 0) { P[I] = P[One.Top] + (P[I] - P[One.Top]).AtMost(One.Tether); }
		}
	}

	float Dressed::Deepest() const
	{
		float Worst = 0;
		for (size_t I = 0; I < P.size(); ++I)
		{
			if (C.Cloth[I].Up < 0) { continue; }
			for (const int K : C.Cloth[I].Limbs)
			{
				const Vec Way = Bars[K].B - Bars[K].A;
				const float T = Clamp((P[I] - Bars[K].A).Dot(Way) / Way.Dot(Way), 0, 1);
				Worst = std::max(Worst, Mix(C.Limbs[K].RA, C.Limbs[K].RB, T) - (P[I] - Bars[K].A - Way * T).Length());
			}
		}
		return Worst;
	}

	/// A hip plate hangs from the belt. The thigh lifts it and never goes through it.
	void Dressed::Hang(float Time)
	{
		for (size_t I = 0; I < C.Plates.size(); ++I)
		{
			const Costume::Plate& One = C.Plates[I];
			Hinge& Own = Hinges[I];
			const Place& Hip = Now[One.Hip];
			const Rot Hips = Hip.R * C.Joints[One.Hip].Rest.R.Back();
			const Vec Top = Now[One.Thigh].P, Leg = Now[One.Thigh] * One.Knee - Top, Way = (Hips.Back() * Leg).Unit();
			const float Side = Clamp(std::atan2(Way.X, std::max(-Way.Y, 0.25f)) - One.Out0, -0.55f, 0.55f);
			const float Forward = Clamp(std::atan2(Way.Z, std::max(-Way.Y, 0.05f)) - One.Forward0, -0.10f, 1.75f);
			const float Soon = Fresh ? 1 : Ease(22, Time);
			Own.Side = Mix(Own.Side, Side, Soon);
			Own.Forward = Forward > Own.Forward ? Forward : Mix(Own.Forward, Forward, Fresh ? 1 : Ease(14, Time));

			const Place Base = Hip * C.Beside[One.Joint];
			const Rot Turned = Rot::Round(Hips.X, -Own.Forward) * Rot::Round(Hips.Z, Own.Side) * Base.R;
			// its upper edge comes along a little, outside the leg
			const Vec At = Base.P + (Hips * Vec{0, 0.25f, 1}).Unit() * (std::max(0.f, Own.Forward - 0.5f) * 0.045f);
			const Vec Thigh = Leg * 0.66f;
			float Worst = 0;
			Vec Push;
			for (const Vec& Corner : One.Corners)
			{
				const Vec X = At + Turned * Corner - Top;
				const float T = Clamp(X.Dot(Thigh) / Thigh.Dot(Thigh), 0, 1);
				const Vec D = X - Thigh * T;
				const float Deep = Mix(C.CoatA, C.CoatB, T) + 0.006f - D.Length();
				if (Deep > Worst) { Worst = Deep; Push = D.Unit(); }
			}
			Own.Push = Own.Push.To(Push * std::min(Worst, 0.07f), Fresh ? 1 : Worst < Own.Push.Length() ? Ease(22, Time) : Ease(60, Time));
			Now[One.Joint] = {Turned, At + Own.Push};
		}
	}
}
