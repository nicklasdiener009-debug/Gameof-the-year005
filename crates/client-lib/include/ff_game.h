/* The library that an engine loads holds the running game (ff_client.h), the menus (ff_menus.h)
 * and what stands here: the factories of the running game, ready to draw.
 *
 * The rules of ff_client.h hold for every function that takes an FfClient.
 */
#ifndef FF_GAME_H
#define FF_GAME_H

#include "ff_client.h"
#include "ff_draw.h"
#include "ff_menus.h"
#include "ff_weather.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Builds something around the player before the first picture, to film or to test. Only without a
 * server, right after ff_open. `text` is JSON; everything outside of "yard" is ignored:
 *   {"yard": {"ahead": 45, "steps": [
 *     {"build": "chest", "as": "ore", "east": -3, "north": 1, "up": 0, "turn": 0},
 *     {"build": "hearth", "as": "hearth", "east": -3, "north": 8},
 *     {"line": "belt_1", "from": "ore.1", "to": "hearth.0"},
 *     {"recipe": "iron_bar", "in": "hearth"},
 *     {"put": "iron_ore", "in": "ore", "amount": 300},
 *     {"go": true, "east": 6, "north": 0}]}}
 * Metres from the player's feet, and `up` from the ground; `turn` in quarters. "ore.1" is an opening:
 * its place in the content's list, from 0. "go" walks straight there, because a wish is refused from too far away.
 * Every step is an ordinary wish and can be refused as such;
 * what has been built before that stays. In the end the game runs `ahead` seconds.
 * ff_draw shows what was built, but it isn't told in FfFrame.built.
 * FF_OK, or FF_BAD_CALL, and then `why` (may be NULL) says for a person what is wrong. */
int32_t ff_prepare(FfClient *client, const char *text, char *why, size_t why_size);

/* ff_draw and its two companions are there. */
#define FF_CLIENT_DRAWS 1

/* Once, before the first ff_draw: the marks of all models, as crates/drawing/src/marks.rs explains.
 * The name of a model is the text id of what it shows, such as "hearth"; "belt_leg" stands under
 * belts. What has no model isn't drawn, see ff_draw_missing. Called again, everything comes anew.
 * FF_OK, or FF_BAD_CALL when the text can't be read. */
int32_t ff_draw_models(FfClient *client, const char *marks);

/* What there is to draw now. Call it after every ff_update, once: batches come only when they have
 * changed. What is near comes at once, far squares spread over several pictures. Goods are drawn
 * within 80 m of the player. NULL before ff_draw_models.
 * Valid until the next ff_draw, ff_draw_models or ff_close. */
const FfDraw *ff_draw(FfClient *client);

/* Holds a machine this many metres above its place while it is put down or taken away. 0: it
 * stands. Less than 0: it is hidden. */
int32_t ff_draw_raise(FfClient *client, uint32_t entity, float metres);

/* For the log: the text id of something that was built and has no model, each once. NULL: no more.
 * Valid until the next call. */
const char *ff_draw_missing(FfClient *client);

/* The menus of ff_menus.h on the running game: what they show is asked from `client`, what is
 * clicked is sent to it, and why something was refused they show by themselves. Everything else
 * goes as ff_menus.h says. Close them before the client, and use both from the same thread.
 * NULL when `version` is not FFM_VERSION. */
FfmMenus *ffm_open_game(uint32_t version, FfClient *client);

/* Sound. Two handles, because two threads need them: FfSound belongs to the thread of the game,
 * FfSpeaker to the one that fills the sound card. Neither waits for the other.
 * All sounds are made when it opens, which takes about a second: open it beside loading. */
typedef struct FfSound FfSound;
typedef struct FfSpeaker FfSpeaker;

typedef struct FfHears {
    uint32_t size;
    float seconds; /* since the last call */
    FfPoint eye;   /* metres, as everywhere */
    float turn;    /* where it looks, radians clockwise from north */
    float wind, night; /* 0 to 1 each */
    float all, people, factory, around, menus; /* volumes, 0 to 1 each */
} FfHears;

/* NULL when it can't be made. Close both. */
FfSound *ff_sound_open(FfSpeaker **speaker);

/* Once a picture, after ff_update and ff_draw. FF_OK or FF_BAD_CALL. */
int32_t ff_sound_hear(FfSound *sound, FfClient *client, const FfHears *now);

/* Something that only the engine knows of, such as "menu_press" or "swing_axe"; the names are in
 * crates/sound/data/sounds.json. `at` NULL: not at a place. `strength` 1 is usual.
 * FF_OK, FF_NO_SUCH_THING or FF_BAD_CALL. */
int32_t ff_sound_play(FfSound *sound, const char *name, const FfPoint *at, float strength);

/* The next samples at 48,000 a second, left and right in turn: 2 * frames numbers. Never waits. */
void ff_speaker_fill(FfSpeaker *speaker, float *samples, uint32_t frames);

void ff_sound_close(FfSound *sound);
/* Only when the sound card has stopped asking. */
void ff_speaker_close(FfSpeaker *speaker);

/* The sky at the moment that is drawn. It comes from the tick alone, so every player has the same.
 * Set `out->size` first. `held` is NULL in the game. For films it holds something still, or lets days pass faster:
 * "hour=18.5,rain=0.6" or "from=5,speed=60"; it knows hour, from, speed, cloud, rain, fog,
 * wind, wind_to and wet. FF_OK or FF_BAD_CALL. */
int32_t ff_weather(FfClient *client, const char *held, FfWeather *out);

/* What keeps the rain off around a place: `cells` by `cells` squares of `cell` millimetres, at most 128, from the
 * south-west corner on. `heights` gets the highest roof or land in the middle of each, in metres above nought: first
 * the southernmost row, each from west to east. For the eye only; the game's rules don't know it. */
typedef struct FfCover {
    uint32_t size;
    int32_t east, north; /* the south-west corner in millimetres */
    int32_t cell;
    uint32_t cells;
    float trees; /* comes back: the share of it that is forest */
} FfCover;

/* Fill in everything but `trees` first. Buildings count from the first ff_draw on. FF_OK or FF_BAD_CALL. */
int32_t ff_cover(FfClient *client, FfCover *about, float *heights);

#ifdef __cplusplus
}
#endif
#endif
