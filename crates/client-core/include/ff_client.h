/* The client core for engines that don't speak Rust. See docs/plan/INTERFACES.md section 6.
 *
 * Once a frame: ff_send what the player wants, ff_update with the time that has passed,
 * then read ff_frame. Nothing here waits for the network, and nothing calls back.
 *
 * Rules:
 * - A handle is used by one thread at a time.
 * - What you pass in is only read during the call. You never free anything of ours, and
 *   we never keep or free anything of yours.
 * - Pointers in a frame are valid until the next ff_update or ff_close of that handle.
 * - Handles may be NULL: then nothing happens, and the answer is 0, NULL or FF_BAD_CALL.
 * - Places are x east, y up, z north. Turns go clockwise from north.
 * - Texts are UTF-8 and end with a zero.
 * - Structs that begin with `size` can grow at their end: set it to sizeof before the call.
 *   All others change only together with FF_CLIENT_VERSION.
 */
#ifndef FF_CLIENT_H
#define FF_CLIENT_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define FF_CLIENT_VERSION 1

typedef struct FfClient FfClient;

/* How to start. Without an address it is a small made-up land without a server. */
typedef struct FfOpen {
    uint32_t size;
    uint32_t team;
    const char *address; /* "host:port#fingerprint", as the server prints it, or NULL */
    const char *name;    /* of the player */
    const char *token;   /* a secret of at least 16 letters that proves who the player is; keep it */
} FfOpen;

/* A place in millimetres, exactly as in the simulation. */
typedef struct FfPos { int32_t x, y, z; } FfPos;
/* A place to draw at, in metres. */
typedef struct FfPoint { double x, y, z; } FfPoint;
typedef struct FfPort { uint32_t entity; uint32_t port; } FfPort;
/* item is -1 for an empty slot. */
typedef struct FfStack { int32_t item; uint32_t amount; } FfStack;

/* What a number stands for. Numbers are the same for everybody with the same content. */
enum { FF_ITEM = 1, FF_RECIPE = 2, FF_MACHINE = 3, FF_TRANSPORT = 4, FF_STRUCTURE = 5, FF_RESOURCE = 6, FF_UNLOCK = 8 };

/* What a player can wish. In brackets: the fields of FfWish that count. */
enum {
    FF_MOVE = 1,         /* right, forward, turn, jump, sprint; holds until the next one */
    FF_PLACE = 2,        /* list (machine, transport or structure), id, pos, turn in quarters */
    FF_PLACE_LINE = 3,   /* id (transport), from, to, via, via_count */
    FF_REMOVE = 4,       /* entity */
    FF_SET_RECIPE = 5,   /* entity, id (recipe, or -1 for none) */
    FF_SET_SWITCH = 6,   /* entity, on */
    FF_TAKE = 7,         /* entity, id (item), amount */
    FF_PUT = 8,          /* entity, id (item), amount */
    FF_MINE = 9,         /* id (ore place) */
    FF_CRAFT = 10,       /* id (recipe), amount */
    FF_GIVE_FOR_UNLOCK = 11, /* id (unlock), item, amount */
    FF_GIVE_FOR_STAGE = 12,  /* id (item), amount */
    FF_SELL = 13,        /* entity (a market hall), id (item), amount */
    FF_BUY = 14          /* entity (a market hall), id (item), amount */
};

typedef struct FfWish {
    uint32_t size;
    uint32_t what;
    int32_t right, forward; /* -127 to 127 */
    uint32_t turn;          /* 1/65536 of a turn for FF_MOVE, 0 to 3 for FF_PLACE */
    uint32_t jump, sprint, on; /* 0 or 1 */
    uint32_t entity;
    uint32_t list;
    int32_t id;
    uint32_t amount;
    FfPos pos;
    FfPort from, to;
    const FfPos *via; /* may be NULL when via_count is 0 */
    size_t via_count;
    int32_t item;     /* only FF_GIVE_FOR_UNLOCK */
} FfWish;

/* Answers of ff_can and ff_machine, and FfNote.why. */
enum {
    FF_OK = 0,
    FF_NO_SUCH_THING = 1, FF_TOO_FAR = 2, FF_NOT_YOURS = 3, FF_NOT_UNLOCKED = 4, FF_NOT_ENOUGH_ITEMS = 5,
    FF_NO_ROOM = 6, FF_BLOCKED = 7, FF_PORT_TAKEN = 8, FF_WRONG_PORT = 9, FF_TOO_LONG = 10, FF_TOO_STEEP = 11,
    FF_ACROSS_SITES = 12, FF_NOT_POSSIBLE_HERE = 13, FF_BUSY = 14, FF_NOT_IN_GAME = 15, FF_INVALID = 16,
    FF_BAD_CALL = -1 /* a NULL handle, a wrong size, or a mistake inside the library */
};

/* FF_PLAYING: body, bag and what is near have arrived. */
enum { FF_CONNECTING = 0, FF_PLAYING = 1, FF_ENDED = 2 };
/* FfBody.moving is a sum of these. */
enum { FF_WALKS = 1, FF_SPRINTS = 2, FF_IN_AIR = 4 };

typedef struct FfMe {
    int64_t player; /* -1 until the server has let us in */
    FfPoint feet;   /* where to draw them now */
    FfPoint speed;  /* metres per second */
    FfPos pos;      /* in the simulation, at the end of the last step */
    uint32_t turn;
    uint32_t on_ground;
} FfMe;

/* Somebody else. */
typedef struct FfBody {
    uint32_t player;
    uint32_t turn;
    uint32_t moving;
    uint32_t reserved;
    FfPoint feet;
} FfBody;

/* Something that came into sight or was just built. */
typedef struct FfBuilt {
    uint32_t entity;
    uint32_t team;
    uint32_t list; /* FF_MACHINE, FF_STRUCTURE or FF_TRANSPORT */
    int32_t id;
    uint32_t turn; /* quarters */
    FfPos pos;     /* the middle of the floor */
    FfPort from, to;     /* only lines */
    const FfPos *points; /* only lines: the whole way, both ends included; else NULL */
    size_t point_count;  /* 0 for everything that is no line */
} FfBuilt;

enum {
    FF_DONE = 1,      /* number */
    FF_REFUSED = 2,   /* number, why */
    FF_JOINED = 3,    /* player, text (the name) */
    FF_LEFT = 4,      /* player */
    FF_WAS_PLACED = 5,  /* entity, player */
    FF_WAS_REMOVED = 6, /* entity, player */
    FF_GOT_ITEMS = 7, /* item, amount */
    FF_CRAFTED = 8,   /* item, amount */
    FF_UNLOCKED = 9,  /* item (the number of the unlock) */
    FF_STAGE_REACHED = 10, /* item (the number of the stage) */
    FF_FINISHED = 11
};

typedef struct FfNote {
    uint32_t what;
    uint32_t number; /* what ff_send gave */
    int32_t why;
    uint32_t player;
    uint32_t entity;
    int32_t item;
    uint32_t amount;
    uint32_t reserved;
    const char *text; /* or NULL */
} FfNote;

/* What there is to draw. Grows only at its end; `size` says how much is there. */
typedef struct FfFrame {
    uint32_t size;
    int32_t state;     /* FF_CONNECTING, FF_PLAYING, FF_ENDED */
    const char *ended; /* why, for a person to read; NULL while it goes on */
    FfMe me;
    const FfBody *bodies;
    size_t body_count;
    const FfBuilt *built; /* since the last ff_update; `gone` comes before `built` */
    size_t built_count;
    const uint32_t *gone;
    size_t gone_count;
    const FfNote *notes; /* since the last ff_update, in order */
    size_t note_count;
    const FfStack *slots; /* the whole own bag */
    size_t slot_count;
    uint64_t tick;        /* of 50 ms, that is drawn of all factories */
    float tick_part;      /* 0 to 1: the way to the next one */
    uint32_t reserved;
} FfFrame;

/* What a machine is doing, or the first thing that keeps it from working. */
enum {
    FF_RESTS = 0, /* nothing to do by itself: chests, splitters, engines nobody needs now */
    FF_RUNS = 1, FF_WAITS_FOR_INPUT = 2, FF_OUTPUT_FULL = 3, FF_NO_POWER = 4, FF_SWITCHED_OFF = 5, FF_NO_RECIPE = 6
};

/* A machine, chest, splitter, merger or gearbox. */
typedef struct FfNearMachine {
    uint32_t entity;
    uint32_t state;
    int32_t progress; /* 0 to 1000, -1 when it isn't working */
    uint32_t power;   /* percent */
    int32_t recipe;   /* -1 for none */
    uint32_t first_store, store_count; /* its part of FfNear.stores */
} FfNearMachine;

/* Goods that lie behind an opening: an ingredient, fuel or product. Several can share an
 * opening. A chest shows at each exit what leaves next. */
typedef struct FfNearStore {
    uint32_t port; /* place in the list of ports; 255 when no belt reaches it */
    int32_t item;
    uint32_t amount;
    uint32_t most; /* that can lie there; 0 when that depends on what else is inside */
} FfNearStore;

typedef struct FfNearBelt {
    uint32_t entity;
    uint32_t first_good, good_count; /* its part of FfNear.goods, from its end to its start */
    float length; /* metres, along FfBuilt.points */
} FfNearBelt;

/* Lies along + (along_next - along) * tick_part metres behind the start of its belt. It
 * gets on at 0 and is gone in the tick in which it reaches `length`. */
typedef struct FfNearGood {
    int32_t item;
    float along, along_next;
} FfNearGood;

/* The factories around a place, all at the same tick. The tables change only with `tick`
 * and when a player does something, so it is enough to hand them on once a tick, and to
 * move the goods in between by FfFrame.tick_part. */
typedef struct FfNear {
    uint32_t size;
    uint32_t waiting; /* so many sites stand still, because they are sent again */
    uint64_t tick;
    float tick_part;
    uint32_t reserved;
    const FfNearMachine *machines;
    size_t machine_count;
    const FfNearStore *stores;
    size_t store_count;
    const FfNearBelt *belts;
    size_t belt_count;
    const FfNearGood *goods;
    size_t good_count;
} FfNear;

typedef struct FfMachine {
    int32_t recipe;   /* -1 for none */
    uint32_t on;
    int32_t progress; /* 0 to 1000, -1 when it isn't working */
    uint32_t power;   /* percent */
    uint32_t state;   /* FF_RUNS and so on */
} FfMachine;

typedef struct FfOnBelt {
    int32_t item;
    float along; /* 0 at the start of the belt, 1 at its end */
} FfOnBelt;

/* The FF_CLIENT_VERSION the library was built with. */
uint32_t ff_version(void);

/* `version` is FF_CLIENT_VERSION. Gives NULL when it can't start, and writes the reason
 * into `why` (may be NULL). Connecting goes on in the background, see FfFrame.state. */
FfClient *ff_open(uint32_t version, const FfOpen *how, char *why, size_t why_size);
/* Says goodbye and frees the handle. Everything it gave out is invalid afterwards. */
void ff_close(FfClient *client);

/* Queues a wish. Gives the number that FF_DONE or FF_REFUSED will carry; 0 for FF_MOVE
 * and for a wish that can't be read. */
uint32_t ff_send(FfClient *client, const FfWish *wish);
/* Would it succeed right now? Writes up to `room` parts of the cost and their number. */
int32_t ff_can(FfClient *client, const FfWish *wish, FfStack *cost, size_t room, size_t *count);

/* Lets time pass, once a frame. */
void ff_update(FfClient *client, uint64_t microseconds);
const FfFrame *ff_frame(FfClient *client);

/* Every machine and belt of the own team that reaches into the ball around `middle`.
 * Valid until the next ff_near, ff_update or ff_close. */
const FfNear *ff_near(FfClient *client, const FfPoint *middle, double metres);

/* A machine, chest or junction, and up to `room` stacks of what is inside. */
int32_t ff_machine(FfClient *client, uint32_t entity, FfMachine *machine, FfStack *inside, size_t room, size_t *count);
/* The items on a belt right now, from its end to its start. Writes up to `room` and gives
 * how many there are. */
size_t ff_belt(FfClient *client, uint32_t entity, FfOnBelt *items, size_t room);

/* Height of the land in millimetres. */
int32_t ff_height(FfClient *client, int32_t x, int32_t z);
/* The number behind a text id such as "belt_1", or -1. */
int32_t ff_find(FfClient *client, uint32_t list, const char *id);
/* Writes the text id behind a number, cut to `size`. Gives its full length, 0 if unknown. */
size_t ff_name(FfClient *client, uint32_t list, int32_t number, char *text, size_t size);

#ifdef __cplusplus
}
#endif
#endif
