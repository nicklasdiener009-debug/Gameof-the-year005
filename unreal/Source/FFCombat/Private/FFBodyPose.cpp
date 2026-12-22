#include "FFBodyPose.h"

namespace FFFight
{
	const char* const BoneNames[Bones] = {
		"root", "pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
		"clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "neck_01", "head", "thigh_l", "calf_l", "foot_l",
		"thigh_r", "calf_r", "foot_r"};
	const int Parent[Bones] = {-1, Root, Pelvis, Spine1, Spine2, Spine3, CollarL, ArmL, ForeL, Spine3, CollarR, ArmR,
	                           ForeR, Spine3, Neck, Pelvis, ThighL, ShinL, Pelvis, ThighR, ShinR};

	namespace
	{
		// The middle of each palm, below the guard of the sword.
		constexpr float GripAt[2] = {0.052f, 0.200f};
		constexpr int Collars[2] = {CollarR, CollarL}, Uppers[2] = {ArmR, ArmL}, ForeArms[2] = {ForeR, ForeL}, Hands[2] = {HandR, HandL};
		constexpr int Thighs[2] = {ThighL, ThighR}, Shins[2] = {ShinL, ShinR}, FootBones[2] = {FootL, FootR};

		/// A limb along D that bends round N. Never flips as long as the joint is bent.
		Rot Limb(Vec D, Vec N)
		{
			const Vec X = N.Beside(D).Unit();
			return {X, D, X.Cross(D)};
		}
	}

	void Shape::Limbs()
	{
		const auto Far = [&](int A, int B) { return (Rest[A].P - Rest[B].P).Length(); };
		UpperArm = Far(ArmR, ForeR);
		ForeArm = Far(ForeR, HandR);
		Thigh = Far(ThighR, ShinR);
		Shin = Far(ShinR, FootR);
		const int Chains[4][3] = {{ArmR, ForeR, HandR}, {ArmL, ForeL, HandL}, {ThighR, ShinR, FootR}, {ThighL, ShinL, FootL}};
		for (const auto& C : Chains)
		{
			const Vec A = (Rest[C[1]].P - Rest[C[0]].P).Unit(), B = (Rest[C[2]].P - Rest[C[1]].P).Unit();
			const Vec N = A.Cross(B).Unit();
			Fix[C[0]] = Limb(A, N).Back() * Rest[C[0]].R;
			Fix[C[1]] = Limb(B, N).Back() * Rest[C[1]].R;
		}
	}

	void Shape::Hand(int Side, const Place (&Index)[3], const Place (&Middle)[3], const Place (&Ring)[3],
	                 const Place (&Little)[3], const Place (&Thumb)[3], const Place& Wrist)
	{
		const std::string End = Side == 0 ? "_r" : "_l";
		const Vec Along = (Middle[0].P - Wrist.P).Unit();
		const Vec Across = (Index[0].P - Little[0].P).Beside(Along).Unit();
		const Vec Out = (Middle[2].P - Middle[0].P).Beside(Along).Beside(Across).Unit();
		Palm[Side] = Wrist.R.Back() * Rot{Across, Along, Out};
		PalmAt[Side] = Wrist.Back() * ((Index[0].P + Little[0].P) * 0.5f + Out * 0.028f - Along * 0.012f);

		// a fist closed round the grip
		const Vec Axis = Along.Cross(Out).Unit();
		const auto Close = [&](const char* Name, const Place (&Joints)[3], const float (&Angles)[3], bool IsThumb)
		{
			for (int K = 0; K < 3; ++K)
			{
				const Rot Above = K == 0 ? Wrist.R : Joints[K - 1].R;
				const Vec Round = IsThumb ? Joints[K].R.Y.Cross(Out).Unit() : Axis;
				const Rot Bent = Rot::Round((Joints[K].R.Back() * Round).Unit(), Angles[K] * Pi / 180);
				Fingers.push_back({std::string(Name) + "_0" + std::to_string(K + 1) + End, Above.Back() * Joints[K].R * Bent});
			}
		};
		const float Bend[3] = {62, 78, 48}, ThumbBend[3] = {-8, -34, -42};
		Close("index", Index, Bend, false);
		Close("middle", Middle, Bend, false);
		Close("ring", Ring, Bend, false);
		Close("pinky", Little, Bend, false);
		Close("thumb", Thumb, ThumbBend, true);
	}

	void BodyPose::Reset()
	{
		const Shape& Kept = S;
		Now = Kept.Rest;
		for (int I = 0; I < Bones; ++I) { Local[I] = I == Root ? S.Rest[I] : S.Rest[Parent[I]].Back() * S.Rest[I]; }
		Twist = Hip = Bend = SideBend = Coil = Load = Weight = Drop = Knee[0] = Knee[1] = Spring{};
		Sway = Torso = Nod = ArmShake = Stretch = Drive = Lean = Spring3{};
		Travel = TravelBefore = BladeBefore = Vec{};
		Guard = Tired = Hurt = Walking = Slump = AimYaw = AimSpeed = Air = Limp = OutBy = Room = Roll = 0;
		LeftOn = 1;
		for (int K = 0; K < 2; ++K)
		{
			ArmGood[K] = LegGood[K] = 1;
			Knuckle[K] = HandTurn[K] = Rolls[K] = 0;
			Edges[K] = {0, 0, 1};
			const float Out = K == 0 ? -0.6f : 0.6f;
			Fores[K] = {-Out, 0.3f, 0.7f};
			Pole[K] = {Out, -1, -0.2f};
			Feet[K] = Foot{};
		}
		Fresh = true;
	}

	void BodyPose::Step(const Look& What, const Place& At, float Time)
	{
		W = What;
		Here = At;
		Time = Clamp(Time, 0.001f, 0.05f);
		Clock += Time;
		Landed[0] = Landed[1] = false;

		Travel = Travel.To({W.Speed.X, 0, W.Speed.Z}, Ease(22, Time));
		Walking = Clamp((std::abs(Travel.X) + std::abs(Travel.Z) / (Travel.Z > 0 ? 1.4f : 1.1f)) * 1.6f, 0, 1);
		Guard = Mix(Guard, W.Guarding, Ease(10, Time));
		const float Slow = Ease(5, Time);
		for (int K = 0; K < 2; ++K)
		{
			ArmGood[K] = Mix(ArmGood[K], W.Arms[K], Slow);
			LegGood[K] = Mix(LegGood[K], W.Legs[K], Slow);
		}
		Tired = Mix(Tired, Clamp(1 - W.Breath * 1.4f, 0, 1), Slow);
		Hurt = Mix(Hurt, Clamp(1 - W.Life, 0, 1) * 0.8f, Slow);
		// the strike shows in the whole body: it coils to the side the blow comes from, then unwinds
		const float From = std::sin(W.Side);
		CoilTo = LoadTo = 0;
		if (W.Phase == 1 || (W.Phase == 2 && W.Into < 0.30f)) { CoilTo = From; LoadTo = 1; }
		else if (W.Phase == 2) { CoilTo = -From * 0.7f; LoadTo = -1; }
		SlumpTo = W.Open ? 1 : Clamp((0.30f - W.Breath) * 2.2f, 0, 0.55f);

		Think(Time);

		// hips, spine and legs breathe in the guard; arms, neck and head follow the blade
		const int Count = int(S.Guard.size());
		if (Count > 0)
		{
			const double Picture = std::fmod(Clock * S.GuardRate, double(Count));
			const int A = int(Picture) % Count, B = (A + 1) % Count;
			const float T = float(Picture - int(Picture));
			for (int I = 0; I < Bones; ++I)
			{
				if (I >= CollarL && I <= Head) { continue; }
				const Place &P = S.Guard[A][I], &Q = S.Guard[B][I];
				Local[I] = {Rot::Of(P.R.ToQuat().To(Q.R.ToQuat(), T)), P.P.To(Q.P, T)};
			}
		}
		for (int I = 0; I < Bones; ++I) { Now[I] = I == Root ? Local[I] : Now[Parent[I]] * Local[I]; }

		Place Goal[2] = {Now[FootL], Now[FootR]};
		Walk(Goal, Time);
		Limp = Mix(Limp, Walking > 0.05f ? Walking * [&]
		{
			const float OnLeft = Clamp(0.5f + (Goal[1].P.Y - Goal[0].P.Y) * 9, 0, 1);
			return (1 - LegGood[0]) * OnLeft + (1 - LegGood[1]) * (1 - OnLeft);
		}() : 0, Ease(14, Time));
		Hips(Time);
		HeadAndNeck();
		HoldOut(Time);
		Hold(Time);
		Edge(Time);
		Fresh = false;
		Leg(0, Goal[0]);
		Leg(1, Goal[1]);
	}

	void BodyPose::Think(float Time)
	{
		const Vec M = (W.Hand - Vec{0, 1.4f, 0}) * 1.3f + W.Blade * 0.55f;
		// the same for where the hands are going: hips and chest answer to that, the blade comes after
		float Yaw = std::atan2(W.Aim.X, W.Aim.Z);
		if (W.Aim.Z < 0 && std::abs(W.Aim.X) < 0.5f) { Yaw *= std::abs(W.Aim.X) * 2; } // up and back: no side
		const Vec A = Vec{std::sin(Yaw * 0.62f), 0, std::cos(Yaw * 0.62f)} * 0.56f + W.Aim * 0.55f;
		// the 0.35 keeps the angle calm when the blade stands upright or passes the middle
		const float Want = std::atan2(M.X, std::max(M.Z, -0.1f) + 0.35f), To = std::atan2(A.X, std::max(A.Z, -0.1f) + 0.35f);
		if (Fresh) { AimYaw = To; }
		AimSpeed = Mix(AimSpeed, Clamp((To - AimYaw) / std::max(Time, 0.004f), -9, 9), Ease(28, Time));
		AimYaw = To;
		const float Lead = Clamp(To + AimSpeed * 0.075f, -1.35f, 1.35f);
		const Vec Start = (Travel - TravelBefore) / std::max(Time, 0.004f);
		TravelBefore = Travel;
		const Vec Go = Vec{Clamp(Start.X * 0.010f, -0.09f, 0.09f), 0, Clamp(Start.Z * 0.010f, -0.09f, 0.09f)} + Travel * 0.012f;
		const Vec PushIn = Vec{-Sign(AimSpeed) * 0.02f, 0, 0.075f} * (Smooth(3, 10, W.BladeSpeed) * (1 - Guard));
		const float High = Clamp(M.Y, -1.2f, 1.2f);

		const int Count = std::max(1, int(std::ceil(Time / 0.009f)));
		const float H = Time / Count;
		for (int I = 0; I < Count; ++I)
		{
			Twist.Go(Clamp((Want * 0.45f + Lead * 0.55f) * 0.80f + Coil.At * 0.34f, -1.15f, 1.15f), 17, 0.80f, H);
			Hip.Go(Clamp(Lead * 0.58f + Coil.At * 0.42f, -0.95f, 0.95f), 19, 0.78f, H);
			Bend.Go(Clamp(-High * 0.26f + 0.05f, -0.22f, 0.40f), 12, 0.9f, H);
			SideBend.Go(Clamp(-Want * 0.13f, -0.14f, 0.14f), 10, 0.9f, H);
			Coil.Go(CoilTo, 13, 0.85f, H);
			Load.Go(LoadTo, 12, 0.75f, H);
			Slump = Toward(Slump, SlumpTo, H * (SlumpTo > Slump ? 3.5f : 2.2f));
			Drive.Go(PushIn, 110, 17, H);
			Lean.Go(Go, 120, 16, H);
			Weight.Go(Standing() * 0.035f, 13, 0.9f, H);
			Drop.Go(Apart() * 0.10f + std::min(Travel.Length(), 2.5f) * 0.012f, 12, 0.8f, H);
			// a pushed body sways before it finds its balance
			Sway.Go({}, 34, 6.2f, H);
			Torso.Go({}, 95, 10, H);
			Nod.Go({}, 150, 11, H);
			ArmShake.Go({}, 900, 24, H);
			Stretch.Go({}, 100, 20, H);
			for (Spring& K : Knee)
			{
				K.Speed += (-K.At * 60 - K.Speed * 9) * H;
				K.At += K.Speed * H;
			}
		}
		Sway.At = Sway.At.AtMost(0.34f);
		Torso.At = Torso.At.AtMost(0.75f);
		Nod.At = Nod.At.AtMost(0.85f);
		ArmShake.At = ArmShake.At.AtMost(0.05f);
		for (Spring& K : Knee) { K.At = Clamp(K.At, -0.1f, 0.9f); }
		LeftOn = Toward(LeftOn, ArmGood[0] > 0.55f ? 1.f : 0.f, Time * 2.5f);
		Air = std::fmod(Air + Time * Mix(1.5f, 5.2f, std::max(Tired, Hurt * 0.6f)), Whole);
	}

	void BodyPose::Hips(float)
	{
		const float Breathe = std::sin(Air), Fatigue = std::max(Tired * 0.8f, Hurt);
		const float BadL = 1 - LegGood[0], BadR = 1 - LegGood[1];
		Vec Shift = Sway.At + Stretch.At * 0.6f;
		Shift.Y = 0.015f - 0.05f * std::abs(Hip.At) - 0.07f * Clamp(Bend.At, 0, 1) - 0.03f * Guard - 0.03f * Fatigue - Limp * 0.11f;
		Shift.Y -= Sway.At.Length() * 0.22f + (Knee[0].At + Knee[1].At) * 0.16f;
		Shift.X += (BadR - BadL) * 0.05f * (1 - Walking * 0.5f); // weight on the good leg
		Shift += Vec{W.Blade.X, 0, W.Blade.Z} * 0.03f - Vec{0, 0, Room} + Drive.At + Lean.At * 0.35f + Vec{Coil.At * 0.03f, 0, -0.10f * Load.At};
		Shift.X += Weight.At;
		Shift.Y -= Drop.At + 0.045f * std::abs(Load.At) + 0.09f * Slump;
		const Vec Tilt{Sway.At.Z * 0.5f, 0, -Sway.At.X * 0.5f + (BadL - BadR) * (0.05f + Limp * 0.12f) + (Knee[1].At - Knee[0].At) * 0.12f};
		const Vec Throw{Drive.At.Z * 0.9f + Lean.At.Z * 1.1f - Load.At * 0.10f + Slump * 0.10f, 0, -Drive.At.X * 0.8f - Lean.At.X * 1.1f};
		Place& P = Now[Pelvis];
		P.P += Shift;
		P.R = Rot::By(Tilt + Torso.At * 0.22f + Throw) * Rot::Round(Up, Hip.At) * P.R;

		// the spine takes the rest of the turn, and bends with high and low cuts
		const float Rest = Twist.At - Hip.At * 0.35f;
		const float Hunch = Fatigue * 0.16f + Slump * 0.55f + Breathe * 0.012f * (1 + Fatigue * 2.5f);
		const float Share[3] = {0.24f, 0.32f, 0.44f};
		for (int K = 0; K < 3; ++K)
		{
			const int I = Spine1 + K;
			const float Part = Share[K];
			Place G = Now[Parent[I]] * Local[I];
			const Vec Over{(Bend.At + Hunch) * Part, 0, (SideBend.At + (BadR - BadL) * 0.05f) * Part};
			G.R = Rot::By(Torso.At * (Part * 0.8f) + Over) * Rot::Round(Up, Rest * Part) * G.R;
			Now[I] = G;
		}
	}

	void BodyPose::HeadAndNeck()
	{
		// they turn back to the enemy, whatever the chest does
		const Quat Chest = (Now[Spine3].R * S.Rest[Spine3].R.Back()).ToQuat();
		const Quat Ahead = (Rot::Round(Up, Clamp(Hip.At * 0.15f, -0.1f, 0.1f)) * Rot::Round({1, 0, 0}, 0.05f)).ToQuat();
		Now[Neck] = Now[Spine3] * Local[Neck];
		Now[Neck].R = Rot::By(Nod.At * 0.45f) * Rot::Of(Chest.To(Ahead, 0.5f)) * S.Rest[Neck].R;
		Now[Head] = Now[Neck] * Local[Head];
		Now[Head].R = Rot::By(Nod.At + Vec{std::sin(Air) * 0.01f + Slump * 0.45f, 0, 0}) * Rot::Of(Chest.To(Ahead, 0.90f)) * S.Rest[Head].R;
	}

	void BodyPose::HoldOut(float Time)
	{
		// a low point brings the grip into the belly: hold the whole sword a little further out
		const Vec Tall = (Now[Neck].P - Now[Spine1].P).Unit();
		float Need = 0;
		for (const float Along : {0.05f, 0.13f, 0.20f, 0.27f})
		{
			const Vec Q = W.Hand - W.Blade * Along;
			const float H = Clamp((Q - Now[Spine1].P).Dot(Tall) / 0.48f, -0.25f, 1.1f);
			if (H > 1.05f) { continue; }
			const Vec C = Now[Spine1].P + Tall * (H * 0.48f);
			const float Deep = Mix(0.215f, 0.235f, Clamp(H, 0, 1)); // the chest in armour, and a hand
			const float Wide = Clamp(std::abs(Q.X - C.X) / 0.21f, 0, 1);
			Need = std::max(Need, Deep * std::sqrt(1 - Wide * Wide) - (Q.Z - C.Z));
		}
		for (int Side = 0; Side < 2; ++Side)
		{
			// nor may a hand end up at its own shoulder: no arm folds that far
			const Vec Off = W.Hand - W.Blade * GripAt[Side] - Now[Spine3] * Local[Collars[Side]] * Local[Uppers[Side]].P;
			const float Flat = Off.X * Off.X + Off.Y * Off.Y;
			Need = std::max(Need, std::sqrt(std::max(0.f, 0.22f * 0.22f - Flat)) - Off.Z);
		}
		Room = Mix(Room, Clamp((Need + Room) * 0.6f, 0, 0.09f), Ease(14, Time)); // hips and chest make room first
		Need = Clamp(Need, 0, 0.16f);
		OutBy = Fresh ? Need : Mix(OutBy, Need, Ease(24, Time));
		ShownHand = W.Hand + ArmShake.At + Vec{0, 0, OutBy};
	}

	void BodyPose::Knuckles(int Side, Vec Fore, float Time)
	{
		// Where the knuckles point, round the handle. Start with the blade straight up and the knuckles forward, and tip
		// that over to the blade: no jump anywhere the blade can go. The forearm turns it by up to 155 degrees.
		const Vec B = W.Blade;
		const Vec Front = (Now[Spine3].R * S.Rest[Spine3].R.Back()).Z;
		const float Yaw = std::atan2(Front.X, Front.Z) * 0.7f;
		const Vec Base = Rot::Between(Up, B) * Vec{std::sin(Yaw), 0, std::cos(Yaw)};
		const Vec Y = Fore.Beside(B);
		const float L = Y.Length();
		float Want = 0;
		if (L > 0.02f)
		{
			Want = AngleRound(Base, Y / L, B);
			// keep turning the same way through the half turn; change side only when clearly past it
			if (!Fresh) { Want += Whole * std::round((Knuckle[Side] - Want) / Whole); }
			if (std::abs(Want) > 3.7f) { Want -= Whole * Sign(Want); }
			Want = Clamp(Want, -2.7f, 2.7f) * Smooth(0.05f, 0.40f, L);
		}
		if (Fresh) { Knuckle[Side] = Want; }
		Knuckle[Side] += Clamp((Want - Knuckle[Side]) * Ease(18, Time), -9 * Time, 9 * Time);
		Edges[Side] = Rot::Round(B, Knuckle[Side]) * Base;
	}

	Rot BodyPose::Grip(int Side, Vec Fore) const
	{
		// fingers point where the forearm points, as far as the handle allows; it may lie diagonal in the palm
		const Vec B = W.Blade, Y = Rot::Round(B, Roll * 0.55f) * Edges[Side];
		const float D = Clamp((Pi / 2 - std::acos(Clamp(Fore.Dot(B), -1, 1))) * 0.70f, -0.40f, 0.95f);
		const Vec X = B * std::cos(D) - Y * std::sin(D), Y2 = Y * std::cos(D) + B * std::sin(D), Z = X.Cross(Y2);
		return {X, Y2, Side == 0 ? Z : -Z};
	}

	void BodyPose::Hold(float Time)
	{
		const Rot Chest = Now[Spine3].R * S.Rest[Spine3].R.Back();
		const float Fatigue = std::max(Tired * 0.8f, Hurt), Breathe = std::sin(Air), Reach = S.UpperArm + S.ForeArm;
		for (int Side = 0; Side < 2; ++Side)
		{
			const int Collar = Collars[Side], Upper = Uppers[Side], Fore = ForeArms[Side], Hand = Hands[Side];
			const float Out = Side == 0 ? -1.f : 1.f, Bad = 1 - ArmGood[1 - Side];
			const float Free = Side == 0 ? 0 : 1 - LeftOn; // a spent left arm lets go
			Vec Target = ShownHand - W.Blade * GripAt[Side];

			// the shoulder follows the hand forward and up, and sags when the arm is hurt
			Place C = Now[Spine3] * Local[Collar];
			const Vec To = Target - C * Local[Upper].P;
			const float Far = Clamp((To.Length() - 0.38f) / 0.22f, 0, 1) * (1 - Free);
			const float Lift = Clamp(To.Unit().Y, -0.4f, 1) * 0.30f * Far - Bad * 0.22f - Fatigue * 0.05f + Breathe * 0.018f * (1 + 2 * Fatigue);
			C.R = Rot::Round(Chest.Y, -Out * Far * 0.42f) * Rot::Round(Chest.Z, Out * Lift) * C.R;
			Now[Collar] = C;
			const Vec Shoulder = C * Local[Upper].P;

			// the elbow points down and out, higher when the hand is high
			const float High = Smooth(-0.10f, 0.35f, Target.Y - Shoulder.Y);
			const float Across = Clamp((Chest.Back() * (Target - Shoulder)).X * -Out / 0.4f, 0, 1);
			Vec P{Out * Mix(0.55f, 1.05f, High), Mix(-1.0f, -0.50f, High), Mix(-0.25f, 0.15f, High) + Across * 0.55f};
			P.X = Mix(P.X, Out * 0.55f, Across * (1 - High));
			P = Chest * P.Unit();
			P = Pole[Side] = Fresh ? P : Pole[Side].To(P, Ease(22, Time));
			if (Free > 0)
			{
				const Vec Hang = Shoulder + Chest * Vec{0.10f, -0.50f, 0.06f} - Torso.At * 0.05f - Vec{Sway.At.X, 0, Sway.At.Z} * 0.4f;
				Target = Target.To(Hang, Smooth(0, 1, Free));
			}

			// the wrist by the last forearm, then once more by the one found
			Vec F = Fores[Side], Elbow, Wrist, Hinge, Bow, Aim;
			Rot Held;
			const Rot PalmBack = S.Palm[Side].Back();
			Knuckles(Side, F, Time);
			for (int Again = 0; Again < 2; ++Again)
			{
				if (Free < 1) { Held = Grip(Side, F) * PalmBack; }
				if (Free > 0)
				{
					// fingers down, palm to the thigh
					const Rot Hanging = Chest * Rot{{0, 0, 1}, {0, -1, 0}, Vec{-1, 0, 0} * Out} * PalmBack;
					Held = Free >= 1 ? Hanging : Rot::Of(Held.ToQuat().To(Hanging.ToQuat(), Smooth(0, 1, Free)));
				}
				Wrist = Target - Held * S.PalmAt[Side];
				Vec D = Wrist - Shoulder;
				float Long = D.Length();
				const float Over = std::max(0.f, Long - Reach * 0.992f);
				D = D.Unit();
				if (Again == 1)
				{
					Miss[Side] = Over;
					if (Over > 0 && Free <= 0) { Stretch.Speed += D * (Over * 220 * Time); } // lean after a far hand
				}
				if (Over > 0) { Wrist = Shoulder + D * (Reach * 0.992f); }
				Long = Clamp(Long, 0.16f, Reach * 0.992f);
				const float Cos = (S.UpperArm * S.UpperArm + Long * Long - S.ForeArm * S.ForeArm) / (2 * S.UpperArm * Long);
				const auto Bent = [&](Vec O)
				{
					Hinge = O.Cross(D); // also right for a straight arm
					Elbow = Shoulder + (D * Cos + O * std::sqrt(std::max(0.f, 1 - Cos * Cos))) * S.UpperArm;
				};
				Vec O;
				for (int Try = 0; Try < 3; ++Try)
				{
					O = P.Beside(D).Unit();
					Bent(O);
					const Vec Q = Chest.Back() * (Elbow - Now[Spine2].P); // the chest as an upright oval
					const float Inside = std::hypot(Q.X / 0.24f, (Q.Z - 0.01f) / 0.20f);
					if (Inside > 1 || Q.Y > 0.36f) { break; }
					P += Chest * Vec{Out * 0.5f, 0, 0.25f} * (1.2f - Inside);
				}
				if (!Fresh)
				{
					// an arm that reaches where its elbow points could swing round at once; it takes its time
					const Vec Last = (Rot::Between(Chest * Aims[Side], D) * (Chest * Bows[Side])).Beside(D).Unit();
					O = Rot::Round(D, Clamp(AngleRound(Last, O, D), -12 * Time, 12 * Time)) * Last;
					Bent(O);
				}
				Bow = O;
				Aim = D;
				F = (Wrist - Elbow).Unit();
			}
			Now[Upper] = {Limb((Elbow - Shoulder).Unit(), Hinge) * S.Fix[Upper], Shoulder};
			Rot Lower = Limb(F, Hinge) * S.Fix[Fore];
			// part of the hand's roll goes into the forearm
			Quat Q = (Held * (Lower * Local[Hand].R).Back()).ToQuat();
			if (Q.W < 0) { Q = -Q; }
			float Rolled = 2 * std::atan2(Vec{Q.X, Q.Y, Q.Z}.Dot(F), Q.W);
			if (!Fresh) { Rolled += Whole * std::round((HandTurn[Side] - Rolled) / Whole); } // stay on the same side of the half turn
			if (std::abs(Rolled) > 4) { Rolled -= Whole * Sign(Rolled); }
			HandTurn[Side] = Rolled;
			const float Wanted = Clamp(Rolled, -2.6f, 2.6f) * 0.65f;
			Rolls[Side] = Fresh ? Wanted : Toward(Rolls[Side], Wanted, 16 * Time);
			Lower = Rot::Round(F, Rolls[Side]) * Lower;
			Now[Fore] = {Lower, Elbow};
			Now[Hand] = {Held, Wrist};
			Fores[Side] = F;
			Bows[Side] = Chest.Back() * Bow;
			Aims[Side] = Chest.Back() * Aim;
		}
	}

	void BodyPose::Edge(float Time)
	{
		// the edge as the right hand holds it, turned towards the way of the cut
		const Vec B = W.Blade, Natural = Edges[0];
		const Vec Moves = BladeBefore.Length() > 0 ? ((B - BladeBefore) / Time).Beside(B) : Vec{};
		BladeBefore = B;
		const float Fast = Moves.Length();
		float Goal = 0;
		if (Fast > 0.8f)
		{
			float Angle = AngleRound(Natural, Moves, B);
			Angle += Angle > Pi / 2 ? -Pi : Angle < -Pi / 2 ? Pi : 0; // both edges cut
			if (std::abs(Angle) > 1.35f && Sign(Angle) != Sign(Roll) && std::abs(Roll) > 0.2f) { Angle = Sign(Roll) * 1.35f; }
			Goal = Clamp(Angle, -1.3f, 1.3f) * Smooth(0.8f, 4, Fast);
		}
		Roll += Clamp((Goal - Roll) * Ease(Fast > 2 ? 16.f : 6.f, Time), -9 * Time, 9 * Time);
		const Vec Leading = (Rot::Round(B, Roll) * Natural).Beside(B).Unit();
		Sword = {{B.Cross(Leading), B, Leading}, ShownHand};
	}

	/// Which foot carries the body: 1 the left, -1 the right, 0 both.
	float BodyPose::Standing() const { return float(Feet[1].T >= 0) - float(Feet[0].T >= 0); }

	/// How much further apart the feet are than in the guard.
	float BodyPose::Apart() const
	{
		if (!Feet[0].Known || !Feet[1].Known) { return 0; }
		const Vec D = Feet[0].At - Feet[1].At;
		return Clamp(std::hypot(D.X, D.Z) - 0.40f, 0, 0.6f);
	}

	void BodyPose::Walk(Place (&Goal)[2], float Time)
	{
		// Every step comes from the real movement: a foot stands still until the body has moved away from it, then swings
		// to where the body will be. So starts, stops and turns need no recordings of their own.
		const Place Back = Here.Back();
		const float Yaw = std::atan2(Here.R.Z.X, Here.R.Z.Z);
		const Vec V = Here.R * Travel;
		const float Speed = std::hypot(V.X, V.Z), Fast = Clamp(Speed / 2.4f, 0, 1);
		Vec Home[2];
		float Off[2];
		for (int K = 0; K < 2; ++K)
		{
			Home[K] = Here * (Goal[K].P + Vec{Sway.At.X, 0, Sway.At.Z} * 1.25f);
			Foot& F = Feet[K];
			if (!F.Known || Fresh || (F.At - Home[K]).Length() > 1.4f)
			{
				F = Foot{};
				F.Known = true;
				F.At = F.From = Home[K];
				F.Yaw = F.FromYaw = Yaw;
			}
			const Vec D = Home[K] - F.At;
			// while moving only being left behind counts; standing, any distance does
			const float Behind = (D.X * V.X + D.Z * V.Z) / std::max(Speed, 0.01f);
			Off[K] = Mix(std::hypot(D.X, D.Z), Behind, Smooth(0.15f, 0.7f, Speed)) + std::abs(Turn(F.Yaw, Yaw)) * 0.20f;
			if (F.T < 0) { F.Rested += Time; }
		}
		const int First = Off[0] >= Off[1] ? 0 : 1;
		for (const int K : {First, 1 - First})
		{
			Foot& F = Feet[K];
			const Foot& Other = Feet[1 - K];
			if (F.T >= 0 || (Other.T >= 0 && Other.T < Mix(1.0f, 0.86f, Fast))) { continue; }
			if (Off[K] > Mix(0.085f, 0.05f, Fast) && F.Rested > 0.05f)
			{
				F.T = F.Rested = 0;
				F.From = F.At;
				F.FromYaw = F.Yaw;
			}
		}
		for (int K = 0; K < 2; ++K)
		{
			const Place A = Goal[K];
			Foot& F = Feet[K];
			const float Bad = 1 - LegGood[K], BadOther = 1 - LegGood[1 - K], Ground = Home[K].Y;
			if (F.T >= 0)
			{
				const float Long = Mix(0.27f, 0.19f, Fast) * (1 - 0.3f * BadOther) * (1 + 0.25f * Bad); // a hurt leg carries only shortly
				F.T = std::min(1.f, F.T + Time / Long);
				Vec To = Home[K] + (V * ((1 - F.T) * Long + Long * 0.55f)).AtMost(0.42f);
				To.Y = Ground;
				const float T = F.T, U = T * T * T * (T * (T * 6 - 15) + 10), Way = std::hypot(To.X - F.From.X, To.Z - F.From.Z);
				F.At = F.From.To(To, U);
				F.At.Y = Ground + std::sin(Pi * std::pow(T, 0.85f)) * Clamp(0.025f + Way * 0.11f, 0.03f, 0.10f) * (1 - Bad * 0.7f);
				F.Yaw = F.FromYaw + Turn(F.FromYaw, Yaw) * U;
				// the heel leaves first and lands first, more so in long steps
				const float Lifts = std::sin(Whole * T) * (T < 0.5f ? 0.9f : 0.35f) * Clamp(Way * 1.1f, 0.1f, 0.6f) * Sign(Travel.Z + 0.3f);
				F.Roll = Mix(F.Roll, Lifts, Ease(30, Time));
				if (T >= 1)
				{
					F.T = -1;
					F.At = To;
					Landed[K] = true;
				}
			}
			else
			{
				F.At.Y = Mix(F.At.Y, Ground, Ease(20, Time));
				// a foot left behind rolls over its ball before it lifts
				const float Behind = (Back * Home[K]).Z - (Back * F.At).Z;
				F.Roll = Mix(F.Roll, Clamp((Behind - 0.10f) * 1.7f, 0, 0.6f), Ease(18, Time));
			}
			// feet turn with the hips on the ball, the rear one most, and its heel comes up in a cut
			const float Pivot = Hip.At * (K == 0 ? 0.18f : 0.42f);
			const float Heel = F.Roll + (K == 1 ? Clamp(Hip.At * 0.55f, 0, 0.32f) : Clamp(-Hip.At * 0.25f, 0, 0.12f)) + (Bad > 0.1f && Speed < 0.3f ? Bad * 0.35f : 0);
			const Rot Flat = Rot::Round(Up, Turn(Yaw, F.Yaw));
			const Vec At = Back * F.At;
			Vec Toes = A.R * (S.Rest[FootBones[K]].R.Back() * Vec{0, 0, 1});
			Toes = (Flat * Vec{Toes.X, 0, Toes.Z}).Unit();
			const Vec Side = Up.Cross(Toes).Unit(), Middle = At + Toes * 0.135f - Vec{0, std::min(At.Y, 0.08f), 0}; // the ball stays where it is
			const Rot Move = (Heel > 0 ? Rot::Round(Side, Heel) : Rot{}) * Rot::Round(Up, Pivot);
			Goal[K] = {Move * Flat * A.R, Middle + Move * (At - Middle)};
			if (Heel < 0) { Goal[K].R = Rot::Round(Side, Heel) * Goal[K].R; } // toes up before landing
			Goal[K].P.Y = std::max(Goal[K].P.Y, 0.07f);
			F.BallAt = Here * Middle;
		}
	}

	void BodyPose::Leg(int Side, Place Goal)
	{
		const int Upper = Thighs[Side], Lower = Shins[Side], End = FootBones[Side];
		const float Out = Side == 0 ? 1.f : -1.f, Reach = (S.Thigh + S.Shin) * 0.996f;
		const Vec From = Now[Pelvis] * Local[Upper].P;
		Vec D = Goal.P - From;
		const float Long = std::min(D.Length(), Reach);
		D = D.Unit();
		Goal.P = From + D * Long; // the heel lifts instead of the leg stretching
		const Vec Toes = Goal.R * (S.Rest[End].R.Back() * Vec{0, 0, 1});
		const Vec P = Vec{Toes.X * 0.7f + Out * 0.18f - Out * Knee[Side].At * 0.8f, 0, std::max(0.25f, Toes.Z)}.Unit();
		const Vec O = P.Beside(D).Unit();
		const float Cos = (S.Thigh * S.Thigh + Long * Long - S.Shin * S.Shin) / (2 * S.Thigh * Long);
		const Vec At = From + (D * Cos + O * std::sqrt(std::max(0.f, 1 - Cos * Cos))) * S.Thigh;
		const Vec A = (At - From).Unit(), B = (Goal.P - At).Unit();
		const Vec Hinge = O.Cross(D);
		Now[Upper] = {Limb(A, Hinge) * S.Fix[Upper], From};
		Now[Lower] = {Limb(B, Hinge) * S.Fix[Lower], At};
		Now[End] = Goal;
	}

	void BodyPose::Push(int Part, Vec Way, float Strength)
	{
		const float N = Strength, Out = Part == 3 || Part == 5 ? 1.f : -1.f;
		const Vec Flat{Way.X, 0, Way.Z}, Fall = Up.Cross(Way); // away from the blow
		switch (Part)
		{
		case 0:
			Nod.Speed += Fall * (13 * N) + Vec{0, Way.X * 7 * N, 0};
			Torso.Speed += Fall * (2.5f * N);
			Sway.Speed += Flat * (0.9f * N);
			break;
		case 1:
			Torso.Speed += Fall * (5 * N) + Vec{0, Way.X * 5 * N, 0};
			Nod.Speed -= Fall * (5 * N);
			Sway.Speed += Flat * (1.9f * N);
			break;
		case 2:
			Torso.Speed -= Fall * (4.5f * N);
			Nod.Speed -= Fall * (3 * N);
			Sway.Speed += Flat * (1.7f * N);
			Knee[0].Speed += 1.2f * N;
			Knee[1].Speed += 1.2f * N;
			break;
		case 3:
		case 4:
			Torso.Speed += Fall * (1.8f * N) + Vec{0, -Way.Z * Out * 7 * N, 0};
			ArmShake.Speed += Way * (1.5f * N);
			Sway.Speed += Flat * (0.9f * N);
			break;
		case 5:
		case 6:
			Knee[Part - 5].Speed += 6.5f * N;
			Torso.Speed += Vec{1.5f, 0, Out * -2.5f} * N;
			Sway.Speed += Vec{Out * 0.7f, 0, 0.3f} * N + Flat * (0.4f * N);
			break;
		default:
			break;
		}
	}

	void BodyPose::Shake(Vec Way, float Strength)
	{
		ArmShake.Speed += Way * (1.1f * Strength);
		Torso.Speed += (Up.Cross(Way) * 1.4f + Vec{0, Way.X * 2.4f, 0}) * Strength;
		Nod.Speed += Vec{-0.8f, Way.X * 0.6f, 0} * Strength;
		Sway.Speed += Vec{Way.X, 0, Way.Z} * (0.45f * Strength);
	}
}
