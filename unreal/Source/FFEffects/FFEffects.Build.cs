using UnrealBuildTool;

/// Rain, leaves and the light on smoke. Which machine smokes is in FFFactory.
public class FFEffects : ModuleRules
{
	public FFEffects(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "FFLink" });
		PrivateDependencyModuleNames.Add("RHI");
	}
}
