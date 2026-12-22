# Decisions: effects and weather

**2026-12-22, weather comes from the tick alone.** `crates/weather` works out the hour, sun, moon, clouds, rain, fog, wind and how wet the ground is from the number of the tick. So every player sees the same rain at the same moment, also after joining late, and nothing is sent or saved. All worlds have the same weather for now: a player must not learn the seed of a world, so telling them apart needs a number of its own in the welcome. Whole numbers only, and a test keeps the result as it is, so that two versions in one world never differ. Other way: the server draws the weather and sends it, which needs a message, a place in the save and a rule for who joins late.

**2026-12-22, a day takes 48 minutes, 36 of them light.** A starting value. Raids can be signed up for at any real hour, so a team can meet both day and night in one raid hour. A world begins on a fair morning, for about a quarter of an hour. It rains about one eighth of the time, never longer than ten minutes on end.

**2026-12-22, weather decides nothing.** It is only seen and heard. Whoever wants rain to matter in the game asks the same crate on the server.

**2026-12-22, films keep their light.** Runs without a person get no weather unless they ask with `-FFWeather=`, so films and measurements stay comparable. With a server the option does nothing.
