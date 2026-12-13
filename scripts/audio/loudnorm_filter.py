"""Build FFmpeg's second-pass filter from a loudnorm measurement on stdin."""
import json
import math
import sys

levels = json.load(sys.stdin)
targets = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
if all(math.isfinite(float(levels[key])) for key in targets):
    integrated, peak, loudness_range = sys.argv[1:]
    print(f"loudnorm=I={integrated}:TP={peak}:LRA={loudness_range}:measured_I={levels['input_i']}"
          f":measured_TP={levels['input_tp']}:measured_LRA={levels['input_lra']}"
          f":measured_thresh={levels['input_thresh']}:offset={levels['target_offset']}:linear=true,aresample=48000")
else:
    # A silent or below-gate recording has no finite gain to apply.
    print("aresample=48000")
