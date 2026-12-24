#pragma once
// What a computer that is too slow leaves away: first the detail that is seen least, step by step, then pixels. No engine in here: Tests/adapt.cpp.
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
	/// How many of the level's steps of lighter detail are taken.
	int Eased = 0;

	void Begin(float Percent, int Steps = 0)
	{
		Wanted = Now = Percent;
		Eased = 0;
		Most = Steps;
		Quiet = 0;
		Wait = Calm;
		bRaised = false;
	}

	/// Once a second with the middle time of that second. True if Now or Eased has changed.
	bool Second(float Chip)
	{
		++Quiet;
		const float Low = Wanted * Least;
		if (Chip > Slow && (Eased < Most || Now > Low))
		{
			// What was just tried was too much: don't swing to and fro.
			Wait = bRaised && Quiet <= Calm ? Patience : Calm;
			if (Eased < Most)
			{
				++Eased;
			}
			else
			{
				Now = std::max(Low, Now - (Chip > Slow * 1.25f ? 2 : 1) * Step);
			}
			bRaised = false;
			Quiet = 0;
			return true;
		}
		if (Chip > 0.f && Chip < Fast && (Now < Wanted || Eased > 0) && Quiet >= Wait)
		{
			if (Now < Wanted)
			{
				Now = std::min(Wanted, Now + Step);
			}
			else
			{
				--Eased;
			}
			bRaised = true;
			Quiet = 0;
			return true;
		}
		return false;
	}

private:
	int Most = 0, Quiet = 0, Wait = Calm;
	bool bRaised = false;
};
