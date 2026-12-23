#pragma once
// How the mouse leads a weapon, and how a blow moves the view. Only for the own eyes and hands: what counts is decided by
// the rules. Plain C++, tested without the engine (unreal/Tests/feel.cpp).
#include <algorithm>
#include <cmath>

namespace FFFeel
{
	/// Where the weapon hand points, in degrees to the right and up, seen from the body. The rules take the side of a strike
	/// and of a guard from where the hand is around (0, 30).
	///
	/// The eyes always follow the whole mouse, with or without a weapon. A quick flick brings the hand to that side; slowly
	/// following somebody with the eyes leaves it nearly where it was.
	class Aim
	{
	public:
		static constexpr double Middle = 30.0, Far = 42.0;

		void Reset() { Right = 0.0; Up = 20.0; }
		/// The mouse has turned the view by so many degrees in so many seconds.
		void Move(double TurnRight, double TurnUp, double Seconds)
		{
			const double Way = std::hypot(TurnRight, TurnUp);
			if (Way <= 0.0 || Seconds <= 0.0) { return; }
			const double Quick = std::clamp((Way / Seconds - Slow) / (Fast - Slow), 0.0, 1.0);
			const double Gain = Least + (Most - Least) * Quick;
			Right += TurnRight * Gain;
			Up += TurnUp * Gain;
			const double Out = std::hypot(Right, Up);
			if (Out > Far)
			{
				Right *= Far / Out;
				Up *= Far / Out;
			}
		}
		double Yaw() const { return Right; }
		double Pitch() const { return Middle + Up; }

	private:
		/// Degrees a second of the view, and how many degrees the hand goes for one of the view.
		static constexpr double Slow = 50.0, Fast = 200.0, Least = 0.4, Most = 5.0;
		double Right = 0.0, Up = 20.0;
	};

	/// One number that is pushed and springs back, swinging over a little. Exact, so the same at every frame rate.
	class Spring
	{
	public:
		/// `Peak`: how far it goes at most.
		void Push(double Peak) { Speed += Peak * PeakToSpeed; }
		double Step(double Seconds)
		{
			const double E = std::exp(-Damp * Seconds), S = std::sin(Swing * Seconds), C = std::cos(Swing * Seconds);
			const double B = (Speed + Damp * At) / Swing;
			const double Next = E * (At * C + B * S);
			Speed = E * ((B * Swing - Damp * At) * C - (At * Swing + Damp * B) * S);
			return At = std::clamp(Next, -Most, Most);
		}
		double At = 0.0;

	private:
		static constexpr double Damp = 14.0, Swing = 22.0, Most = 9.0;
		/// 1 over the way that a push of speed 1 goes.
		static constexpr double PeakToSpeed = 49.4;
		double Speed = 0.0;
	};

	/// What blows do to the view, in degrees. The aim never moves, so nothing is harder to hit for it.
	struct Kick
	{
		Spring Pitch, Yaw, Roll, Wide;

		/// The player is struck. `From`: where the blow came from, in degrees to the right of where they look. `Hard`: 0 to 1.
		void Struck(double From, double Hard)
		{
			const double A = From * 3.14159265358979 / 180.0, Much = 1.5 + 4.5 * std::clamp(Hard, 0.0, 1.0);
			// The head goes away from it: back from ahead, to the left from the right.
			Pitch.Push(std::cos(A) * Much * 0.8);
			Yaw.Push(-std::sin(A) * Much * 0.5);
			Roll.Push(-std::sin(A) * Much);
			Wide.Push(1.5);
		}
		/// The own guard holds a blow.
		void Held(bool bParry)
		{
			Pitch.Push(bParry ? 0.5 : 1.3);
			Wide.Push(bParry ? -3.0 : 0.8);
		}
		/// The own strike lands. `Side`: from where on the clock it came, in degrees. The view follows it through.
		void Landed(double Side, double Hard)
		{
			const double A = Side * 3.14159265358979 / 180.0, Much = 0.7 + 1.2 * std::clamp(Hard, 0.0, 1.0);
			Yaw.Push(-std::sin(A) * Much);
			Pitch.Push(-std::cos(A) * Much);
			Wide.Push(-2.0);
		}
		/// The own strike is stopped by a guard, another blade or a wall: the arms are thrown back.
		void Stopped(double Side, bool bParried)
		{
			const double A = Side * 3.14159265358979 / 180.0, Much = bParried ? 2.6 : 1.4;
			Yaw.Push(std::sin(A) * Much);
			Pitch.Push(std::cos(A) * Much * 0.6);
			Roll.Push(std::sin(A) * Much * 0.6);
		}
		void Step(double Seconds)
		{
			for (Spring* One : {&Pitch, &Yaw, &Roll, &Wide}) { One->Step(Seconds); }
		}
	};
}
