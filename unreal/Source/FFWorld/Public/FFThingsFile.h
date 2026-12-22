#pragma once
// Reads things.bin: every tree, rock and lump of ore. Plain C++, so that it is tested
// without the engine. Written by world/unreal/export/src/land.rs, which describes the file.
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

namespace FFThingsFile
{
	/// One thing: its place in cm, yaw in degrees, size, and a tint as light adds up. Version 2
	/// adds how far it leans, in degrees of pitch and roll; before that everything stood upright.
	struct Thing
	{
		float X, Y, Z, Yaw, Size;
		uint8_t Tint[4];
		float Pitch = 0, Roll = 0;
	};
	static_assert(sizeof(Thing) == 32);

	struct Kind
	{
		std::string Name;
		std::vector<Thing> Things;
	};

	/// False when the file is not whole; then `Out` is of no use.
	inline bool Read(const uint8_t* Data, size_t Size, std::vector<Kind>& Out)
	{
		size_t At = 0;
		const auto Take = [&](void* To, size_t Bytes)
		{
			if (Size - At < Bytes) return false;
			if (Bytes) std::memcpy(To, Data + At, Bytes);
			At += Bytes;
			return true;
		};
		char Magic[4];
		uint32_t Version = 0, Kinds = 0;
		if (!Take(Magic, 4) || std::memcmp(Magic, "FFTH", 4) || !Take(&Version, 4) || Version < 1 || Version > 2 || !Take(&Kinds, 4) || Kinds > 1000) return false;
		const size_t Record = Version == 1 ? 24 : sizeof(Thing);
		Out.assign(Kinds, {});
		for (Kind& One : Out)
		{
			uint32_t Length = 0, Many = 0;
			if (!Take(&Length, 4) || Length > 100) return false;
			One.Name.resize(Length);
			if (!Take(One.Name.data(), Length) || !Take(&Many, 4) || Many > (Size - At) / Record) return false;
			One.Things.resize(Many);
			for (Thing& Each : One.Things)
			{
				if (!Take(&Each, Record)) return false;
			}
		}
		return At == Size;
	}
}
