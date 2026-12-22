using UnrealBuildTool;

public class FFFactory : ModuleRules
{
	public FFFactory(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "FFLink" });
	}
}
