// Lets the bodies of Source/FFPeople walk and work without the engine, and says how well they do. See test_people.py.
//     run motion.bin read|walk|works|doings PICTURES_A_SECOND
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iterator>

#include "FFDoings.h"
#include "FFPersonPose.h"

using namespace FFPerson;

static float Between(Quat A, Quat B) { return (A * B.Back()).Turned().Length(); }

/// Follows one person and keeps the worst that happens.
struct Watch
{
	const Moves& M;
	PersonPose Body;
	Seen S;
	std::vector<Place> Was;
	std::vector<float> Slides, Turns;
	float Low = 9, Limbs = 0, Apron = 9, Knees = 9;
	Vec Stood[2];
	bool bStood[2] = {};
	double Time = 0;

	Watch(const Moves& InM, uint32_t Player, float Rate) : M(InM), Body(InM, Player) { S.Seconds = 1 / Rate; }

	void Go(float Forward, float Left = 0, float Turning = 0, float Rising = 0)
	{
		const Vec V = Yawed(S.Yaw) * Vec{Left, Rising, Forward};
		S.X += V.X * S.Seconds;
		S.Y += V.Y * S.Seconds;
		S.Z += V.Z * S.Seconds;
		S.Yaw += Turning * S.Seconds;
		Body.Step(S);
		Time += S.Seconds;
		const Place Here{Yawed(S.Yaw), {float(S.X), float(S.Y), float(S.Z)}};
		const Quat Hips = Body.Now[M.KeyBone[Pelvis]].R * M.Rest[M.KeyBone[Pelvis]].R.Back();
		for (int K = 0; K < 2; ++K)
		{
			const auto& L = M.Leg[K];
			const Vec Thigh_ = Body.Now[L[Thigh]].P, Knee = Body.Now[L[Calf]].P, Ankle = Body.Now[L[Foot]].P;
			const Vec Ball_ = Here * Body.Now[L[Ball]].P;
			if (Body.Planted(K) && bStood[K]) { Slides.push_back((Ball_ - Stood[K]).Flat() / S.Seconds); }
			Stood[K] = Ball_;
			bStood[K] = Body.Planted(K);
			if (S.bOnGround) { Low = std::min(Low, Ball_.Y - float(S.Y)); }
			Limbs = std::max({Limbs, std::abs((Knee - Thigh_).Length() - M.Bones[L[Calf]].Rest.P.Length()), std::abs((Ankle - Knee).Length() - M.Bones[L[Foot]].Rest.P.Length())});
			Knees = std::min(Knees, (Knee - Thigh_).Cross(Ankle - Knee).Dot(Hips * Vec{1, 0, 0})); // never the wrong way
			// how far the end of the upper part of the apron is in front of the middle of the thigh, seen from the hips
			const auto Before = [&](Vec Hem, Vec Leg) { return Hem.Dot(Vec{0, Leg.Z, -Leg.Y}.Unit()); };
			const Quat Back = Hips.Back();
			Apron = std::min(Apron, Before(Back * (Body.Now[M.Apron[K][1]].P - Thigh_), Back * (Knee - Thigh_)));
		}
		for (size_t B = 0; !Was.empty() && B < Was.size(); ++B) { Turns.push_back(Between(Body.Now[B].R, Was[B].R) / S.Seconds); }
		Was = Body.Now;
	}
	void For(float Seconds, float Forward, float Left = 0, float Turning = 0)
	{
		for (float T = 0; T < Seconds - 1e-4f; T += S.Seconds) { S.For += S.What == Does::Nothing ? 0 : S.Seconds; Go(Forward, Left, Turning); }
	}
	static float At(std::vector<float>& All, float Part_)
	{
		std::sort(All.begin(), All.end());
		return All.empty() ? 0 : All[size_t(Part_ * float(All.size() - 1))];
	}
	void Say()
	{
		std::printf("{\"slide_mean\": %f, \"slide_95\": %f, \"slide_worst\": %f, \"low\": %f, \"limbs\": %f, \"turn_99\": %f, \"turn_worst\": %f, \"apron\": %f, \"knees\": %f}\n",
		            Mean(Slides), At(Slides, 0.95f), At(Slides, 1), Low, Limbs, At(Turns, 0.99f), At(Turns, 1), Apron, Knees);
	}
	static float Mean(const std::vector<float>& All) { float Sum = 0; for (float V : All) { Sum += V; } return All.empty() ? 0 : Sum / float(All.size()); }
};

static int Walked(const Moves& M, float Rate)
{
	Watch One(M, 7, Rate);
	One.S.X = 1769.6; // as far from the middle as the yard
	One.S.Z = 2040;
	One.For(1, 0);
	One.For(3, 1.4f);
	One.For(1, 0);
	One.For(2, 3.2f);
	One.For(2, 5);
	One.For(2, 1.4f, 0, 1.0f);
	One.For(1.5f, 0, 0, 1.5f);
	One.For(1.5f, 0, 1.2f);
	One.For(1.5f, -1.2f);
	One.S.What = Does::Building;
	One.S.For = 0;
	One.For(2, 0);
	One.For(2, 1.4f);
	One.S.What = Does::Crafting;
	One.S.For = 0;
	One.For(2, 0);
	One.S.What = Does::Nothing;
	One.S.bCarries = true;
	One.For(1, 0);
	One.For(2, 1.4f);
	One.S.bCarries = false;
	// a leap
	One.S.bOnGround = false;
	float Rising = 4;
	for (const double Floor = One.S.Y; One.S.Y >= Floor; Rising -= 9.8f * One.S.Seconds) { One.Go(1.4f, 0, 0, Rising); }
	One.S.Y = 0;
	One.S.bOnGround = true;
	One.For(2, 1.4f);
	One.For(1, 0);
	One.Say();
	return 0;
}

/// Two people watch the same blows with different picture rates, and one of them came late.
static int Worked(const Moves& M, float Rate)
{
	double Landed[2][3] = {};
	Vec Hand[2];
	for (int K = 0; K < 2; ++K)
	{
		Watch One(M, 7, K == 0 ? 60 : Rate);
		One.S.What = Does::Building;
		double Clock = K == 0 ? 0 : 0.21;
		int Blows = 0;
		while (Clock < 4 - 1e-6)
		{
			Clock = std::min(4.0, Clock + One.S.Seconds);
			One.S.For = Clock;
			One.Go(0);
			if (One.Body.bStruck && Blows < 3) { Landed[K][Blows++] = Clock; }
		}
		Hand[K] = One.Body.Tool().P;
	}
	std::printf("{\"apart\": [%f, %f, %f], \"first\": %f, \"hands\": %f}\n", Landed[1][0] - Landed[0][0], Landed[1][1] - Landed[0][1],
	            Landed[1][2] - Landed[0][2], Landed[0][0], (Hand[0] - Hand[1]).Length());
	return 0;
}

/// A placed thing shows for a second, the next one goes on in the same rhythm, and nobody else moves.
static int Noted()
{
	Doings D;
	FfFrame F = {};
	FfBody Body = {}, Other = {};
	Body.player = 3;
	Other.player = 4;
	F.me.player = 3;
	FfNote Note = {};
	Note.what = FF_WAS_PLACED;
	Note.player = 3;
	const auto At = [&](uint64_t Tick, uint32_t What)
	{
		F.tick = Tick;
		Note.what = What;
		F.notes = &Note;
		F.note_count = What ? 1 : 0;
		D.Hear(F);
		return D.Of(Body, F);
	};
	const auto Good = [](const Work& Is, Does What, double For) { return Is.What == What && std::abs(Is.For - For) < 1e-6; };
	if (!Good(At(100, FF_WAS_PLACED), Does::Building, 0) || !Good(At(110, 0), Does::Building, 0.5)) { return 11; }
	if (!Good(At(115, FF_WAS_PLACED), Does::Building, 0.75) || !Good(At(130, 0), Does::Building, 1.5)) { return 12; }
	if (!Good(D.Of(Other, F), Does::Nothing, 0) || !Good(D.Own(F), Does::Building, 1.5)) { return 13; }
	if (!Good(At(140, 0), Does::Nothing, 0) || !Good(At(141, FF_WAS_REMOVED), Does::TakingAway, 0)) { return 14; }
	return 0;
}

int main(int Count, char** Args)
{
	if (Count < 4) { return 1; }
	std::ifstream In(Args[1], std::ios::binary);
	const std::vector<uint8_t> Bytes{std::istreambuf_iterator<char>(In), {}};
	Moves M;
	std::string Why;
	if (!M.Read(Bytes.data(), Bytes.size(), Why)) { std::fprintf(stderr, "%s\n", Why.c_str()); return 2; }
	const float Rate = float(std::atof(Args[3]));
	if (!std::strcmp(Args[2], "walk")) { return Walked(M, Rate); }
	if (!std::strcmp(Args[2], "works")) { return Worked(M, Rate); }
	return !std::strcmp(Args[2], "doings") ? Noted() : 0;
}
