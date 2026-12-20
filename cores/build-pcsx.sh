#!/bin/sh
# Runs inside debian:trixie. Cross-builds the PCSX ReARMed libretro core for the H3 (Cortex-A7, NEON, hard float).
# platform=rpi2 sets -mcpu=cortex-a7 -mfpu=neon-vfpv4 -mfloat-abi=hard, the NEON GPU plugin and the ari64 dynarec
# (Makefile.libretro, platform rpi2). HAVE_PHYSICAL_CDROM=0: this board has no CD drive, and with it on the
# core links cdrom.c without dir_list.c (undefined symbol dir_list_new at load, upstream 0f544ce, 22 Nov 2026).
set -e
apt-get update -qq >/dev/null
apt-get install -y -qq --no-install-recommends gcc-arm-linux-gnueabihf g++-arm-linux-gnueabihf binutils-arm-linux-gnueabihf make ca-certificates >/dev/null
cd /w/src/pcsx_rearmed
make -f Makefile.libretro clean >/dev/null 2>&1 || true
make -j"$(nproc)" -f Makefile.libretro platform=rpi2 HAVE_PHYSICAL_CDROM=0 CC=arm-linux-gnueabihf-gcc CXX=arm-linux-gnueabihf-g++ AS=arm-linux-gnueabihf-as >/w/pcsx-build.log 2>&1
arm-linux-gnueabihf-strip pcsx_rearmed_libretro.so
cp pcsx_rearmed_libretro.so /w/pcsx_rearmed_libretro.so
chown -R 1000:1000 /w
echo BUILD_OK
