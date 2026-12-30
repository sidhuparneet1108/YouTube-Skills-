#!/usr/bin/env bash
# "Anyway, Moin!" channel voice: the PRO studio chain, chosen Dec 2026. Use it on every video.
#   ./voice-chain.sh edited-voice.wav voice-pro.wav
# Needs ffmpeg and the RNNoise speech model bd.rnnn (from github.com/GregorR/rnnoise-models,
# beguiling-drafter-2018-08-30). Set RNN=/path/to/bd.rnnn.
# The input is the cut, unprocessed recording (mistakes removed). Raw voice files never go in this repo.
set -euo pipefail
RNN=${RNN:-bd.rnnn}
ffmpeg -y -i "$1" -af "highpass=f=80,arnndn=m=$RNN:mix=0.85,adeclick,\
equalizer=f=250:t=q:w=1.0:g=-3,equalizer=f=550:t=q:w=1.4:g=-1.5,\
equalizer=f=3500:t=q:w=1.0:g=2.5,equalizer=f=11000:t=h:w=0.7:g=3,\
deesser=i=0.5:m=0.5:f=0.5,\
acompressor=threshold=-26dB:ratio=3:attack=5:release=120:makeup=3,\
acompressor=threshold=-14dB:ratio=6:attack=2:release=60,\
agate=threshold=0.012:ratio=2:range=0.25:attack=5:release=180,\
loudnorm=I=-16:TP=-1.5:LRA=5" -ar 48000 -ac 1 "$2"
