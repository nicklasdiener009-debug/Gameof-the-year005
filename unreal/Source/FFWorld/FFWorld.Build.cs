using UnrealBuildTool;

public class FFWorld : ModuleRules
{
	public FFWorld(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "FFLink" });
		PrivateDependencyModuleNames.AddRange(new[] { "MeshDescription", "StaticMeshDescription" });
	}
}
