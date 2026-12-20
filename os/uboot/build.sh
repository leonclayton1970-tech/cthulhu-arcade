#!/bin/sh
# Runs inside debian:trixie (unprivileged). Builds mainline U-Boot v2026.07 with Armbian's Orange Pi PC config,
# changed only to the console board's own DRAM settings from its script.bin (dram_clk 576, odt off).
set -e
apt-get update -qq && apt-get install -y -qq git make gcc gcc-arm-linux-gnueabihf bison flex swig bc python3-dev python3-setuptools python3-pyelftools libssl-dev libgnutls28-dev uuid-dev >/dev/null
cd /w && [ -d src ] || git clone -q --depth 1 -b v2026.07 https://github.com/u-boot/u-boot.git src
cd src && cp ../armbian.config .config
sed -i 's/^CONFIG_DRAM_CLK=.*/CONFIG_DRAM_CLK=576/; s/^CONFIG_DRAM_ODT_EN=y/# CONFIG_DRAM_ODT_EN is not set/' .config
make -s CROSS_COMPILE=arm-linux-gnueabihf- olddefconfig
grep -E "^CONFIG_DRAM_CLK|DRAM_ODT_EN|^CONFIG_DRAM_ZQ" .config
make -s CROSS_COMPILE=arm-linux-gnueabihf- -j16
cp u-boot-sunxi-with-spl.bin ../u-boot-sunxi-with-spl-576.bin && ls -l ../u-boot-sunxi-with-spl-576.bin
