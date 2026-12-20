/*
 * drmgrab: save what the HDMI screen is showing to a PNG, so the display can be checked remotely.
 * Reads the framebuffer on the active CRTC's primary plane (drmModeGetFB2), exports it as a dma-buf
 * (drmPrimeHandleToFD) and maps it. Needs root. Handles XRGB8888 / ARGB8888 linear only.
 * libdrm: https://gitlab.freedesktop.org/mesa/drm (xf86drmMode.h); libpng: http://www.libpng.org/pub/png/libpng-manual.txt
 * Build: gcc -O2 -Wall -o drmgrab drmgrab.c $(pkg-config --cflags --libs libdrm libpng)
 */
#include <xf86drm.h>
#include <xf86drmMode.h>
#include <drm_fourcc.h>
#include <png.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>

int main(int argc, char **argv)
{
	const char *out = argc > 1 ? argv[1] : "/tmp/screen.png";
	int fd = open("/dev/dri/card0", O_RDWR | O_CLOEXEC);
	if (fd < 0) { perror("card0"); return 1; }
	drmSetClientCap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1);
	drmModePlaneRes *pr = drmModeGetPlaneResources(fd);
	if (!pr) { perror("planes"); return 1; }
	drmModeFB2 *fb = NULL;
	for (unsigned i = 0; i < pr->count_planes && !fb; i++) {
		drmModePlane *p = drmModeGetPlane(fd, pr->planes[i]);
		if (p && p->fb_id && p->crtc_id) {
			fb = drmModeGetFB2(fd, p->fb_id);
			if (fb) fprintf(stderr, "plane %u fb %u %ux%u fmt %.4s pitch %u\n", p->plane_id, p->fb_id, fb->width, fb->height, (char *)&fb->pixel_format, fb->pitches[0]);
		}
		drmModeFreePlane(p);
	}
	if (!fb || !fb->handles[0]) { fprintf(stderr, "no active framebuffer (or no handle; run as root)\n"); return 1; }
	int dfd;
	if (drmPrimeHandleToFD(fd, fb->handles[0], O_RDONLY, &dfd)) { perror("prime"); return 1; }
	size_t len = (size_t)fb->pitches[0] * fb->height + fb->offsets[0];
	unsigned char *px = mmap(NULL, len, PROT_READ, MAP_SHARED, dfd, 0);
	if (px == MAP_FAILED) { perror("mmap"); return 1; }
	FILE *f = fopen(out, "wb");
	if (!f) { perror(out); return 1; }
	png_structp png = png_create_write_struct(PNG_LIBPNG_VER_STRING, NULL, NULL, NULL);
	png_infop info = png_create_info_struct(png);
	png_init_io(png, f);
	png_set_IHDR(png, info, fb->width, fb->height, 8, PNG_COLOR_TYPE_RGB, PNG_INTERLACE_NONE, PNG_COMPRESSION_TYPE_DEFAULT, PNG_FILTER_TYPE_DEFAULT);
	png_write_info(png, info);
	unsigned char *row = malloc(fb->width * 3);
	for (unsigned y = 0; y < fb->height; y++) {
		const unsigned char *s = px + fb->offsets[0] + (size_t)y * fb->pitches[0];
		for (unsigned x = 0; x < fb->width; x++) { row[3 * x] = s[4 * x + 2]; row[3 * x + 1] = s[4 * x + 1]; row[3 * x + 2] = s[4 * x]; }
		png_write_row(png, row);
	}
	png_write_end(png, NULL);
	fclose(f);
	return 0;
}
