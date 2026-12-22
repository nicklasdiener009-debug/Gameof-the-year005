// Plays as an engine would: draws the land, builds two chests and a belt between them only by
// looking and clicking, and watches goods move. Exit code 0 when all went well.
#include "../../include/ff_client.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <map>
#include <memory>
#include <string>
#include <vector>

#define CHECK(what)                                                   \
    do {                                                              \
        if (!(what)) {                                                \
            std::fprintf(stderr, "line %d: %s\n", __LINE__, #what);   \
            return 1;                                                 \
        }                                                             \
    } while (false)

namespace {

struct Close {
    void operator()(FfClient *client) const { ff_close(client); }
};
using Client = std::unique_ptr<FfClient, Close>;

struct Thing {
    uint32_t list;
    int32_t id;
    FfPos pos;
    uint32_t turn;
    std::vector<FfPos> way;
};

// What an engine keeps: everything built, by entity.
std::map<uint32_t, Thing> world;

// One frame. Gives the entity that was built, or 0.
uint32_t frame(FfClient *client) {
    ff_update(client, 16667);
    const FfFrame *f = ff_frame(client);
    uint32_t newest = 0;
    for (size_t i = 0; i < f->gone_count; i++) world.erase(f->gone[i]);
    for (size_t i = 0; i < f->built_count; i++) {
        const FfBuilt &b = f->built[i];
        world[b.entity] = {b.list, b.id, b.pos, b.turn, {b.points, b.points + b.point_count}};
        newest = b.entity;
    }
    return newest;
}

const FfBuildable *find(FfClient *client, const char *key) {
    const FfCatalogue *c = ff_catalogue(client);
    for (size_t i = 0; i < c->buildable_count; i++)
        if (std::strcmp(c->buildables[i].key, key) == 0) return &c->buildables[i];
    return nullptr;
}

// An opening of something that stands unturned, in metres.
FfPoint opening(const Thing &thing, const FfOpening &o) {
    return {(thing.pos.x + o.pos.x) / 1000.0, (thing.pos.y + o.pos.y) / 1000.0, (thing.pos.z + o.pos.z) / 1000.0};
}

// Looks at a place from 4 m away on the side `way` and 3 m above it.
const FfLook *look_at(FfClient *client, FfPoint at, FfPos way) {
    const FfPoint eye = {at.x + 4.0 * way.x, at.y + 3.0, at.z + 4.0 * way.z};
    const FfPoint direction = {at.x - eye.x, at.y - eye.y, at.z - eye.z};
    return ff_look(client, &eye, &direction);
}

double length(const std::vector<FfPos> &way) {
    double sum = 0;
    for (size_t i = 1; i < way.size(); i++)
        sum += std::hypot(way[i].x - way[i - 1].x, way[i].y - way[i - 1].y, way[i].z - way[i - 1].z) / 1000.0;
    return sum;
}

int play() {
    char why[200] = "";
    FfOpen how = {};
    how.size = sizeof how;
    Client owner(ff_open(FF_CLIENT_VERSION, &how, why, sizeof why));
    if (!owner) std::fprintf(stderr, "%s\n", why);
    CHECK(owner);
    FfClient *client = owner.get();
    frame(client);
    CHECK(ff_frame(client)->state == FF_PLAYING);

    // The land under the own feet, from its triangles.
    const FfLand *land = ff_land(client);
    const FfPoint feet = ff_frame(client)->me.feet;
    const double x = feet.x - land->corner, z = feet.z - land->corner;
    const FfTile *tile = ff_tile(client, static_cast<uint32_t>(x / FF_TILE), static_cast<uint32_t>(z / FF_TILE));
    CHECK(tile != nullptr);
    const size_t column = static_cast<size_t>(std::fmod(x, FF_TILE) / 2.0);
    const size_t row = static_cast<size_t>(std::fmod(z, FF_TILE) / 2.0);
    CHECK(std::fabs(tile->heights[row * FF_HEIGHTS + column] - feet.y) < 1.0);
    CHECK(land->ore_count > 0 && ff_tile(client, land->tiles, 0) == nullptr);

    // Two chests.
    const FfBuildable *chest = find(client, "chest"), *belt = find(client, "belt_1");
    CHECK(chest != nullptr && belt != nullptr && chest->unlocked && belt->sort == FF_BELT);
    CHECK(ff_hold(client, chest->list, chest->id) == 1);
    uint32_t ends[2] = {0, 0};
    for (int i = 0; i < 2; i++) {
        const FfPoint eye = {feet.x, feet.y + 6.0, feet.z + 6.0 + 9.0 * i}, down = {0, -1, 0};
        const FfLook *look = ff_look(client, &eye, &down);
        CHECK(look->hit && look->entity == 0 && look->ghost == FF_GHOST_BLOCK && look->id == chest->id);
        CHECK(look->ready && look->why == FF_OK && look->cost_count == chest->cost_count);
        const FfPos ghost = look->pos;
        CHECK(ff_click(client) != 0);
        ends[i] = frame(client);
        CHECK(ends[i] != 0 && world[ends[i]].pos.z == ghost.z);
        look = ff_look(client, &eye, &down);
        CHECK(look->entity == ends[i]);
    }

    // The belt: first the way out of one, then the way into the other.
    const FfOpening *out = nullptr, *in = nullptr;
    for (size_t i = 0; i < chest->port_count; i++) (chest->ports[i].out ? out : in) = &chest->ports[i];
    CHECK(out != nullptr && in != nullptr);
    CHECK(ff_hold(client, belt->list, belt->id) == 1);
    const FfLook *look = look_at(client, opening(world[ends[0]], *out), out->way);
    CHECK(look->ghost == FF_GHOST_LINE && look->from.entity == ends[0] && !look->ready && look->point_count == 1);
    CHECK(ff_click(client) == 0);
    look = look_at(client, opening(world[ends[1]], *in), in->way);
    CHECK(look->to.entity == ends[1] && look->ready && look->why == FF_OK);
    CHECK(look->point_count >= 2 && look->cost_count > 0);
    const uint32_t number = ff_click(client);
    CHECK(number != 0);
    const uint32_t line = frame(client);
    CHECK(line != 0 && world[line].list == FF_TRANSPORT && world[line].way.size() >= 2);
    bool done = false;
    for (size_t i = 0; i < ff_frame(client)->note_count; i++) {
        const FfNote &note = ff_frame(client)->notes[i];
        done = done || (note.what == FF_DONE && note.number == number);
    }
    CHECK(done);
    CHECK(ff_back(client) == 0);

    // Five planks ride from one chest to the other.
    FfWish put = {};
    put.size = sizeof put;
    put.what = FF_PUT;
    put.entity = ends[0];
    put.id = ff_find(client, FF_ITEM, "plank");
    put.amount = 5;
    CHECK(ff_send(client, &put) != 0);
    size_t before = 0, most = 0;
    double first = 0;
    uint64_t tick = 0;
    for (int i = 0; i < 6000; i++) {
        frame(client);
        const FfNear *near = ff_near(client, &ff_frame(client)->me.feet, 100.0);
        CHECK(near->size == sizeof(FfNear) && near->machine_count == 2 && near->belt_count == 1);
        CHECK(near->tick >= tick && near->tick == ff_frame(client)->tick && near->waiting == 0);
        tick = near->tick;
        const FfNearBelt &b = near->belts[0];
        CHECK(b.entity == line && std::fabs(b.length - length(world[line].way)) < 0.001);
        for (uint32_t g = b.first_good; g < b.first_good + b.good_count; g++) {
            const FfNearGood &good = near->goods[g];
            const double at = good.along + (good.along_next - good.along) * near->tick_part;
            CHECK(good.item == put.id && at >= 0 && at <= b.length);
            // The first one never goes back, until it is gone and the next is first.
            if (g == b.first_good && b.good_count == before) CHECK(at >= first);
            if (g == b.first_good) first = at;
        }
        before = b.good_count;
        if (before > most) most = before;
        const FfNearMachine &last = near->machines[1];
        CHECK(last.entity == ends[1] && last.state == FF_RESTS);
        if (last.store_count == 1 && near->stores[last.first_store].amount == 5) {
            CHECK(i > 60 && near->store_count == 1 && most > 1);
            CHECK(b.good_count == 0);
            std::puts("an engine in C++ can build and watch");
            return 0;
        }
    }
    std::fputs("the goods never arrived\n", stderr);
    return 1;
}

} // namespace

int main() { return play(); }
