# World's Worst Alarm Clock: Wake the Cat

[![make.fun bounty](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounties/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=badge&utm_campaign=alarm-cat-20261219)
[![make.fun rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/Luis-00004/alarm-cat-20261219/rank.svg)](https://make.fun/bounties/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=badge&utm_campaign=alarm-cat-20261219)
[![make.fun reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/Luis-00004/alarm-cat-20261219/reward.svg)](https://make.fun/bounties/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=badge&utm_campaign=alarm-cat-20261219)

A tiny twin-bell alarm clock, sweating and shaking with effort, works a
scissor jack under the eyelid of a giant orange cat — and the eyelid does
not budge. The cat sleeps on, snore bubble growing, as dawn breaks through
the window. Original characters, no text in the image.

## Run

```sh
python3 main.py            # writes /output/entry.png (1024x1024 PNG)
python3 main.py out.png    # optional: override the output path
```

Python standard library only — the image is rendered at 2x supersampling
with hand-rolled shape rasterizers, downsampled, and encoded as PNG with
`zlib`/`struct`. Output is deterministic.
