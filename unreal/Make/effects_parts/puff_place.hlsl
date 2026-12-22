// Where in smoke.png the puff finds itself: two moments that follow each other, and the way between them.
//
// Corner -1 to 1, Old and Side from puff.hlsl. Gives the first place; NextX, NextY the second, Between the share.
float Moment = min(63.0 * pow(Old, 0.65), 62.99);
float First = floor(Moment);
Between = Moment - First;
float Next = min(First + 1.0, 63.0);
// A little inside its square, so that nothing of the neighbours is seen in the distance.
float2 In = (float2(Corner.x * Side, -Corner.y) * 0.48 + 0.5) / 8.0;
NextX = In.x + fmod(Next, 8.0) / 8.0;
NextY = In.y + floor(Next / 8.0) / 8.0;
return float3(In + float2(fmod(First, 8.0), floor(First / 8.0)) / 8.0, 0.0);
