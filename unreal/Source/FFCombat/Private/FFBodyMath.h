#pragma once
// The little geometry the fighter's body needs. Plain C++, so that the body is tested without the engine.
// Model space: metres, x to the body's left, y up, z forward (glTF).
#include <algorithm>
#include <cmath>

namespace FFFight
{
	constexpr float Pi = 3.14159265358979f, Whole = 2 * Pi;

	inline float Clamp(float V, float Low, float High) { return std::min(std::max(V, Low), High); }
	inline float Mix(float A, float B, float T) { return A + (B - A) * T; }
	inline float Sign(float V) { return V > 0 ? 1.f : V < 0 ? -1.f : 0.f; }
	inline float Smooth(float From, float To, float V)
	{
		const float S = Clamp((V - From) / (To - From), 0, 1);
		return S * S * (3 - 2 * S);
	}
	inline float Toward(float V, float To, float Step) { return std::abs(To - V) <= Step ? To : V + Sign(To - V) * Step; }
	/// The shortest turn from one angle to another.
	inline float Turn(float From, float To)
	{
		const float D = std::fmod(To - From, Whole);
		return std::fmod(2 * D, Whole) - D;
	}
	/// How much of the way to go in this time, to get near `Rate` times a second.
	inline float Ease(float Rate, float Time) { return 1 - std::exp(-Rate * Time); }

	struct Vec
	{
		float X = 0, Y = 0, Z = 0;
		Vec operator+(Vec B) const { return {X + B.X, Y + B.Y, Z + B.Z}; }
		Vec operator-(Vec B) const { return {X - B.X, Y - B.Y, Z - B.Z}; }
		Vec operator-() const { return {-X, -Y, -Z}; }
		Vec operator*(float S) const { return {X * S, Y * S, Z * S}; }
		Vec operator/(float S) const { return *this * (1 / S); }
		Vec& operator+=(Vec B) { return *this = *this + B; }
		Vec& operator-=(Vec B) { return *this = *this - B; }
		float Dot(Vec B) const { return X * B.X + Y * B.Y + Z * B.Z; }
		Vec Cross(Vec B) const { return {Y * B.Z - Z * B.Y, Z * B.X - X * B.Z, X * B.Y - Y * B.X}; }
		float Length() const { return std::sqrt(Dot(*this)); }
		Vec Unit() const { const float L = Length(); return L > 0 ? *this / L : Vec{}; }
		Vec AtMost(float Limit) const { const float L = Length(); return L > Limit ? *this * (Limit / L) : *this; }
		Vec To(Vec B, float T) const { return *this + (B - *this) * T; }
		/// The part of it that is square to a direction.
		Vec Beside(Vec D) const { return *this - D * Dot(D); }
	};
	constexpr Vec Up{0, 1, 0};

	/// The angle from A to B, seen along the axis.
	inline float AngleRound(Vec A, Vec B, Vec Axis)
	{
		const Vec C = A.Cross(B);
		const float Angle = std::atan2(C.Length(), A.Dot(B));
		return C.Dot(Axis) < 0 ? -Angle : Angle;
	}

	struct Quat
	{
		float X = 0, Y = 0, Z = 0, W = 1;
		Quat operator-() const { return {-X, -Y, -Z, -W}; }
		float Dot(Quat B) const { return X * B.X + Y * B.Y + Z * B.Z + W * B.W; }
		Quat To(Quat B, float T) const
		{
			float C = Dot(B);
			if (C < 0) { B = -B; C = -C; }
			float P = 1 - T, Q = T;
			if (1 - C > 1e-5f)
			{
				const float Angle = std::acos(C), S = std::sin(Angle);
				P = std::sin(P * Angle) / S;
				Q = std::sin(Q * Angle) / S;
			}
			return {P * X + Q * B.X, P * Y + Q * B.Y, P * Z + Q * B.Z, P * W + Q * B.W};
		}
	};

	/// A turn, as the three directions its axes point to.
	struct Rot
	{
		Vec X{1, 0, 0}, Y{0, 1, 0}, Z{0, 0, 1};

		static Rot Round(Vec Axis, float Angle)
		{
			const float C = std::cos(Angle), S = std::sin(Angle), T = 1 - C;
			const Vec A = Axis;
			return {{T * A.X * A.X + C, T * A.X * A.Y + S * A.Z, T * A.X * A.Z - S * A.Y},
			        {T * A.X * A.Y - S * A.Z, T * A.Y * A.Y + C, T * A.Y * A.Z + S * A.X},
			        {T * A.X * A.Z + S * A.Y, T * A.Y * A.Z - S * A.X, T * A.Z * A.Z + C}};
		}
		/// The direction is the axis, the length the angle.
		static Rot By(Vec V)
		{
			const float Angle = V.Length();
			return Angle < 1e-5f ? Rot{} : Round(V / Angle, Angle);
		}
		/// The shortest turn that brings A onto B, both of length 1.
		static Rot Between(Vec A, Vec B)
		{
			const Vec C = A.Cross(B);
			const float L = C.Length();
			if (L < 1e-6f) { return A.Dot(B) > 0 ? Rot{} : Round(std::abs(A.X) < 0.9f ? Vec{1, 0, 0}.Beside(A).Unit() : Vec{0, 1, 0}.Beside(A).Unit(), Pi); }
			return Round(C / L, std::atan2(L, A.Dot(B)));
		}
		static Rot Of(Quat Q)
		{
			const float L = std::sqrt(Q.Dot(Q)), x = Q.X / L, y = Q.Y / L, z = Q.Z / L, w = Q.W / L;
			return {{1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)},
			        {2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)},
			        {2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)}};
		}
		Vec operator*(Vec V) const { return X * V.X + Y * V.Y + Z * V.Z; }
		Rot operator*(const Rot& B) const { return {*this * B.X, *this * B.Y, *this * B.Z}; }
		Rot Back() const { return {{X.X, Y.X, Z.X}, {X.Y, Y.Y, Z.Y}, {X.Z, Y.Z, Z.Z}}; }
		Quat ToQuat() const
		{
			const float T = X.X + Y.Y + Z.Z;
			if (T > 0)
			{
				const float S = std::sqrt(T + 1) * 2;
				return {(Y.Z - Z.Y) / S, (Z.X - X.Z) / S, (X.Y - Y.X) / S, S / 4};
			}
			if (X.X > Y.Y && X.X > Z.Z)
			{
				const float S = std::sqrt(1 + X.X - Y.Y - Z.Z) * 2;
				return {S / 4, (Y.X + X.Y) / S, (Z.X + X.Z) / S, (Y.Z - Z.Y) / S};
			}
			if (Y.Y > Z.Z)
			{
				const float S = std::sqrt(1 + Y.Y - X.X - Z.Z) * 2;
				return {(Y.X + X.Y) / S, S / 4, (Z.Y + Y.Z) / S, (Z.X - X.Z) / S};
			}
			const float S = std::sqrt(1 + Z.Z - X.X - Y.Y) * 2;
			return {(Z.X + X.Z) / S, (Z.Y + Y.Z) / S, S / 4, (X.Y - Y.X) / S};
		}
	};

	/// A turn and a place.
	struct Place
	{
		Rot R;
		Vec P;
		Vec operator*(Vec V) const { return R * V + P; }
		Place operator*(const Place& B) const { return {R * B.R, *this * B.P}; }
		Place Back() const { const Rot B = R.Back(); return {B, B * -P}; }
	};

	/// Something that follows a goal with weight: `Rate` how fast, `Calm` 1 without swinging past it.
	struct Spring
	{
		float At = 0, Speed = 0;
		void Go(float To, float Rate, float Calm, float Time)
		{
			Speed += (Rate * Rate * (To - At) - 2 * Calm * Rate * Speed) * Time;
			At += Speed * Time;
		}
	};
	struct Spring3
	{
		Vec At, Speed;
		void Go(Vec To, float Pull, float Brake, float Time)
		{
			Speed += ((To - At) * Pull - Speed * Brake) * Time;
			At += Speed * Time;
		}
	};
}
