/*
 * lrbench: time a libretro core running one game, with no frontend in the way.
 * Loads the core with dlopen, loads the game, runs WARM frames untimed, then times RUN frames of retro_run().
 * Prints: <fps> <load seconds> <core fps from av_info>. Exit 2 if the core refuses the game.
 * Video and audio callbacks discard their data; input reports nothing pressed; core options take their defaults
 * except those passed as KEY=VALUE arguments after the frame counts.
 * API: libretro.h (https://github.com/libretro/RetroArch/blob/master/libretro-common/include/libretro.h)
 * Build: gcc -O2 -Wall -I/usr/include/libretro-common -o lrbench lrbench.c -ldl
 * Usage: lrbench core.so game.zip WARM RUN [KEY=VALUE ...]
 */
#include <libretro.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static const char *sysdir = "/tmp/bench/system";
static int nopts; static char **opts;

static void logf_(enum retro_log_level l, const char *fmt, ...) { (void)l; (void)fmt; }
static retro_time_t usec(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000LL + t.tv_nsec / 1000; }
static uint64_t cpufeat(void) { return 0; }
static retro_perf_tick_t ticks(void) { return (retro_perf_tick_t)usec(); }
static void perf_noop(struct retro_perf_counter *c) { (void)c; }
static void perf_log(void) {}

static bool env(unsigned cmd, void *data)
{
	switch (cmd) {
	case RETRO_ENVIRONMENT_GET_LOG_INTERFACE: ((struct retro_log_callback *)data)->log = logf_; return true;
	case RETRO_ENVIRONMENT_GET_PERF_INTERFACE: {
		struct retro_perf_callback *p = data;
		p->get_time_usec = usec; p->get_cpu_features = cpufeat; p->get_perf_counter = ticks;
		p->perf_register = perf_noop; p->perf_start = perf_noop; p->perf_stop = perf_noop; p->perf_log = perf_log;
		return true;
	}
	case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
	case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
	case RETRO_ENVIRONMENT_GET_CONTENT_DIRECTORY:
		*(const char **)data = sysdir; return true;
	case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT: return true;
	case RETRO_ENVIRONMENT_GET_VARIABLE: {
		struct retro_variable *v = data;
		v->value = NULL;
		for (int i = 0; i < nopts; i++) {
			size_t k = strcspn(opts[i], "=");
			if (strlen(v->key) == k && !strncmp(opts[i], v->key, k)) { v->value = opts[i] + k + 1; return true; }
		}
		return false;
	}
	case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE: *(bool *)data = false; return true;
	case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION: *(unsigned *)data = 0; return true;
	case RETRO_ENVIRONMENT_GET_CAN_DUPE: *(bool *)data = true; return true;
	case RETRO_ENVIRONMENT_GET_LANGUAGE: *(unsigned *)data = RETRO_LANGUAGE_ENGLISH; return true;
	case RETRO_ENVIRONMENT_GET_AUDIO_VIDEO_ENABLE: *(int *)data = 3; return true;
	default: return false;
	}
}
static void video(const void *d, unsigned w, unsigned h, size_t p) { (void)d; (void)w; (void)h; (void)p; }
static void sample(int16_t l, int16_t r) { (void)l; (void)r; }
static size_t batch(const int16_t *d, size_t f) { (void)d; return f; }
static void poll(void) {}
static int16_t state(unsigned p, unsigned d, unsigned i, unsigned id) { (void)p; (void)d; (void)i; (void)id; return 0; }
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }

#define SYM(n) n = dlsym(h, #n); if (!n) { fprintf(stderr, "missing %s\n", #n); return 1; }
int main(int argc, char **argv)
{
	if (argc < 5) { fprintf(stderr, "usage: lrbench core.so game WARM RUN [KEY=VALUE ...]\n"); return 1; }
	nopts = argc - 5; opts = argv + 5;
	void *h = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
	if (!h) { fprintf(stderr, "%s\n", dlerror()); return 1; }
	void (*retro_set_environment)(retro_environment_t); void (*retro_set_video_refresh)(retro_video_refresh_t);
	void (*retro_set_audio_sample)(retro_audio_sample_t); void (*retro_set_audio_sample_batch)(retro_audio_sample_batch_t);
	void (*retro_set_input_poll)(retro_input_poll_t); void (*retro_set_input_state)(retro_input_state_t);
	void (*retro_init)(void); bool (*retro_load_game)(const struct retro_game_info *); void (*retro_run)(void);
	void (*retro_get_system_av_info)(struct retro_system_av_info *); void (*retro_get_system_info)(struct retro_system_info *);
	SYM(retro_set_environment) SYM(retro_set_video_refresh) SYM(retro_set_audio_sample) SYM(retro_set_audio_sample_batch)
	SYM(retro_set_input_poll) SYM(retro_set_input_state) SYM(retro_init) SYM(retro_load_game) SYM(retro_run)
	SYM(retro_get_system_av_info) SYM(retro_get_system_info)
	retro_set_environment(env);
	retro_init();
	retro_set_video_refresh(video); retro_set_audio_sample(sample); retro_set_audio_sample_batch(batch);
	retro_set_input_poll(poll); retro_set_input_state(state);
	struct retro_system_info si = { 0 };
	retro_get_system_info(&si);
	struct retro_game_info gi = { .path = argv[2] };
	void *buf = NULL;
	if (!si.need_fullpath) {
		FILE *f = fopen(argv[2], "rb");
		if (!f) { perror(argv[2]); return 1; }
		fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
		buf = malloc(n); if (fread(buf, 1, n, f) != (size_t)n) { perror("read"); return 1; }
		fclose(f); gi.data = buf; gi.size = n;
	}
	double t0 = now();
	if (!retro_load_game(&gi)) { fprintf(stderr, "core refused the game\n"); return 2; }
	double t1 = now();
	struct retro_system_av_info av = { 0 };
	retro_get_system_av_info(&av);
	int warm = atoi(argv[3]), run = atoi(argv[4]);
	for (int i = 0; i < warm; i++) retro_run();
	double t2 = now();
	for (int i = 0; i < run; i++) retro_run();
	double t3 = now();
	printf("%.1f %.1f %.2f\n", run / (t3 - t2), t1 - t0, av.timing.fps);
	fflush(stdout);
	_exit(0);   /* skip core teardown: some cores are slow or crash on unload, and it is not being measured */
}
