#pragma once
#include "CoreMinimal.h"

/// What the own player's hands do, for whoever draws them. FFPlayer fills it once a frame. For everybody else the
/// notes and bodies of FfFrame say it.
struct FFFDoing
{
	enum class EWhat : uint8
	{
		/// Empty hands.
		Nothing,
		/// Something to build is in hand: Kind and Id.
		Builds,
		/// The tool that takes away, and how far it has come: Progress.
		TakesAway,
		/// A machine or chest is open: Entity.
		Uses,
	};
	EWhat What = EWhat::Nothing;
	/// With the words of the menus: "machine", "junction", "structure", "line" or "remove", and the text id.
	FString Kind;
	FString Id;
	/// 0 to 1.
	float Progress = 0.f;
	uint32 Entity = 0;
	/// Goes up each time the tool comes down: something was placed or taken away.
	uint32 Strikes = 0;
	/// Goes up each time the hand reaches out: to a machine, a chest or a door.
	uint32 Touches = 0;
};
