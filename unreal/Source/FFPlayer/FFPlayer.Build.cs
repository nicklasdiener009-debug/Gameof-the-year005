using UnrealBuildTool;

public class FFPlayer : ModuleRules
{
	public FFPlayer(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "FFLink" });
		PrivateDependencyModuleNames.AddRange(new[] { "InputCore", "Json" });
	}
}
