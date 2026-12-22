#include "FFMeasure.h"
#include "Modules/ModuleManager.h"

/// Tests named FactoryFighter.*, and the stopwatch behind -FFMeasure=file. Started by tools/unreal-check.
class FFFTestsModule : public IModuleInterface
{
public:
	virtual void StartupModule() override { Measure.Start(); }
	virtual void ShutdownModule() override { Measure.Stop(); }

private:
	FFFMeasure Measure;
};

IMPLEMENT_MODULE(FFFTestsModule, FFTests)
