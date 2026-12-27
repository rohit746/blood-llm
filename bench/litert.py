"""Prompt and generation speed of the LiteRT-LM build of the model: litert.py MODEL PROMPT GENERATE"""
import json, sys
import litert_lm
from litert_lm.benchmark import Benchmark

model, prompt, generate = sys.argv[1], *map(int, sys.argv[2:4])
r = Benchmark(model_path=model, backend=litert_lm.Backend.CPU(thread_count=4), prefill_tokens=prompt,
              decode_tokens=generate, max_num_tokens=2048, enable_ynnpack=True).run()
print(json.dumps({"read": [r.last_prefill_tokens_per_second], "write": [r.last_decode_tokens_per_second]}))
