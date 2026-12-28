/* Targeted fullscreen regression probe using the dual-patched vendored SDL3.
 * Never injects keyboard/touch and never manipulates other processes.
 * SDL_VIDEO_DISPLAY_PRIORITY should name the target connector.
 * MCBE_WINDOW_DISPLAY_ORIGIN must be x,y in SDL logical desktop coordinates.
 */
#include <SDL3/SDL.h>
#include <stdio.h>
#include <stdlib.h>

static void drain(int ms) {
    Uint64 until = SDL_GetTicks() + (Uint64)ms;
    while (SDL_GetTicks() < until) {
        SDL_Event ev;
        while (SDL_PollEvent(&ev)) {
            if (ev.type == SDL_EVENT_QUIT) return;
        }
        SDL_Delay(15);
    }
}

static void report(SDL_Window *w, const char *stage, int cycle) {
    int wlog = 0, hlog = 0, wpix = 0, hpix = 0;
    SDL_GetWindowSize(w, &wlog, &hlog);
    SDL_GetWindowSizeInPixels(w, &wpix, &hpix);
    SDL_DisplayID id = SDL_GetDisplayForWindow(w);
    SDL_Rect rect = { 0, 0, 0, 0 };
    SDL_GetDisplayBounds(id, &rect);
    fprintf(stdout, "cycle=%d stage=%s fullscreen=%d display=%u bounds=%d,%d %dx%d logical=%dx%d pixels=%dx%d\n",
        cycle, stage, (SDL_GetWindowFlags(w) & SDL_WINDOW_FULLSCREEN) != 0,
        (unsigned)id, rect.x, rect.y, rect.w, rect.h, wlog, hlog, wpix, hpix);
    fflush(stdout);
}

int main(int argc, char **argv) {
    int cycles = 4;
    if (argc > 1) cycles = atoi(argv[1]);
    if (cycles < 1 || cycles > 15) return 2;
    const char *spec = SDL_getenv("MCBE_WINDOW_DISPLAY_ORIGIN");
    int x = 0, y = 0;
    char trailing = 0;
    if (!spec || sscanf(spec,"%d,%d%c",&x,&y,&trailing) != 2) {
        fprintf(stderr,"set MCBE_WINDOW_DISPLAY_ORIGIN=x,y\n");
        return 2;
    }
    if (!SDL_Init(SDL_INIT_VIDEO)) {
        fprintf(stderr, "SDL_Init: %s\n", SDL_GetError()); return 2;
    }
    SDL_Window *window = SDL_CreateWindow("Dual SDL3 pinned-output probe",
        900, 600, SDL_WINDOW_RESIZABLE | SDL_WINDOW_HIGH_PIXEL_DENSITY);
    if (!window) {
        fprintf(stderr, "SDL_CreateWindow: %s\n", SDL_GetError()); SDL_Quit(); return 2;
    }
    drain(750);
    report(window, "start", 0);
    int fails = 0;
    for (int i = 1; i <= cycles; ++i) {
        if (!SDL_SetWindowFullscreenMode(window, NULL) ||
            !SDL_SetWindowFullscreen(window, true)) {
            fprintf(stderr,"fullscreen request %d failed: %s\n",i,SDL_GetError());
            ++fails;
            break;
        }
        drain(1400);
        report(window, "enter", i);
        SDL_DisplayID id = SDL_GetDisplayForWindow(window);
        SDL_Rect b = {0,0,0,0};
        SDL_GetDisplayBounds(id,&b);
        int lw=0,lh=0;
        SDL_GetWindowSize(window,&lw,&lh);
        if (!(SDL_GetWindowFlags(window) & SDL_WINDOW_FULLSCREEN) ||
            b.x != x || b.y != y) {
            fprintf(stderr,"FAIL: fullscreen entered wrong output on cycle %d\n",i);
            ++fails;
        }
        if (lw != 1920 || lh != 1200) {
            fprintf(stderr,"FAIL: unexpected fullscreen logical size %dx%d\n",lw,lh);
            ++fails;
        }
        if (!SDL_SetWindowFullscreen(window, false)) {
            fprintf(stderr,"leave fullscreen failed: %s\n",SDL_GetError());
            ++fails; break;
        }
        drain(1100);
        report(window, "leave", i);
        if (SDL_GetWindowFlags(window) & SDL_WINDOW_FULLSCREEN) {
            fprintf(stderr,"FAIL: still fullscreen after leave cycle %d\n",i);
            ++fails;
        }
    }
    SDL_DestroyWindow(window);
    SDL_Quit();
    fprintf(stdout, "PINNED_FULLSCREEN_PROBE: %s cycles=%d failures=%d\n",
        fails ? "FAIL" : "PASS",cycles,fails);
    return fails ? 1 : 0;
}
