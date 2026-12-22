/* The library that an engine loads holds the running game (ff_client.h), the menus (ff_menus.h)
 * and what stands here: the factories of the running game, ready to draw.
 *
 * The rules of ff_client.h hold for every function that takes an FfClient.
 */
#ifndef FF_GAME_H
#define FF_GAME_H

#include "ff_client.h"
#include "ff_draw.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ff_draw and its two companions are there. */
#define FF_CLIENT_DRAWS 1

/* Once, before the first ff_draw: the marks of all models, as crates/drawing/src/marks.rs explains.
 * The name of a model is the text id of what it shows, such as "hearth"; "belt_leg" stands under
 * belts. What has no model isn't drawn, see ff_draw_missing. Called again, everything comes anew.
 * FF_OK, or FF_BAD_CALL when the text can't be read. */
int32_t ff_draw_models(FfClient *client, const char *marks);

/* What there is to draw now. Call it after every ff_update, once: batches come only when they have
 * changed. Goods are drawn within 80 m of the player. NULL before ff_draw_models.
 * Valid until the next ff_draw, ff_draw_models or ff_close. */
const FfDraw *ff_draw(FfClient *client);

/* Holds a machine this many metres above its place while it is put down or taken away. 0: it
 * stands. Less than 0: it is hidden. */
int32_t ff_draw_raise(FfClient *client, uint32_t entity, float metres);

/* For the log: the text id of something that was built and has no model, each once. NULL: no more.
 * Valid until the next call. */
const char *ff_draw_missing(FfClient *client);

#ifdef __cplusplus
}
#endif
#endif
