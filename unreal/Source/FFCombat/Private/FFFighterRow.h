#pragma once
// One fighter in one step, as the rules in `crates/combat` say it: whole numbers, 1/100 mm and 1/1000 degree.
// Plain C++, tested without the engine.
#include "FFBodyPose.h"

namespace FFFight
{
	struct Row
	{
		enum Field
		{
			X, Z, Body, HandX, HandY, HandZ, TipX, TipY, TipZ, AimX, AimY, AimZ, SpeedX, SpeedZ, Stamina, Life, Phase, T,
			Side, Spent, Guards, Beat, Alive, IsOpen, Health, Fields = Health + 7
		};
		double N[Fields] = {};
	};

	inline Vec Metres(double X, double Y, double Z) { return {float(X * 1e-5), float(Y * 1e-5), float(Z * 1e-5)}; }

	/// Between two steps. States don't blend: they change when the later step is reached.
	inline Row Between(const Row& A, const Row& B, double Part)
	{
		Row Out = Part < 1 ? A : B;
		for (int I = Row::X; I <= Row::SpeedZ; ++I)
		{
			double D = B.N[I] - A.N[I];
			if (I == Row::Body) { D = std::remainder(D, 360000.0); }
			Out.N[I] = A.N[I] + D * Part;
		}
		return Out;
	}

	/// Where the body stands.
	inline Place Stand(const Row& R)
	{
		return {Rot::Round(Up, float(R.N[Row::Body] * 1e-3 * Pi / 180)), Metres(R.N[Row::X], 0, R.N[Row::Z])};
	}

	/// What the body has to show. `Strike` is the length of a strike in steps, `Tip` the speed of the point in m/s.
	inline Look See(const Row& R, const Place& At, float Strike, float Tip)
	{
		const Rot Back = At.R.Back();
		const Vec Hand = Metres(R.N[Row::HandX], R.N[Row::HandY], R.N[Row::HandZ]);
		Look Out;
		Out.Hand = At.Back() * Hand;
		Out.Blade = (Back * (Metres(R.N[Row::TipX], R.N[Row::TipY], R.N[Row::TipZ]) - Hand)).Unit();
		Out.Aim = (Back * Metres(R.N[Row::AimX], R.N[Row::AimY], R.N[Row::AimZ])).Unit();
		Out.BladeSpeed = Tip;
		Out.Speed = Back * Metres(R.N[Row::SpeedX], 0, R.N[Row::SpeedZ]);
		Out.Breath = float(R.N[Row::Stamina] * 1e-5);
		Out.Life = float(R.N[Row::Life] * 1e-5);
		for (int K = 0; K < 2; ++K)
		{
			Out.Arms[K] = float(R.N[Row::Health + 3 + K] * 1e-3);
			Out.Legs[K] = float(R.N[Row::Health + 5 + K] * 1e-3);
		}
		Out.Guarding = R.N[Row::Guards] != 0;
		Out.Open = R.N[Row::Phase] == 4;
		Out.Phase = int(R.N[Row::Phase]);
		Out.Side = float(R.N[Row::Side] * 1e-3 * Pi / 180);
		Out.Into = float(R.N[Row::T] / Strike);
		return Out;
	}
}
