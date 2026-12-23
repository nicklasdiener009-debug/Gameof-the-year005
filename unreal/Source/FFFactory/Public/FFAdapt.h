#pragma once
// How many pixels are drawn, so that a computer keeps its speed when it warms up. No engine in here: Tests/adapt.cpp.
#include <algorithm>

struct FFAdapt
{
	/// Milliseconds on the graphics chip. Above Slow fewer pixels are drawn, below Fast more, in between nothing changes.
	static constexpr float Slow = 15.8f, Fast = 12.5f;
	/// Per cent of the width of the screen. Every change makes the engine build its pictures anew, so they are few and large.
	static constexpr float Step = 5.f;
	/// Of what the level wants, at least so much stays.
	static constexpr float Least = 0.7f;
	/// Seconds without a change before more pixels are tried, and after a try that failed.
	static constexpr int Calm = 6, Patience = 60;

	float Wanted = 100.f, Now = 100.f;

	void Begin(float Percent)
	{
		Wanted = Now = Percent;
		Quiet = 0;
		Wait = Calm;
		bRaised = false;
	}

	/// Once a second with the middle time of that second. True if Now has changed.
	bool Second(float Chip)
	{
		++Quiet;
		const float Low = Wanted * Least;
		if (Chip > Slow && Now > Low)
		{
			// What was just tried was too much: don't swing to and fro.
			Wait = bRaised && Quiet <= Calm ? Patience : Calm;
			Now = std::max(Low, Now - (Chip > Slow * 1.25f ? 2 : 1) * Step);
			bRaised = false;
			Quiet = 0;
			return true;
		}
		if (Chip > 0.f && Chip < Fast && Now < Wanted && Quiet >= Wait)
		{
			Now = std::min(Wanted, Now + Step);
			bRaised = true;
			Quiet = 0;
			return true;
		}
		return false;
	}

private:
	int Quiet = 0, Wait = Calm;
	bool bRaised = false;
};
