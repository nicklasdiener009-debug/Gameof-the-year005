#pragma once
// The body of a fighter, worked out from the blade: hips and spine carry the strike, both hands hold the sword, a
// foot stands still until the body has left it behind, hits push. It only shows what the rules decided and never
// changes them. Plain C++, tested without the engine (unreal/Make/test_body.py).
#include <array>
#include <string>
#include <vector>

#include "FFBodyMath.h"

namespace FFFight
{
	enum Bone
	{
		Root, Pelvis, Spine1, Spine2, Spine3, CollarL, ArmL, ForeL, HandL, CollarR, ArmR, ForeR, HandR,
		Neck, Head, ThighL, ShinL, FootL, ThighR, ShinR, FootR, Bones
	};
	extern const char* const BoneNames[Bones];
	extern const int Parent[Bones];

	/// A finger that closes round the grip, by its name in the skeleton.
	struct Finger { std::string Name; Rot Local; };

	/// The body at rest and standing in guard, once for all fighters.
	struct Shape
	{
		std::array<Place, Bones> Rest;                 // where every bone is at rest, in the model
		std::vector<std::array<Place, Bones>> Guard;   // the breathing guard, each bone beside its parent
		float GuardRate = 30;                          // pictures of it a second
		std::vector<Finger> Fingers;
		float UpperArm = 0, ForeArm = 0, Thigh = 0, Shin = 0;
		std::array<Rot, Bones> Fix;                    // from the direction of a limb to its bone
		std::array<Rot, 2> Palm;                       // right, left: fingers along y, out of the palm z
		std::array<Vec, 2> PalmAt;

		/// Rest and Guard must be there. `Joint` gives the resting place of a finger's bone by name.
		template <class F> void Prepare(F Joint);
		void Limbs();
		void Hand(int Side, const Place (&Index)[3], const Place (&Middle)[3], const Place (&Ring)[3],
		          const Place (&Little)[3], const Place (&Thumb)[3], const Place& Wrist);
	};

	/// What the rules say about one fighter in this picture. In the space of the body: from between the feet, looking along z.
	struct Look
	{
		Vec Hand, Blade{0, 0.6f, 0.8f}, Aim{0, 0.6f, 0.8f}; // the guard of the sword, where the blade points and is going
		float BladeSpeed = 0;                                // m/s at the tip
		Vec Speed;                                           // of the body
		float Breath = 1, Life = 1;                          // 1 is full
		float Arms[2] = {1, 1}, Legs[2] = {1, 1};            // left, right: 1 is unhurt
		bool Guarding = false, Open = false;
		int Phase = 0;                                       // as in the rules: 1 winds up, 2 strikes
		float Side = 0;                                      // where on the clock the strike comes from
		float Into = 0;                                      // how much of the strike is over, 0 to 1
	};

	class BodyPose
	{
	public:
		explicit BodyPose(const Shape& InShape) : S(InShape) { Reset(); }

		void Reset();
		/// One picture later. `At` is where the body stands in the world, in metres, y up.
		void Step(const Look& What, const Place& At, float Time);
		/// A blow against a part, as numbered in the rules, in the space of the body. Strength about 1.
		void Push(int Part, Vec Way, float Strength);
		/// Blades met.
		void Shake(Vec Way, float Strength);

		/// Every bone in the space of the body.
		std::array<Place, Bones> Now;
		/// The sword as it is drawn: along y the blade, z the leading edge.
		Place Sword;
		/// How far each hand is from its place on the grip: right, left.
		float Miss[2] = {0, 0};
		/// Feet that came down in this step: left, right.
		bool Landed[2] = {false, false};
		Vec Ball(int Side) const { return Feet[Side].BallAt; }
		bool Stands(int Side) const { return Feet[Side].T < 0; }

	private:
		struct Foot
		{
			bool Known = false;
			Vec At, From, BallAt;
			float Yaw = 0, FromYaw = 0, T = -1, Roll = 0, Rested = 0;
		};
		void Think(float Time);
		void Hips(float Time);
		void HeadAndNeck();
		void HoldOut(float Time);
		void Hold(float Time);
		void Knuckles(int Side, Vec Fore, float Time);
		Rot Grip(int Side, Vec Fore) const;
		void Edge(float Time);
		void Walk(Place (&Goal)[2], float Time);
		void Leg(int Side, Place Goal);
		float Standing() const;
		float Apart() const;

		const Shape& S;
		Look W;
		Place Here;
		std::array<Place, Bones> Local;
		double Clock = 0;
		bool Fresh = true;
		// eased numbers of what the rules say
		Vec Travel, TravelBefore;
		float Guard = 0, Tired = 0, Hurt = 0, ArmGood[2] = {1, 1}, LegGood[2] = {1, 1}, Walking = 0;
		// weight
		Spring Twist, Hip, Bend, SideBend, Coil, Load, Weight, Drop, Knee[2];
		Spring3 Sway, Torso, Nod, ArmShake, Stretch, Drive, Lean;
		float Slump = 0, AimYaw = 0, AimSpeed = 0, LeftOn = 1, Air = 0, Limp = 0;
		float CoilTo = 0, LoadTo = 0, SlumpTo = 0;
		// hands
		float OutBy = 0, Room = 0, Roll = 0, Knuckle[2] = {0, 0}, HandTurn[2] = {0, 0}, Rolls[2] = {0, 0};
		Vec Fores[2], Bows[2], Aims[2], Edges[2], Pole[2], BladeBefore;
		Vec ShownHand;
		Foot Feet[2];
	};

	template <class F> void Shape::Prepare(F Joint)
	{
		Limbs();
		for (int Side = 0; Side < 2; ++Side)
		{
			const std::string End = Side == 0 ? "_r" : "_l";
			Place Of[5][3];
			const char* const Names[5] = {"index", "middle", "ring", "pinky", "thumb"};
			for (int N = 0; N < 5; ++N)
			{
				for (int K = 0; K < 3; ++K) { Of[N][K] = Joint(std::string(Names[N]) + "_0" + std::to_string(K + 1) + End); }
			}
			Hand(Side, Of[0], Of[1], Of[2], Of[3], Of[4], Rest[Side == 0 ? HandR : HandL]);
		}
	}
}
