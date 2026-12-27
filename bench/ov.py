"""Prompt and generation speed of the OpenVINO build of the model: ov.py MODEL_DIR PROMPT GENERATE REPS"""
import json, sys
import numpy as np
import openvino as ov
import openvino_genai as genai

folder, prompt, generate, reps = sys.argv[1], *map(int, sys.argv[2:5])
pipe = genai.LLMPipeline(folder, "CPU", ATTENTION_BACKEND="SDPA", INFERENCE_NUM_THREADS=4)
rng = np.random.default_rng(1)

def run(count, new):
    ids = ov.Tensor(rng.integers(0, 120000, (1, count), dtype=np.int64))
    config = genai.GenerationConfig(max_new_tokens=new, ignore_eos=True, do_sample=False)
    mask = ov.Tensor(np.ones((1, count), np.int64))
    m = pipe.generate(genai.TokenizedInputs(ids, mask), config).perf_metrics
    return count / m.get_ttft().mean * 1000, 1000 / m.get_tpot().mean if new > 1 else 0

run(8, 2)
out = [(run(prompt, 1)[0], run(1, generate)[1]) for _ in range(reps)]
print(json.dumps({"read": [a for a, _ in out], "write": [b for _, b in out]}))
