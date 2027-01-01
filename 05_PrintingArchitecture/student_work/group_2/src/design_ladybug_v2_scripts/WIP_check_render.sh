#!/bin/bash
# one picture: option, view name, width, height, quality
S="$1"; v=$2; view=$3; w=$4; h=$5; R=/c/Users/micha/ladybug_tools/Radiance; export PATH="$R/bin:$PATH" RAYPATH="C:/Users/micha/ladybug_tools/Radiance/lib"
M=/c/Users/micha/simulation/office_v2_8e_$v/gl/imageless_annual_glare/model; O="$S/hb/rd_$v"; mkdir -p "$O"; cd "$O"
if [ ! -s scene.oct ]; then
  { gensky 3 21 10 +c -a 47.45 -o -8.53 -m -15; printf 'skyfunc glow sky_mat\n0\n0\n4 .9 1 1.15 0\nsky_mat source sky\n0\n0\n4 0 0 1 180\nskyfunc glow ground_mat\n0\n0\n4 1 .9 .8 0\nground_mat source ground\n0\n0\n4 0 0 -1 180\n'; } > sky.rad
  rads=$(find $M/scene $M/aperture -name '*.mat' -o -name '*.rad' | grep -v -i blk | sort -t. -k2,2); mats=$(echo "$rads" | grep '\.mat$'); geo=$(echo "$rads" | grep '\.rad$')
  oconv -r 4096 sky.rad $mats $geo > scene.oct 2> oconv.log
fi
case $view in corner) V="-vtv -vp 8600 1900 9000 -vd 0.72 0.66 0.10 -vu 0 0 1 -vh 84 -vv 54";; desks) V="-vtv -vp 14600 2200 9000 -vd -0.93 0.33 0.10 -vu 0 0 1 -vh 84 -vv 54";; esac
q=${6:-low}; [ $q = low ] && A="-ab 2 -ad 256 -as 64 -aa .25 -ar 64 -ps 4" || A="-ab 3 -ad 512 -as 128 -aa .2 -ar 96 -ps 3 -pt .06 -lw 2e-4"
rpict $V -x $w -y $h $A scene.oct > $view.hdr 2> $view.log && pcond -h $view.hdr | ra_bmp - $view.bmp
ls -la $view.hdr $view.bmp
