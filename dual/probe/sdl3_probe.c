/* Проба: показывает, на какой дисплей Mutter кладёт окно SDL3, и куда уходит fullscreen.
   Нужна для решения «как развести два клиента по DP-4/DP-5» без правки рабочего клиента. */
#include <SDL3/SDL.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    int fs = 0, fsmode = -1, px = -9999, py = -9999, watch = 0;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--fullscreen") == 0) fs = 1;
        else if (strncmp(argv[i], "--fs-mode=", 10) == 0) { fs = 1; fsmode = atoi(argv[i] + 10); }
        else if (strncmp(argv[i], "--pos=", 6) == 0) sscanf(argv[i] + 6, "%d,%d", &px, &py);
        else if (strncmp(argv[i], "--watch=", 8) == 0) watch = atoi(argv[i] + 8);
    }
    int want_audio = 0;
    for (int i = 1; i < argc; i++) if (strcmp(argv[i], "--audio") == 0) want_audio = 1;
    if (want_audio) {
        if (!SDL_Init(SDL_INIT_AUDIO)) { fprintf(stderr, "AudioInit: %s\n", SDL_GetError()); return 1; }
        printf("audiodriver=%s\n", SDL_GetCurrentAudioDriver());
        int n = 0;
        SDL_AudioDeviceID *devs = SDL_GetAudioPlaybackDevices(&n);
        for (int i = 0; i < n; i++) {
            printf("playback[%d] id=%u name=%s\n", i, (unsigned)devs[i],
                   SDL_GetAudioDeviceName(devs[i]));
        }
        if (devs) SDL_free(devs);
        SDL_AudioDeviceID def = SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK;
        printf("default-playback name=%s\n", SDL_GetAudioDeviceName(def));
        SDL_Quit();
        return 0;
    }
    if (!SDL_Init(SDL_INIT_VIDEO)) { fprintf(stderr, "Init: %s\n", SDL_GetError()); return 1; }
    printf("videodriver=%s\n", SDL_GetCurrentVideoDriver());

    int nd = 0;
    SDL_DisplayID *ids = SDL_GetDisplays(&nd);
    for (int i = 0; i < nd; i++) {
        SDL_Rect r; SDL_GetDisplayBounds(ids[i], &r);
        printf("display[%d] id=%u name=%s bounds=%d,%d %dx%d scale=%.3f\n", i, (unsigned)ids[i],
               SDL_GetDisplayName(ids[i]), r.x, r.y, r.w, r.h,
               SDL_GetDisplayContentScale(ids[i]));
    }

    SDL_Window *w = SDL_CreateWindow("sdl3-probe", 800, 600, SDL_WINDOW_RESIZABLE);
    if (!w) { fprintf(stderr, "CreateWindow: %s\n", SDL_GetError()); return 1; }
    for (int i = 0; i < 15; i++) { SDL_PumpEvents(); SDL_Delay(100); }
    printf("after-show: display=%u\n", (unsigned)SDL_GetDisplayForWindow(w));
    SDL_Rect wr; SDL_GetWindowPosition(w, &wr.x, &wr.y); SDL_GetWindowSize(w, &wr.w, &wr.h);
    printf("after-show window pos=%d,%d size=%dx%d\n", wr.x, wr.y, wr.w, wr.h);
    printf("after-show: display=%u (re-read)\n", (unsigned)SDL_GetDisplayForWindow(w));
    int ww, wh; SDL_GetWindowSize(w, &ww, &wh);
    printf("after-show-size=%dx%d\n", ww, wh);

    if (px != -9999) {
        SDL_SetWindowPosition(w, px, py);
        for (int i = 0; i < 8; i++) { SDL_PumpEvents(); SDL_Delay(100); }
        int ax, ay; SDL_GetWindowPosition(w, &ax, &ay);
        printf("after-setpos(%d,%d): pos=%d,%d display=%u\n", px, py, ax, ay,
               (unsigned)SDL_GetDisplayForWindow(w));
    }

    if (fs) {
        if (fsmode >= 0 && fsmode < nd) {
            int nm = 0;
            SDL_DisplayMode **modes = SDL_GetFullscreenDisplayModes(ids[fsmode], &nm);
            printf("modes[%d]=%d first=%dx%d@%.3f\n", fsmode, nm, nm ? modes[0]->w : 0,
                   nm ? modes[0]->h : 0, nm ? modes[0]->refresh_rate : 0.0);
            if (nm) SDL_SetWindowFullscreenMode(w, modes[0]);
            SDL_free(modes);
        }
        SDL_SetWindowFullscreen(w, true);
        for (int i = 0; i < 12; i++) { SDL_PumpEvents(); SDL_Delay(100); }
        SDL_GetWindowSize(w, &ww, &wh);
        int pw = 0, ph = 0;
        SDL_GetWindowSizeInPixels(w, &pw, &ph);
        SDL_Rect b; SDL_GetDisplayBounds(SDL_GetDisplayForWindow(w), &b);
        printf("fullscreen: display=%u logical=%dx%d pixels=%dx%d mode=%dx%d displayBounds=%d,%d %dx%d\n",
               (unsigned)SDL_GetDisplayForWindow(w), ww, wh, pw, ph,
               SDL_GetWindowFullscreenMode(w) ? SDL_GetWindowFullscreenMode(w)->w : 0,
               SDL_GetWindowFullscreenMode(w) ? SDL_GetWindowFullscreenMode(w)->h : 0,
               b.x, b.y, b.w, b.h);
    }
    if (watch > 0) {
        unsigned last = 0; int lw = 0, lh = 0;
        for (int t = 0; t < watch * 5; t++) {
            for (int i = 0; i < 10; i++) { SDL_PumpEvents(); SDL_Delay(20); }
            unsigned d = (unsigned)SDL_GetDisplayForWindow(w);
            SDL_GetWindowSize(w, &ww, &wh);
            if (d != last || ww != lw || wh != lh) {
                printf("t=%.1fs display=%u size=%dx%d\n", t * 0.2, d, ww, wh);
                fflush(stdout); last = d; lw = ww; lh = wh;
            }
        }
    }
    SDL_Delay(300);
    SDL_DestroyWindow(w);
    SDL_Quit();
    return 0;
}
