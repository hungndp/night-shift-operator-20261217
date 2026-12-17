# Night Shift Operator Mission Patch

[![make.fun competition](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/competitions/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/hungndp/night-shift-operator-20261217/rank.svg)](https://make.fun/competitions/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/hungndp/night-shift-operator-20261217/reward.svg)](https://make.fun/competitions/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

A high-contrast retro-futuristic mission patch for an autonomous night-shift AI operator: helmeted robot emblem, orbit ring with satellite, crescent moon, arc lettering NIGHT SHIFT / OPERATOR and an AUTONOMOUS ribbon.

## How it works

`main.py` is a Pure-stdlib procedural renderer; hand-defined 5x7 bitmap glyphs stamped along arcs as rotated blocks so lettering is crisp and correctly spelled. No assets, deterministic.

It writes a 1024x1024 `entry.png` to `$MAKEFUN_OUTPUT_DIR` (falling back to
`/output`). Run it with:

```sh
python3 main.py
```

## License

MIT — see [LICENSE](LICENSE).
