// Tests how the mouse leads a weapon, what blows do to the view and how weapons stick, without the engine. Run by
// Make/test_make.py.
#include "FFAim.h"
#include "FFHitStop.h"

#include <cstdio>

#define CHECK(What) if (!(What)) return std::printf("line %d: %s\n", __LINE__, #What), 1

/// As the rules read the hand: where on the clock, in degrees, 0 above and 90 right.
static double Side(const FFFeel::Aim& A) { return std::atan2(A.Yaw(), A.Pitch() - 30.0) * 180.0 / 3.14159265358979; }
static double Out(const FFFeel::Aim& A) { return std::hypot(A.Yaw(), A.Pitch() - 30.0); }

static int Aims()
{
	for (const double Rate : {30.0, 60.0, 144.0})
	{
		// 15 degrees of the view in a twelfth of a second bring the hand from one side to the other.
		const int Frames = std::max(1, int(std::lround(Rate / 12.0)));
		FFFeel::Aim A;
		A.Reset();
		CHECK(std::abs(A.Pitch() - 50.0) < 1e-9 && A.Yaw() == 0.0);
		for (const double Way : {1.0, -1.0, 1.0})
		{
			for (int I = 0; I < Frames * 1.25; ++I) { A.Move(Way * 15.0 / Frames, 0.0, 1.0 / Rate); }
			CHECK(std::abs(Side(A) - Way * 90.0) < 45.0);
			CHECK(Out(A) > 12.0 && Out(A) < 42.001);
		}
		// Following somebody slowly half round keeps the side.
		FFFeel::Aim B;
		B.Reset();
		for (int I = 0; I < Frames; ++I) { B.Move(0.0, 15.0 / Frames, 1.0 / Rate); }
		for (int I = 0; I < Rate; ++I) { B.Move(40.0 / Rate, 0.0, 1.0 / Rate); }
		CHECK(std::abs(Side(B)) < 30.0);
		B.Move(0.0, 0.0, 1.0 / Rate);
		B.Move(1.0, 0.0, 0.0);
		CHECK(std::isfinite(B.Yaw()));
	}
	return 0;
}

static int Kicks()
{
	double Peaks[2];
	int K = 0;
	for (const int Rate : {30, 240})
	{
		FFFeel::Spring S;
		S.Push(4.0);
		double Peak = 0.0;
		for (int I = 0; I < Rate; ++I) { Peak = std::max(Peak, S.Step(1.0 / Rate)); }
		Peaks[K++] = Peak;
		CHECK(std::abs(S.At) < 0.01);
	}
	CHECK(Peaks[1] > 3.9 && Peaks[1] < 4.05 && Peaks[0] > 3.4);
	FFFeel::Kick From;
	From.Struck(90.0, 1.0);
	From.Step(0.04);
	// From the right: the head goes to the left.
	CHECK(From.Roll.At < -2.0 && From.Yaw.At < 0.0 && std::abs(From.Pitch.At) < 0.1);
	FFFeel::Kick Many;
	for (int I = 0; I < 50; ++I) { Many.Struck(0.0, 1.0); Many.Step(0.01); CHECK(std::abs(Many.Pitch.At) <= 9.0); }
	return 0;
}

static int Sticks()
{
	using namespace FFPerson;
	for (const float Rate : {30.f, 120.f})
	{
		HitStop S;
		Fighting F;
		F.bHeld = true;
		const auto At = [&F](float Time) { F.Hand = {Time * 3, 1, 0}; F.Way = {0, 0, 1}; return F; };
		float Time = 0;
		for (int I = 0; I < 10; ++I) { Time += 1 / Rate; CHECK(S.Step(At(Time), 1 / Rate).Hand.X == F.Hand.X); }
		const float Met = F.Hand.X;
		S.Stick(1);
		Time += 1 / Rate;
		CHECK(S.Step(At(Time), 1 / Rate).Hand.X == Met);
		float Last = Met;
		for (int I = 0; I < int(Rate * 0.3f); ++I)
		{
			Time += 1 / Rate;
			const Fighting Out = S.Step(At(Time), 1 / Rate);
			CHECK(Out.Hand.X >= Last - 1e-5f && Out.Hand.X <= F.Hand.X + 1e-5f && std::abs(Out.Way.Length() - 1) < 1e-4f);
			Last = Out.Hand.X;
		}
		CHECK(Last == F.Hand.X);
	}
	Flinch J;
	J.Struck(0, 1);
	J.Step(0.03f);
	CHECK(J.Ahead < -0.1f && std::abs(J.Right) < 1e-3f);
	for (int I = 0; I < 60; ++I) { J.Step(0.0167f); }
	CHECK(std::abs(J.Ahead) < 0.005f);
	return 0;
}

int main() { return Aims() || Kicks() || Sticks(); }
