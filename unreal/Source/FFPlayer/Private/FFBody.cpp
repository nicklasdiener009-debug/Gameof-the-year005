#include "FFBody.h"

#include "Camera/CameraComponent.h"

AFFBody::AFFBody()
{
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	RootComponent = Camera;
	// 62 degrees from top to bottom on a 16:9 screen.
	Camera->SetFieldOfView(93.8f);
	Camera->bConstrainAspectRatio = false;
	Camera->bUsePawnControlRotation = false;
	bUseControllerRotationYaw = false;
	SetActorEnableCollision(false);
}
