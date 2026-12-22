using UnrealBuildTool;

public class FFWorldEditor : ModuleRules
{
	public FFWorldEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "FFWorld" });
		PrivateDependencyModuleNames.AddRange(new[] { "Landscape", "UnrealEd" });
	}
}
