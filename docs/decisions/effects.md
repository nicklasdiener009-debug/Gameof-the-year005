# Decisions: effects and weather

**2026-12-22, weather comes from the tick alone.** `crates/weather` works out the hour, sun, moon, clouds, rain, fog, wind and how wet the ground is from the number of the tick. So every player sees the same rain at the same moment, also after joining late, and nothing is sent or saved. All worlds have the same weather for now: a player must not learn the seed of a world, so telling them apart needs a number of its own in the welcome. Whole numbers only, and a test keeps the result as it is, so that two versions in one world never differ. Other way: the server draws the weather and sends it, which needs a message, a place in the save and a rule for who joins late.

**2026-12-22, a day takes 48 minutes, 36 of them light.** A starting value. Raids can be signed up for at any real hour, so a team can meet both day and night in one raid hour. A world begins on a fair morning, for about a quarter of an hour. It rains about one eighth of the time, never longer than ten minutes on end.

**2026-12-22, weather decides nothing.** It is only seen and heard. Whoever wants rain to matter in the game asks the same crate on the server.

**2026-12-22, films keep their light.** Runs without a person get no weather unless they ask with `-FFWeather=`, so films and measurements stay comparable. With a server the option does nothing.

**2026-12-22, effects move by themselves on the graphics chip.** A fire, a chimney or a hammer is one copy of a mesh of 6 to 27 loose squares; its material works out from the clock where each of them is. So nothing is reckoned per machine while the game runs, all players see the same puff, and the shader code is text that also runs in a browser, where `preview.py` shows it. Other way: Unreal's own particle system, whose files are binary, made by hand, and cost the processor something for each machine.

**2026-12-22, few large puffs with real smoke in them.** Smoke and fire are 64 moments of a small fluid simulation of our own, stored as what each spot sends on from the light on the right, on the left and above. So a puff is lit by the real sun, and ten large ones look better than fifty small ones and cover less of the picture. Smoke rises above belts and goes; dust stays low and thin, so that goods and fighters are never hidden.

**2026-12-22, rain stops at roofs.** `ff_cover` gives the height of land and buildings around the eye, 64 by 64 squares of half a metre, a few times a second while the game runs. Drops and leaves below it are not drawn. A roof counts as the box around it.

**2026-12-22, no flashes.** Flames change over tenths of a second, a fire that starts takes 1.6 s, and there is no lightning. Sparks are small.

**2026-12-23, the hour and the weather turn the game's one sun.** By day it is the sun where `crates/weather` puts it; by night the same light is a weak blue moon, and the two change over at the horizon, where both give nothing. Cloud and rain dim it, mist and rain thicken the fog, and the fog stops glowing at night. Everything starts from what `Data/light.json` says, and films and measurements, which have no weather, keep that light. To look at one hour: `-FFWeather=hour=0`. Not yet seen in Unreal.

**2026-12-24, in winter the rain falls as snow.** What the weather calls rain is snow while the season's snow lies: the same 1900 pieces fall slowly as flakes, without splashes, and turn back to rain as the snow melts. So winter costs no more than a wet day, and no new mesh, material or number for the weather. Leaves are green until the year turns, more of them fall in autumn, and none once snow lies. Snow still sounds like rain; the sound area owns that.

**2026-12-24, the light follows the season.** While the leaves turn the sun is a little warmer and the haze thicker; while snow lies the sun is paler, bluer and weaker, with less colour in the picture. It is a few numbers on top of the hour's light, four times a second, so it costs nothing. Films keep their late afternoon.
