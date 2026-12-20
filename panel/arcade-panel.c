/*
 * arcade-panel: the LGH3 2409 control panel as two Linux gamepads (uinput).
 *
 * Wiring found on 22 Nov 2026 by probing (see docs/board.md):
 *   PE0..PE7  shared 8-bit data bus from four 74HC245 buffers, buttons active low
 *   PE8..PE11 active-low output enables, one per buffer (bank 0..3); only one is ever low
 *   PA20+PA21 COIN (both drop together)
 * Bank/bit map from a press of every control in turn:
 *   P1: up B0.3 down B0.4 left B0.5 right B0.6 | top row B0.7 B1.0 B1.1 | bottom row B1.2 B1.3 B1.4 | start B0.2
 *   P2: up B1.6 down B1.7 left B2.0 right B2.1 | top row B2.2 B2.3 B2.4 | bottom row B2.5 B2.6 B2.7 | start B1.5
 *   play/pause B0.1, reset B0.0, bank 3 unused
 *
 * APIs: libgpiod v2 C API, https://libgpiod.readthedocs.io/en/latest/
 *       Linux uinput, https://www.kernel.org/doc/html/latest/input/uinput.html
 * Build: gcc -O2 -Wall -o arcade-panel arcade-panel.c -lgpiod
 */
#include <gpiod.h>
#include <linux/uinput.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define PE(i) (128 + (i))
#define SCAN_NS 2000000L /* 2 ms; a change must be seen on two scans (debounce) */

enum { KIND_BTN, KIND_AXIS };
struct map { int bank, bit, player, kind, code, value; };

/* bank 4 = the directly wired COIN pins */
static const struct map MAP[] = {
	{0, 3, 0, KIND_AXIS, ABS_Y, -1}, {0, 4, 0, KIND_AXIS, ABS_Y, 1},
	{0, 5, 0, KIND_AXIS, ABS_X, -1}, {0, 6, 0, KIND_AXIS, ABS_X, 1},
	{1, 6, 1, KIND_AXIS, ABS_Y, -1}, {1, 7, 1, KIND_AXIS, ABS_Y, 1},
	{2, 0, 1, KIND_AXIS, ABS_X, -1}, {2, 1, 1, KIND_AXIS, ABS_X, 1},
	/* six buttons laid out like a SNES pad: top row Y X L, bottom row B A R */
	{0, 7, 0, KIND_BTN, BTN_WEST}, {1, 0, 0, KIND_BTN, BTN_NORTH}, {1, 1, 0, KIND_BTN, BTN_TL},
	{1, 2, 0, KIND_BTN, BTN_SOUTH}, {1, 3, 0, KIND_BTN, BTN_EAST}, {1, 4, 0, KIND_BTN, BTN_TR},
	{0, 2, 0, KIND_BTN, BTN_START}, {4, 0, 0, KIND_BTN, BTN_SELECT},
	{0, 1, 0, KIND_BTN, BTN_MODE}, {0, 0, 0, KIND_BTN, BTN_THUMBR},
	{2, 2, 1, KIND_BTN, BTN_WEST}, {2, 3, 1, KIND_BTN, BTN_NORTH}, {2, 4, 1, KIND_BTN, BTN_TL},
	{2, 5, 1, KIND_BTN, BTN_SOUTH}, {2, 6, 1, KIND_BTN, BTN_EAST}, {2, 7, 1, KIND_BTN, BTN_TR},
	{1, 5, 1, KIND_BTN, BTN_START},
};
#define NMAP (sizeof MAP / sizeof MAP[0])

static void die(const char *m) { perror(m); exit(1); }

static struct gpiod_line_request *req(struct gpiod_chip *chip, const unsigned *off, size_t n,
				      enum gpiod_line_direction dir, enum gpiod_line_value init)
{
	struct gpiod_line_settings *s = gpiod_line_settings_new();
	struct gpiod_line_config *lc = gpiod_line_config_new();
	struct gpiod_request_config *rc = gpiod_request_config_new();
	if (!s || !lc || !rc) die("gpiod alloc");
	gpiod_line_settings_set_direction(s, dir);
	if (dir == GPIOD_LINE_DIRECTION_OUTPUT) gpiod_line_settings_set_output_value(s, init);
	if (gpiod_line_config_add_line_settings(lc, off, n, s)) die("line config");
	gpiod_request_config_set_consumer(rc, "arcade-panel");
	struct gpiod_line_request *r = gpiod_chip_request_lines(chip, rc, lc);
	if (!r) die("request lines");
	gpiod_line_settings_free(s); gpiod_line_config_free(lc); gpiod_request_config_free(rc);
	return r;
}

static void emit(int fd, int type, int code, int val)
{
	struct input_event ev = { .type = type, .code = code, .value = val };
	if (write(fd, &ev, sizeof ev) != sizeof ev) die("uinput write");
}

static int make_pad(int player)
{
	int fd = open("/dev/uinput", O_WRONLY | O_NONBLOCK);
	if (fd < 0) die("/dev/uinput");
	ioctl(fd, UI_SET_EVBIT, EV_KEY);
	ioctl(fd, UI_SET_EVBIT, EV_ABS);
	for (size_t i = 0; i < NMAP; i++)
		if (MAP[i].player == player && MAP[i].kind == KIND_BTN) ioctl(fd, UI_SET_KEYBIT, MAP[i].code);
	for (int a = ABS_X; a <= ABS_Y; a++) {
		struct uinput_abs_setup abs = { .code = a, .absinfo = { .minimum = -1, .maximum = 1 } };
		ioctl(fd, UI_SET_ABSBIT, a);
		if (ioctl(fd, UI_ABS_SETUP, &abs)) die("UI_ABS_SETUP");
	}
	struct uinput_setup us = { .id = { .bustype = BUS_VIRTUAL, .vendor = 0x1209, .product = 0x0a00 + player, .version = 1 } };
	snprintf(us.name, sizeof us.name, "Arcade Panel P%d", player + 1);
	if (ioctl(fd, UI_DEV_SETUP, &us) || ioctl(fd, UI_DEV_CREATE)) die("uinput create");
	return fd;
}

int main(void)
{
	struct gpiod_chip *chip = gpiod_chip_open("/dev/gpiochip0");
	if (!chip) die("gpiochip0");
	const unsigned bus_off[8] = { PE(0), PE(1), PE(2), PE(3), PE(4), PE(5), PE(6), PE(7) };
	const unsigned oe_off[4] = { PE(8), PE(9), PE(10), PE(11) }; /* bank 3 is unwired but its enable is held high so it never drives the bus */
	const unsigned coin_off[2] = { 20, 21 };
	struct gpiod_line_request *bus = req(chip, bus_off, 8, GPIOD_LINE_DIRECTION_INPUT, 0);
	struct gpiod_line_request *oe = req(chip, oe_off, 4, GPIOD_LINE_DIRECTION_OUTPUT, GPIOD_LINE_VALUE_ACTIVE);
	struct gpiod_line_request *coin = req(chip, coin_off, 2, GPIOD_LINE_DIRECTION_INPUT, 0);
	int pad[2] = { make_pad(0), make_pad(1) };

	unsigned char state[5] = { 0 }, prev[5] = { 0 }, cur[5];
	int axis[2][2] = { { 0 } };
	struct timespec ts = { 0, SCAN_NS };
	enum gpiod_line_value v[8];

	for (;;) {
		memset(cur, 0, sizeof cur);
		for (int b = 0; b < 3; b++) {
			gpiod_line_request_set_value(oe, oe_off[b], GPIOD_LINE_VALUE_INACTIVE);
			gpiod_line_request_get_values(bus, v);
			gpiod_line_request_set_value(oe, oe_off[b], GPIOD_LINE_VALUE_ACTIVE);
			for (int i = 0; i < 8; i++) if (v[i] == GPIOD_LINE_VALUE_INACTIVE) cur[b] |= 1u << i;
		}
		gpiod_line_request_get_values(coin, v);
		if (v[0] == GPIOD_LINE_VALUE_INACTIVE || v[1] == GPIOD_LINE_VALUE_INACTIVE) cur[4] = 1;

		if (!memcmp(cur, prev, sizeof cur) && memcmp(cur, state, sizeof cur)) {
			int nax[2][2] = { { 0 } }, dirty[2] = { 0 };
			for (size_t i = 0; i < NMAP; i++) {
				const struct map *m = &MAP[i];
				int on = (cur[m->bank] >> m->bit) & 1, was = (state[m->bank] >> m->bit) & 1;
				if (m->kind == KIND_AXIS) { if (on) nax[m->player][m->code - ABS_X] += m->value; }
				else if (on != was) { emit(pad[m->player], EV_KEY, m->code, on); dirty[m->player] = 1; }
			}
			for (int p = 0; p < 2; p++) {
				for (int a = 0; a < 2; a++)
					if (nax[p][a] != axis[p][a]) { axis[p][a] = nax[p][a]; emit(pad[p], EV_ABS, ABS_X + a, nax[p][a]); dirty[p] = 1; }
				if (dirty[p]) emit(pad[p], EV_SYN, SYN_REPORT, 0);
			}
			memcpy(state, cur, sizeof state);
		}
		memcpy(prev, cur, sizeof prev);
		nanosleep(&ts, NULL);
	}
}
