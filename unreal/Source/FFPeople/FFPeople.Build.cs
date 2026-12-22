using UnrealBuildTool;

public class FFPeople : ModuleRules
{
	public FFPeople(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "FFLink" });
	}
}
