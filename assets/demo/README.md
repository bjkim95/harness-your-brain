# The demo GIF

`assets/demo.gif` is a reenactment with synthetic data, not a screen recording.

- `make_demo.py` makes a throwaway project (`aug-study`: three run logs and `compare_runs.py`), then calls hyb itself
  on it: its prompt hook, its Stop hook and `hyb report`. Every `hyb ›` line is that real output, at a fixed time
  and unit id so the GIF matches the README.
- `receipt.txt` is the agent's reply shown in the GIF. It is shortened from `reply-real.txt`, a real Claude Code
  reply on the same synthetic project (`python3 make_demo.py --project DIR` makes it; the prompt is the GIF's first
  two lines).
- The `you ›` / `hyb ›` / `agent ›` labels are not any agent's interface.

To rebuild, with [agg](https://github.com/asciinema/agg) 1.9:

```text
python3 assets/demo/make_demo.py demo.cast
agg --theme github-dark --font-size 18 --line-height 1.3 --last-frame-duration 6 --fps-cap 15 demo.cast assets/demo.gif
```
