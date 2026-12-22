// What an engine does with the one library: loads it while running, opens a game, plays a
// moment, and draws a menu. Arguments: the library, the folder of the repository.
#include "../../../client-core/include/ff_client.h"
#include "../../../menus/include/ff_menus.h"
#include <chrono>
#include <cstdio>
#include <dlfcn.h>
#include <thread>

#define CHECK(what)                                                     \
    do {                                                                \
        if (!(what)) {                                                  \
            std::fprintf(stderr, "line %d: %s\n", __LINE__, #what);     \
            return 1;                                                   \
        }                                                               \
    } while (0)

#define FETCH(name)                                                     \
    auto name = reinterpret_cast<decltype(&::name)>(dlsym(library, #name)); \
    CHECK(name != nullptr)

int main(int argc, char **argv) {
    CHECK(argc == 3);
    void *library = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (library == nullptr) std::fprintf(stderr, "%s\n", dlerror());
    CHECK(library != nullptr);
    FETCH(ff_version);
    FETCH(ff_open);
    FETCH(ff_update);
    FETCH(ff_frame);
    FETCH(ff_find);
    FETCH(ff_send);
    FETCH(ff_close);
    FETCH(ffm_version);
    FETCH(ffm_open_sample);
    FETCH(ffm_show);
    FETCH(ffm_frame);
    FETCH(ffm_close);
    CHECK(ff_version() == FF_CLIENT_VERSION && ffm_version() == FFM_VERSION);

    char why[200] = "";
    FfOpen how{};
    how.size = sizeof how;
    FfClient *game = ff_open(FF_CLIENT_VERSION, &how, why, sizeof why);
    if (game == nullptr) std::fprintf(stderr, "%s\n", why);
    CHECK(game != nullptr);
    FfmMenus *menus = ffm_open_sample(FFM_VERSION, argv[2]);
    CHECK(menus != nullptr);

    // Both in the same frames, as in the game.
    FfWish walk{};
    walk.size = sizeof walk;
    walk.what = FF_MOVE;
    walk.forward = 127;
    CHECK(ffm_show(menus, "build_menu", 0) == 1);
    double start = 0.0, end = 0.0;
    std::size_t triangles = 0, textures = 0;
    for (int i = 0; i < 300; i++) {
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
        ff_update(game, 16667);
        const FfFrame *f = ff_frame(game);
        CHECK(f != nullptr && f->state != FF_ENDED);
        if (f->state == FF_PLAYING) {
            if (start == 0.0) start = f->me.feet.z;
            end = f->me.feet.z;
            ff_send(game, &walk);
        }
        const FfmPicture *p = ffm_frame(menus, 1280, 720, i / 60.0);
        CHECK(p != nullptr && p->open == 1);
        textures += p->patch_count;
        triangles = 0;
        for (std::size_t n = 0; n < p->part_count; n++) triangles += p->parts[n].index_count / 3;
    }
    CHECK(ff_find(game, FF_MACHINE, "hearth") >= 0);
    std::printf("walked %.1f m, menu of %zu triangles\n", end - start, triangles);
    CHECK(end > start + 1.0 && triangles > 1000 && textures > 0);
    ffm_close(menus);
    ff_close(game);
    return dlclose(library);
}
