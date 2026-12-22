#pragma once
// Places and turns: from the simulation and from our models to Unreal. Plain C++, so that
// it is tested without the engine (unreal/Make/test_make.py).
//
// Unreal here: X north, Y east, Z up, centimetres, from the middle of the map.
// Simulation:  x east, y up, z north, millimetres; turns clockwise from north.
// Models:      x east, y up, z south, metres (glTF).
#include <cmath>
#include <cstdint>

namespace FFPlace
{
	struct Cm { double X, Y, Z; };

	inline Cm FromMillimetres(double x, double y, double z) { return {z / 10.0, x / 10.0, y / 10.0}; }
	inline Cm FromMetres(double x, double y, double z) { return {z * 100.0, x * 100.0, y * 100.0}; }
	inline Cm FromModel(double x, double y, double z) { return {-z * 100.0, x * 100.0, y * 100.0}; }

	/// The forge yard's middle.
	inline Cm Yard() { return FromMillimetres(1769600, 114000, 2040000); }

	/// 1/65536 of a turn to degrees of yaw, and back.
	inline double Yaw(uint32_t Turn) { return (Turn & 0xffff) * (360.0 / 65536.0); }
	inline uint32_t Turn(double Yaw) { return uint32_t(int64_t(std::llround(Yaw * (65536.0 / 360.0))) & 0xffff); }

	/// The axis and sign for something that turns around the x or z axis of its model.
	struct Spin { Cm Axis; double Sign; };
	inline Spin FromModelAxis(char Axis)
	{
		return Axis == 'x' ? Spin{{0, 1, 0}, -1.0} : Axis == 'z' ? Spin{{1, 0, 0}, 1.0} : Spin{{0, 0, 1}, -1.0};
	}
}
