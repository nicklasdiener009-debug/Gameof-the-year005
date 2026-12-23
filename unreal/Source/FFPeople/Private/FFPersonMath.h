#pragma once
// The little geometry a person's body needs. Plain C++, so that the body is tested without the engine.
// Space of the body: metres, x to its left, y up, z forward, from between the feet (glTF).
#include <algorithm>
#include <cmath>

namespace FFPerson
{
	constexpr float Pi = 3.14159265358979f, Whole = 2 * Pi;

	inline float Clamp(float V, float Low, float High) { return std::min(std::max(V, Low), High); }
	inline float Mix(float A, float B, float T) { return A + (B - A) * T; }
	inline float Smooth(float From, float To, float V)
	{
		const float S = Clamp((V - From) / (To - From), 0, 1);
		return S * S * (3 - 2 * S);
	}
	inline float Part(float V) { return V - std::floor(V); }
	/// The same angle between minus and plus half a turn.
	inline float Wrap(float Angle) { return Angle - Whole * std::round(Angle / Whole); }
	/// How much of the way to go in this time, to get near `Rate` times a second.
	inline float Ease(float Rate, float Time) { return 1 - std::exp(-Rate * Time); }

	struct Vec
	{
		float X = 0, Y = 0, Z = 0;
		Vec operator+(Vec B) const { return {X + B.X, Y + B.Y, Z + B.Z}; }
		Vec operator-(Vec B) const { return {X - B.X, Y - B.Y, Z - B.Z}; }
		Vec operator-() const { return {-X, -Y, -Z}; }
		Vec operator*(float S) const { return {X * S, Y * S, Z * S}; }
		Vec& operator+=(Vec B) { return *this = *this + B; }
		float Dot(Vec B) const { return X * B.X + Y * B.Y + Z * B.Z; }
		Vec Cross(Vec B) const { return {Y * B.Z - Z * B.Y, Z * B.X - X * B.Z, X * B.Y - Y * B.X}; }
		float Length() const { return std::sqrt(Dot(*this)); }
		float Flat() const { return std::hypot(X, Z); }
		Vec Unit() const { const float L = Length(); return L > 0 ? *this * (1 / L) : Vec{}; }
		Vec AtMost(float Limit) const { const float L = Length(); return L > Limit ? *this * (Limit / L) : *this; }
		Vec To(Vec B, float T) const { return *this + (B - *this) * T; }
		/// The part of it that is square to a direction.
		Vec Beside(Vec D) const { return *this - D * Dot(D); }
	};
	constexpr Vec Up{0, 1, 0};

	/// A turn.
	struct Quat
	{
		float X = 0, Y = 0, Z = 0, W = 1;
		float Dot(Quat B) const { return X * B.X + Y * B.Y + Z * B.Z + W * B.W; }
		Quat Back() const { return {-X, -Y, -Z, W}; }
		Quat Unit() const { const float L = 1 / std::sqrt(Dot(*this)); return {X * L, Y * L, Z * L, W * L}; }
		/// First B, then this.
		Quat operator*(Quat B) const
		{
			return {W * B.X + X * B.W + Y * B.Z - Z * B.Y, W * B.Y - X * B.Z + Y * B.W + Z * B.X,
			        W * B.Z + X * B.Y - Y * B.X + Z * B.W, W * B.W - X * B.X - Y * B.Y - Z * B.Z};
		}
		Vec operator*(Vec V) const
		{
			const Vec Q{X, Y, Z}, T = Q.Cross(V) * 2;
			return V + T * W + Q.Cross(T);
		}
		/// Part of the way to B, the short way round.
		Quat To(Quat B, float T) const
		{
			const float S = 1 - T, U = Dot(B) < 0 ? -T : T;
			return Quat{X * S + B.X * U, Y * S + B.Y * U, Z * S + B.Z * U, W * S + B.W * U}.Unit();
		}
		/// The axis, as long as the angle.
		Vec Turned() const
		{
			const float Sign = W < 0 ? -1.f : 1.f;
			const Vec V = Vec{X, Y, Z} * Sign;
			const float S = V.Length();
			return S < 1e-5f ? V * 2 : V * (2 * std::atan2(S, W * Sign) / S);
		}
		static Quat Round(Vec Axis, float Angle)
		{
			const Vec V = Axis * std::sin(Angle / 2);
			return {V.X, V.Y, V.Z, std::cos(Angle / 2)};
		}
		/// The other way round than `Turned`.
		static Quat By(Vec V) { const float L = V.Length(); return L < 1e-5f ? Quat{} : Round(V * (1 / L), L); }
		/// The shortest turn that brings A onto B, both of length 1.
		static Quat Between(Vec A, Vec B)
		{
			const Vec C = A.Cross(B);
			const float D = 1 + A.Dot(B);
			if (D < 1e-5f) { return Round((std::abs(A.X) < 0.9f ? Vec{1, 0, 0} : Up).Beside(A).Unit(), Pi); }
			return Quat{C.X, C.Y, C.Z, D}.Unit();
		}
		/// From the three directions its axes point to.
		static Quat Of(Vec A, Vec B, Vec C)
		{
			const Quat Q{std::sqrt(std::max(0.f, 1 + A.X - B.Y - C.Z)), std::sqrt(std::max(0.f, 1 - A.X + B.Y - C.Z)),
			             std::sqrt(std::max(0.f, 1 - A.X - B.Y + C.Z)), std::sqrt(std::max(0.f, 1 + A.X + B.Y + C.Z))};
			// The largest one is exact and gives the signs of the others.
			if (Q.W >= Q.X && Q.W >= Q.Y && Q.W >= Q.Z) { return Quat{B.Z - C.Y, C.X - A.Z, A.Y - B.X, Q.W * Q.W}.Unit(); }
			if (Q.X >= Q.Y && Q.X >= Q.Z) { return Quat{Q.X * Q.X, B.X + A.Y, C.X + A.Z, B.Z - C.Y}.Unit(); }
			if (Q.Y >= Q.Z) { return Quat{B.X + A.Y, Q.Y * Q.Y, C.Y + B.Z, C.X - A.Z}.Unit(); }
			return Quat{C.X + A.Z, C.Y + B.Z, Q.Z * Q.Z, A.Y - B.X}.Unit();
		}
	};
	inline Quat Yawed(float Angle) { return Quat::Round(Up, Angle); }
	/// Which way something looks that looked along z: 0 is z, a quarter turn is x.
	inline float YawOf(Quat Q) { const Vec Z = Q * Vec{0, 0, 1}; return std::atan2(Z.X, Z.Z); }

	/// A turn and a place.
	struct Place
	{
		Quat R;
		Vec P;
		Vec operator*(Vec V) const { return R * V + P; }
		Place operator*(const Place& B) const { return {R * B.R, *this * B.P}; }
		Place Back() const { const Quat B = R.Back(); return {B, B * -P}; }
	};

	/// Follows a goal as fast as it can without swinging past it. Exact, so it is the same at every picture rate.
	template <class V> struct Follow
	{
		V At{}, Speed{};
		void Go(V To, float Pace, float Time)
		{
			const V Off = At - To, Push = Speed + Off * Pace;
			const float Fade = std::exp(-Pace * Time);
			At = To + (Off + Push * Time) * Fade;
			Speed = (Speed - Push * (Pace * Time)) * Fade;
		}
	};
}
