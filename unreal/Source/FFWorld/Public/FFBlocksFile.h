#pragma once
// Reads a .ffblocks file: the buildings of an extraction map as upright boxes. Plain C++, so that it is
// tested without the engine. crates/terrain/PACK.md describes the file, world/abbey_blocks.py writes it.
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

namespace FFBlocksFile
{
	/// Millimetres: x east, y up, z north.
	struct Place { int32_t X, Y, Z; };
	struct Block { uint8_t Kind; Place Low, High; };
	struct Spot { std::string Kind, In; uint8_t Tier; Place At; };

	struct All
	{
		std::vector<std::string> Kinds;
		std::vector<Block> Blocks;
		std::vector<Spot> Spots;
	};

	/// Goes through the bytes; after the first fault nothing more is read.
	struct Reader
	{
		const uint8_t* Data;
		size_t Left;
		bool Good = true;

		uint8_t Byte()
		{
			if (!Left) return Good = false, uint8_t(0);
			--Left;
			return *Data++;
		}
		/// 7 bits a byte, the lowest first.
		uint64_t Number()
		{
			uint64_t Out = 0;
			for (int Shift = 0; Shift < 63; Shift += 7)
			{
				const uint8_t One = Byte();
				Out |= uint64_t(One & 127) << Shift;
				if (One < 128) return Out;
			}
			return Good = false, 0;
		}
		int32_t Signed()
		{
			const uint64_t One = Number();
			if (One > UINT32_MAX) return Good = false, 0;
			return int32_t(uint32_t(One >> 1) ^ (0u - uint32_t(One & 1)));
		}
		/// How many entries follow; each takes at least one byte.
		size_t Many()
		{
			const uint64_t One = Number();
			return One <= Left ? size_t(One) : (Good = false, 0);
		}
		std::string Text()
		{
			const size_t Length = Many();
			std::string Out(reinterpret_cast<const char*>(Data), Length);
			Data += Length;
			Left -= Length;
			return Out;
		}
		Place Corner()
		{
			Place Out;
			Out.X = Signed();
			Out.Y = Signed();
			Out.Z = Signed();
			return Out;
		}
	};

	/// False when the file is not whole; then `Out` is of no use.
	inline bool Read(const uint8_t* Data, size_t Size, All& Out)
	{
		Out = {};
		if (Size < 6 || std::memcmp(Data, "FFBL\1\0", 6)) return false;
		Reader From{Data + 6, Size - 6};
		for (size_t Left = From.Many(); Left && From.Good; --Left) Out.Kinds.push_back(From.Text());
		for (size_t Left = From.Many(); Left && From.Good; --Left)
		{
			Block One;
			One.Kind = From.Byte();
			One.Low = From.Corner();
			One.High = From.Corner();
			if (One.Kind >= Out.Kinds.size() || One.Low.X >= One.High.X || One.Low.Y >= One.High.Y || One.Low.Z >= One.High.Z) return false;
			Out.Blocks.push_back(One);
		}
		for (size_t Left = From.Many(); Left && From.Good; --Left)
		{
			Spot One;
			One.Kind = From.Text();
			One.In = From.Text();
			One.Tier = From.Byte();
			One.At = From.Corner();
			Out.Spots.push_back(One);
		}
		return From.Good && !From.Left;
	}
}
