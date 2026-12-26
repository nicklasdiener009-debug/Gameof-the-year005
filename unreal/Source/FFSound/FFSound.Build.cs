using UnrealBuildTool;

/// Hands what crates/sound mixes to the sound card. No sound files, no sound assets.
public class FFSound : ModuleRules
{
	public FFSound(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "AudioMixer", "FFLink" });
		// The plugin AudioCapture brings the microphones of each system.
		PrivateDependencyModuleNames.AddRange(new[] { "AudioCaptureCore", "AudioCapture" });
	}
}
