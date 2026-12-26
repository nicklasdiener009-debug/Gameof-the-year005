#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/MessageDialog.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "MoviePlayer.h"
#include "Styling/CoreStyle.h"
#include "UObject/UObjectGlobals.h"
#include "Widgets/Images/SThrobber.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

/// What every game needs around it, whatever is in it: a screen while a world loads, and a report when the
/// game ended without being closed.
class FFactoryFighterModule : public FDefaultGameModuleImpl
{
public:
	virtual void StartupModule() override
	{
		// Only for a person at the game, not in the editor or an automatic run.
		if (GIsEditor || IsRunningCommandlet() || FApp::IsUnattended())
		{
			return;
		}
		Loading = FCoreUObjectDelegates::PreLoadMap.AddStatic(&FFactoryFighterModule::Show);
		Report();
		bMarked = FFileHelper::SaveStringToFile(FDateTime::Now().ToString(), *Mark());
	}

	virtual void ShutdownModule() override
	{
		FCoreUObjectDelegates::PreLoadMap.Remove(Loading);
		if (bMarked)
		{
			IFileManager::Get().Delete(*Mark());
		}
	}

private:
	FDelegateHandle Loading;
	bool bMarked = false;

	/// Stands while the game runs. A crash, or a program that was ended from outside, leaves it behind.
	static FString Mark() { return FPaths::ProjectSavedDir() / TEXT("running.txt"); }

	static void Show(const FString&)
	{
		FLoadingScreenAttributes Screen;
		Screen.bAutoCompleteWhenLoadingCompletes = true;
		Screen.MinimumLoadingScreenDisplayTime = 0.5f;
		Screen.WidgetLoadingScreen = SNew(SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("BlackBrush"))
			.HAlign(HAlign_Center)
			.VAlign(VAlign_Center)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 16)
				[
					SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Regular", 28)).Text(FText::FromString(TEXT("Factory fighter")))
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
				[
					SNew(SThrobber)
				]
			];
		GetMoviePlayer()->SetupLoadingScreen(Screen);
	}

	/// Puts the log and the crash files of the last run together, and says where.
	static void Report()
	{
		IFileManager& Files = IFileManager::Get();
		if (!Files.FileExists(*Mark()))
		{
			return;
		}
		const FString Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Reports") / FDateTime::Now().ToString());
		Files.MakeDirectory(*Folder, true);
		// The engine has put the last run's log aside, under the time of this start.
		Copy(FPaths::ProjectLogDir(), TEXT("*-backup-*.log"), Folder);
		const FString Crashes = FPaths::ProjectSavedDir() / TEXT("Crashes");
		TArray<FString> Found;
		Files.FindFiles(Found, *(Crashes / TEXT("*")), false, true);
		if (const FString Newest = Latest(Crashes, Found); !Newest.IsEmpty())
		{
			Copy(Crashes / Newest, TEXT("*"), Folder);
		}
		FMessageDialog::Open(EAppMsgType::Ok, FText::FromString(FString::Printf(
			TEXT("The game did not end properly last time. What it noted is in:\n%s"), *Folder)));
	}

	static FString Latest(const FString& Folder, const TArray<FString>& Names)
	{
		FString Best;
		FDateTime When = FDateTime::MinValue();
		for (const FString& Name : Names)
		{
			const FDateTime Made = IFileManager::Get().GetTimeStamp(*(Folder / Name));
			if (Made > When)
			{
				When = Made;
				Best = Name;
			}
		}
		return Best;
	}

	/// Copies the files of a folder that fit; of the logs only the newest.
	static void Copy(const FString& From, const TCHAR* Pattern, const FString& To)
	{
		TArray<FString> Names;
		IFileManager::Get().FindFiles(Names, *(From / Pattern), true, false);
		if (FString(Pattern) != TEXT("*") && Names.Num())
		{
			Names = {Latest(From, Names)};
		}
		for (const FString& Name : Names)
		{
			IFileManager::Get().Copy(*(To / Name), *(From / Name));
		}
	}
};

IMPLEMENT_PRIMARY_GAME_MODULE(FFactoryFighterModule, FactoryFighter, "FactoryFighter");
