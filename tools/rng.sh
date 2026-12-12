#!/bin/bash
# usage: rng.sh startaddr endaddr
awk -v s="$1" -v e="$2" '{a=substr($1,1,8)} a>=s && a<=e' full.asm
