#!/bin/sh
# Runs inside debian:trixie. Cross-builds MAME 2003-Plus for the H3; platform=rpi2 = cortex-a7, neon-vfpv4, hard float (Makefile).
set -e
apt-get update -qq >/dev/null
apt-get install -y -qq --no-install-recommends gcc-arm-linux-gnueabihf g++-arm-linux-gnueabihf make ca-certificates >/dev/null
cd /w/src/mame2003-plus
make -j"$(nproc)" platform=rpi2 CC=arm-linux-gnueabihf-gcc CXX=arm-linux-gnueabihf-g++ AR=arm-linux-gnueabihf-ar >/w/mame2003plus-build.log 2>&1
arm-linux-gnueabihf-strip mame2003_plus_libretro.so
cp mame2003_plus_libretro.so /w/
chown -R 1000:1000 /w
echo BUILD_OK
