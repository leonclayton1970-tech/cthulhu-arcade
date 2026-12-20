#!/usr/bin/python3
"""Arcade launcher: a splash picture first, then pick a category, then a game. Stick up/down to choose, any button
to open or play, RESET (or stick left) to go back a step. RESET in a game also comes back to the game list.

Draws straight into the Linux framebuffer /dev/fb0 (the DRM driver's fbdev emulation) rather than
through SDL's kmsdrm path, which on this board showed only a black buffer. The text console on tty1 is
put into graphics mode (KDSETMODE KD_GRAPHICS) so its boot messages never paint over the menu.
Framebuffer API: https://www.kernel.org/doc/html/latest/fb/api.html
KDSETMODE: man 2 ioctl_console (https://man7.org/linux/man-pages/man2/ioctl_console.2.html)

Theme ("Cthulhu Arcade"): three 1024x768 pictures in THEME, made from two pictures made with ChatGPT, with
the menu panel already drawn in; this program writes the heading, the list and the highlight bar over them.
The layout boxes below must match the ones compose.py draws. Fonts: IM FELL English by Igino Marini, SIL Open
Font Licence 1.1 (https://github.com/google/fonts/tree/main/ofl/imfellenglish). If the theme files are missing
it falls back to a plain dark screen and DejaVu.

The launcher stays running while a game plays: RetroArch is started as a child process and takes over
the display (KMS); when it quits the launcher redraws straight away.

Input comes from the panel's two uinput gamepads ("Arcade Panel P1/P2", made by arcade-panel) and any
USB keyboard, read with python-evdev (https://python-evdev.readthedocs.io/en/latest/).
pygame (https://www.pygame.org/docs/) is used only to load pictures and draw text into an off-screen surface.

games.json: list of {title, system, year, core, rom, categories: [..]}; categories are shown in the
order of CATEGORY_ORDER, plus "Everything A to Z".
"""
import fcntl, json, mmap, os, select, subprocess, sys, time

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import evdev
from evdev import ecodes as e
import pygame

HOME = os.path.expanduser('~')
GAMES = os.path.join(HOME, 'games.json')
STATE = os.path.join(HOME, '.cache', 'launcher-state.json')
CORES = '/usr/local/lib/libretro'
THEME = '/usr/local/share/arcade/theme'
FELL_SC, FELL, FELL_IT = (os.path.join(THEME, 'fonts', f) for f in ('IMFeENsc28P.ttf', 'IMFeENrm28P.ttf', 'IMFeENit28P.ttf'))
FALLBACK = {FELL_SC: '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
            FELL: '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
            FELL_IT: '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'}
FB = '/dev/fb0'
KDSETMODE, KD_TEXT, KD_GRAPHICS = 0x4B3A, 0, 1
TITLE = "CTHULHU ARCADE"

BG = (6, 14, 12)
BONE, DIM, ACCENT = (232, 236, 205), (150, 172, 132), (205, 238, 120)
SEL_BG, SEL_FG, SEL_TAG = (196, 232, 110), (10, 22, 14), (40, 70, 30)
GLOW, SHADOW, RULE = (90, 150, 40), (6, 14, 8), (120, 160, 80)
# Layouts in design pixels (the pictures are 1024x768). Boxes must match theme/compose.py, which draws the panels.
MENU = {'pic': 'menu.png', 'box': (24, 26, 540, 742), 'rows': 7, 'row_h': 62, 'item': 34, 'head': 44}
LIST = {'pic': 'list.png', 'box': (34, 22, 990, 746), 'rows': 8, 'row_h': 60, 'item': 36, 'head': 50}

BACK_KEYS = {e.BTN_THUMBR, e.KEY_ESC, e.KEY_BACKSPACE}   # Reset on the panel
IGNORE_KEYS = {e.BTN_MODE}                                # play/pause does nothing in the menu
REPEAT_DELAY, REPEAT_EVERY = 0.40, 0.12
CATEGORY_ORDER = ['Your favourites', "Shoot 'em ups", 'Space shooters', 'Platform', 'Maze', 'Puzzle',
                  "Beat 'em ups and fighting", 'Action and adventure', 'Sports and racing']
EVERYTHING = 'Everything A to Z'


def fb_info():
    base = '/sys/class/graphics/fb0/'
    w, h = (int(v) for v in open(base + 'virtual_size').read().split(','))
    return w, h, int(open(base + 'stride').read()), int(open(base + 'bits_per_pixel').read())


def console_mode(mode):
    """Switch tty1 between text and graphics; stdin is tty1 (arcade-ui.service TTYPath)."""
    try:
        if mode == KD_GRAPHICS:
            os.write(1, b'\033[2J\033[H\033[?25l')
        fcntl.ioctl(0, KDSETMODE, mode)
    except OSError:
        pass


def load_games():
    with open(GAMES) as f:
        games = [g for g in json.load(f) if os.path.exists(g['rom'])]
    games.sort(key=lambda g: g['title'].lower().removeprefix('the '))
    cats = []
    for c in CATEGORY_ORDER:
        members = [g for g in games if c in g.get('categories', [])]
        if members:
            cats.append((c, members))
    cats.append((EVERYTHING, games))
    return cats


def open_inputs():
    devs = []
    for path in evdev.list_devices():
        try:
            d = evdev.InputDevice(path)
        except OSError:
            continue
        if d.name.startswith('Arcade Panel') or e.KEY_ENTER in d.capabilities().get(e.EV_KEY, []):
            devs.append(d)
        else:
            d.close()
    return devs


def read_events(devs, d):
    """Events waiting on one device. A device that has gone away (unplugged keyboard) is dropped from devs:
    its file descriptor stays readable for ever, which would otherwise make the loop spin at full CPU."""
    try:
        return list(d.read())
    except BlockingIOError:
        return []
    except OSError:
        devs.remove(d)
        try:
            d.close()
        except OSError:
            pass
        return []


def drain(devs):
    for d in devs:
        try:
            while d.read_one():
                pass
        except OSError:
            pass


class Screen:
    def __init__(self):
        self.W, self.H, self.stride, bpp = fb_info()
        if bpp != 32:
            raise SystemExit(f'framebuffer is {bpp} bpp, expected 32')
        self.fd = os.open(FB, os.O_RDWR)
        self.mem = mmap.mmap(self.fd, self.stride * self.H)
        self.surf = pygame.Surface((self.W, self.H), 0, 32, (0xFF0000, 0xFF00, 0xFF, 0))
        self.kx, self.ky = self.W / 1024, self.H / 768
        self.pics, self.fonts, self.cache = {}, {}, {}
        self.load_pictures()

    def load_pictures(self):
        for name in ('splash.png', 'menu.png', 'list.png'):
            try:
                img = pygame.image.load(os.path.join(THEME, name))
                if img.get_size() != (self.W, self.H):
                    img = pygame.transform.smoothscale(img, (self.W, self.H))
                pic = self.surf.copy()          # same pixel format as the screen, so later blits are plain copies
                pic.blit(img, (0, 0))           # (Surface.convert needs pygame.display, which is not used here)
                self.pics[name] = pic
            except (pygame.error, OSError):
                self.pics[name] = None

    def release_pictures(self):
        """Free the pictures (about 9 MB) while a game runs: the board has only about 200 MB of RAM."""
        self.pics = {}
        self.cache.clear()

    def X(self, v):
        return int(v * self.kx)

    def Y(self, v):
        return int(v * self.ky)

    def font(self, path, size):
        key = (path, size)
        if key not in self.fonts:
            px = max(8, int(size * self.ky))
            try:
                self.fonts[key] = pygame.font.Font(path, px)
            except OSError:
                self.fonts[key] = pygame.font.Font(FALLBACK[path], px)
        return self.fonts[key]

    def text(self, font, s, colour):
        key = (id(font), s, colour)
        t = self.cache.get(key)
        if t is None:
            if len(self.cache) > 150:
                self.cache.clear()
            t = self.cache[key] = font.render(s, True, colour)
        return t

    def glow_text(self, font, s, colour, radius=6):
        """Text with a soft green halo: the halo is the text blurred by shrinking and re-enlarging it."""
        key = ('glow', id(font), s, colour)
        if key not in self.cache:
            t = font.render(s, True, colour)
            r = max(2, self.Y(radius))
            pad = r * 3
            w, h = t.get_width() + 2 * pad, t.get_height() + 2 * pad
            halo = pygame.Surface((w, h), pygame.SRCALPHA)
            halo.blit(font.render(s, True, (255, 255, 255)), (pad, pad))
            for _ in range(2):
                halo = pygame.transform.smoothscale(pygame.transform.smoothscale(halo, (max(1, w // r), max(1, h // r))), (w, h))
            halo.fill(GLOW + (255,), special_flags=pygame.BLEND_RGBA_MULT)
            out = pygame.Surface((w, h), pygame.SRCALPHA)
            out.blit(halo, (0, 0))
            out.blit(halo, (0, 0))
            out.blit(t, (pad, pad))
            self.cache[key] = (out, pad)
        return self.cache[key]

    def put(self, t, x, y, anchor='lt'):
        """Blit surface t with its anchor (l/m/r, t/m) at x, y."""
        ax = {'l': 0, 'm': t.get_width() // 2, 'r': t.get_width()}[anchor[0]]
        ay = {'t': 0, 'm': t.get_height() // 2}[anchor[1]]
        self.surf.blit(t, (x - ax, y - ay))

    def shadowed(self, font, s, colour, x, y, anchor='lt'):
        self.put(self.text(font, s, SHADOW), x + 2, y + 2, anchor)
        self.put(self.text(font, s, colour), x, y, anchor)

    def show(self):
        raw = self.surf.get_buffer().raw
        row = self.W * 4
        if row == self.stride:
            self.mem[:len(raw)] = raw
        else:
            for y in range(self.H):
                self.mem[y * self.stride:y * self.stride + row] = raw[y * row:(y + 1) * row]

    def backdrop(self, name):
        pic = self.pics.get(name)
        if pic:
            self.surf.blit(pic, (0, 0))
        else:
            self.surf.fill(BG)

    def fit(self, font, text, width):
        """Shorten text with an ellipsis until it fits the width in pixels."""
        if font.size(text)[0] <= width:
            return text
        while text and font.size(text + '…')[0] > width:
            text = text[:-1]
        return text.rstrip() + '…'

    def splash(self):
        self.backdrop('splash.png')
        if not self.pics.get('splash.png'):
            self.put(self.glow_text(self.font(FELL_SC, 74), TITLE, BONE, 9)[0], self.W // 2, self.H // 2, 'mm')
            self.shadowed(self.font(FELL_IT, 28), 'Press any button to start', ACCENT, self.W // 2, self.Y(500), 'mt')
        self.show()

    def listing(self, L, heading, items, sel, hints):
        """items: list of (label, right-hand tag)."""
        s = self.surf
        self.backdrop(L['pic'])
        bx = L['box']
        x0, y0, x1, y1 = self.X(bx[0]), self.Y(bx[1]), self.X(bx[2]), self.Y(bx[3])
        if not self.pics.get(L['pic']):
            pygame.draw.rect(s, RULE, (x0, y0, x1 - x0, y1 - y0), 2, border_radius=self.Y(14))
        cx = (x0 + x1) // 2
        g, pad = self.glow_text(self.font(FELL_SC, L['head']), heading, ACCENT)
        s.blit(g, (cx - g.get_width() // 2, y0 + self.Y(22) - pad))
        top = y0 + self.Y(22) + self.Y(L['head'] * 1.25)
        half, d = (x1 - x0) // 2 - self.X(50), self.Y(5)
        pygame.draw.line(s, RULE, (cx - half, top), (cx - self.X(10), top))
        pygame.draw.line(s, RULE, (cx + self.X(10), top), (cx + half, top))
        pygame.draw.polygon(s, ACCENT, [(cx, top - d), (cx + d, top), (cx, top + d), (cx - d, top)])
        top += self.Y(18)

        rows, row_h = L['rows'], self.Y(L['row_h'])
        first = min(max(0, sel - rows // 2), max(0, len(items) - rows))
        f_item, f_tag = self.font(FELL, L['item']), self.font(FELL_IT, int(L['item'] * 0.62))
        left, right = x0 + self.X(30), x1 - self.X(30)
        for i, (label, tag) in enumerate(items[first:first + rows]):
            y = top + i * row_h
            ym = y + row_h // 2
            chosen = first + i == sel
            if chosen:
                pygame.draw.rect(s, SEL_BG, (x0 + self.X(16), y + self.Y(2), x1 - x0 - self.X(32), row_h - self.Y(6)),
                                 border_radius=self.Y(10))
            t = self.text(f_tag, tag, SEL_TAG if chosen else DIM) if tag else None
            text = self.fit(f_item, label, right - left - (t.get_width() + self.X(22) if t else 0))
            if chosen:
                self.put(self.text(f_item, text, SEL_FG), left, ym, 'lm')
            else:
                self.shadowed(f_item, text, BONE, left, ym, 'lm')
            if t:
                self.put(t, right, ym, 'rm')
        f_small = self.font(FELL_IT, 20)
        if first > 0:
            self.put(self.text(f_small, 'more above', DIM), cx, top - self.Y(16), 'mt')
        if first + rows < len(items):
            self.put(self.text(f_small, 'more below', DIM), cx, top + rows * row_h + self.Y(2), 'mt')
        f_hint = self.font(FELL, 24)
        y = y1 - self.Y(30) - self.Y(34) * len(hints)
        for text, colour in hints:
            self.shadowed(f_hint, text, colour, cx, y, 'mt')
            y += self.Y(34)
        self.show()

    def message(self, text):
        self.backdrop('list.png')
        g, pad = self.glow_text(self.font(FELL, 40), self.fit(self.font(FELL, 40), text, self.W - self.X(140)), BONE)
        self.put(g, self.W // 2, self.H // 2, 'mm')
        self.show()


def load_state():
    try:
        return json.load(open(STATE))
    except (OSError, ValueError):
        return {}


def save_state(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, 'w') as f:
        json.dump(st, f)


def wait_for_anything(devs, settle=0.5):
    """Splash: wait for any button press or stick movement (ignoring the first moments after start-up)."""
    start = time.time()
    while True:
        r, _, _ = select.select([d.fd for d in devs], [], [], 0.1)
        for d in list(devs):
            if d.fd not in r:
                continue
            events = read_events(devs, d)
            if time.time() - start < settle:
                continue
            for ev in events:
                if (ev.type == e.EV_KEY and ev.value == 1 and ev.code not in IGNORE_KEYS) or (ev.type == e.EV_ABS and ev.value):
                    time.sleep(0.15)
                    drain(devs)
                    return


def main():
    cats = load_games()
    if len(cats) == 1 and not cats[0][1]:
        print('no games found in', GAMES, file=sys.stderr)
        time.sleep(10)
        return
    pygame.font.init()
    scr = Screen()
    console_mode(KD_GRAPHICS)
    devs = open_inputs()
    scr.splash()
    wait_for_anything(devs)

    st = load_state()
    names = [c for c, _ in cats]
    level = 'games' if st.get('level') == 'games' and st.get('cat') in names else 'cats'
    cat_sel = names.index(st['cat']) if st.get('cat') in names else 0
    game_sel = min(max(0, int(st.get('game', 0))), len(cats[cat_sel][1]) - 1)
    held = {}
    ready_at = time.time() + 0.3

    def current_games():
        return cats[cat_sel][1]

    def draw():
        if level == 'cats':
            items = [(c, f'{len(g)} games') for c, g in cats]
            scr.listing(MENU, TITLE, items, cat_sel, [
                ('Joystick up or down to choose', BONE),
                ('Press any button to open', ACCENT)])
        else:
            gl = current_games()
            items = [(g['title'], f"{g.get('system', '')}  {g.get('year', '')}".strip()) for g in gl]
            scr.listing(LIST, cats[cat_sel][0], items, min(game_sel, len(gl) - 1), [
                ('Press any button to play', ACCENT),
                ('RESET or joystick left goes back', BONE)])

    def remember():
        save_state({'level': level, 'cat': cats[cat_sel][0], 'game': game_sel})

    def play(g):
        remember()
        scr.message(f"Starting {g['title']}…")
        scr.release_pictures()
        core = os.path.join(CORES, f"{g['core']}_libretro.so")
        subprocess.run(['retroarch', '-L', core, g['rom'], '--log-file=/tmp/retroarch.log'],
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        console_mode(KD_GRAPHICS)
        scr.load_pictures()
        drain(devs)
        held.clear()

    draw()
    while True:
        r, _, _ = select.select([d.fd for d in devs], [], [], 0.05)
        moved, action = 0, None
        now = time.time()
        for d in list(devs):
            if d.fd not in r:
                continue
            events = read_events(devs, d)
            for ev in events:
                if ev.type == e.EV_ABS and ev.code == e.ABS_Y:
                    if ev.value:
                        moved += ev.value
                        held[(d.fd, ev.code)] = (ev.value, now + REPEAT_DELAY)
                    else:
                        held.pop((d.fd, ev.code), None)
                elif ev.type == e.EV_ABS and ev.code == e.ABS_X and ev.value < 0 and now >= ready_at:
                    action = action or 'back'
                elif ev.type == e.EV_KEY and ev.value == 1 and now >= ready_at:
                    if ev.code in (e.KEY_UP, e.KEY_DOWN):
                        moved += -1 if ev.code == e.KEY_UP else 1
                    elif ev.code == e.KEY_LEFT or ev.code in BACK_KEYS:
                        action = action or 'back'
                    elif ev.code not in IGNORE_KEYS:
                        action = action or 'select'
        for k, (direction, nxt) in list(held.items()):
            if now >= nxt:
                moved += direction
                held[k] = (direction, now + REPEAT_EVERY)

        if action == 'select':
            if level == 'cats':
                level, game_sel = 'games', 0
                remember()
            else:
                play(current_games()[game_sel])
                ready_at = time.time() + 1.0
            draw()
            continue
        if action == 'back' and level == 'games':
            level = 'cats'
            remember()
            draw()
            continue
        if moved:
            step = 1 if moved > 0 else -1
            if level == 'cats':
                cat_sel = (cat_sel + step) % len(cats)
            else:
                game_sel = (game_sel + step) % len(current_games())
            draw()


if __name__ == '__main__':
    main()
