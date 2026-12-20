#!/bin/sh
# Runs inside debian:trixie. Cross-builds the FinalBurn Neo libretro core for the H3 (Cortex-A7, NEON, hard float).
# platform=rpi2 sets -mcpu=cortex-a7 -mfpu=neon-vfpv4 -mfloat-abi=hard (src/burner/libretro/Makefile).
set -e
apt-get update -qq >/dev/null
apt-get install -y -qq --no-install-recommends g++-arm-linux-gnueabihf make perl ca-certificates >/dev/null
cd /w/src/FBNeo/src/burner/libretro
make -j"$(nproc)" platform=rpi2 CC=arm-linux-gnueabihf-gcc CXX=arm-linux-gnueabihf-g++ >/w/fbneo-build.log 2>&1
arm-linux-gnueabihf-strip fbneo_libretro.so
cp fbneo_libretro.so /w/fbneo_libretro.so
chown -R 1000:1000 /w
echo BUILD_OK
