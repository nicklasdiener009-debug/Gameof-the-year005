#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "FFBody.generated.h"

class UCameraComponent;

/// The player's own eyes. Has no movement of its own: the Rust library says where it is.
UCLASS()
class FFPLAYER_API AFFBody : public APawn
{
	GENERATED_BODY()

public:
	AFFBody();

	UPROPERTY(VisibleAnywhere, Category = "Factory fighter")
	TObjectPtr<UCameraComponent> Camera;
};
