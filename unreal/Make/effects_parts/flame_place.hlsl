// Where in fire.png a flame finds itself. As puff_place.hlsl, but the last moment goes over into the first,
// and only the middle of each square is used, because a flame is narrow.
float First = floor(min(Moment, 63.99));
Between = Moment - First;
float Next = fmod(First + 1.0, 64.0);
float2 In = float2(Corner.x * Side * 0.27 + 0.5, 0.5 - Corner.y * 0.48) / 8.0;
NextX = In.x + fmod(Next, 8.0) / 8.0;
NextY = In.y + floor(Next / 8.0) / 8.0;
return float3(In + float2(fmod(First, 8.0), floor(First / 8.0)) / 8.0, 0.0);
