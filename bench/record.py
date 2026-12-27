"""Records when each piece of text arrives from lfm3 and from llama.cpp, for bench/race.py.

Writes the run with the median speed of each engine to results/race.json. The clock starts when the model is loaded.
"""
import json, os, subprocess, sys, time, urllib.request
import compare as c

PROMPT, COUNT, RUNS = "Explain in three sentences why the sky is blue.", 96, 9


def ours():
    p = subprocess.Popen([c.BLOOD, "run", c.MODEL, "--greedy", "--ignore-eos", "-n", str(COUNT), PROMPT], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p.stderr.readline()
    start, out = time.perf_counter(), []
    while piece := os.read(p.stdout.fileno(), 65536): out.append((time.perf_counter() - start, piece))
    p.wait()
    return out


def theirs(port):
    text = f"<|startoftext|><|im_start|>user\n{PROMPT}<|im_end|>\n<|im_start|>assistant\n<think>\n"
    body = {"prompt": text, "n_predict": COUNT, "temperature": 0, "cache_prompt": False, "ignore_eos": True, "stream": True}
    request = urllib.request.Request(f"http://127.0.0.1:{port}/completion", json.dumps(body).encode(), {"Content-Type": "application/json"})
    start, out = time.perf_counter(), []
    for line in urllib.request.urlopen(request, timeout=300):
        if line.startswith(b"data: ") and (piece := json.loads(line[6:]).get("content")): out.append((time.perf_counter() - start, piece.encode()))
    return out


def main():
    runs = {"lfm3.blood": [], "llama.cpp": []}
    for i in range(RUNS):
        runs["lfm3.blood"].append(ours())
        port = c.free_port()
        p = c.start_server(port)
        try: runs["llama.cpp"].append(theirs(port))
        finally:
            p.terminate()
            p.wait()
        print({n: round(r[-1][-1][0], 2) for n, r in runs.items()}, file=sys.stderr, flush=True)
    middle = {n: sorted(r, key=lambda x: x[-1][0])[RUNS // 2] for n, r in runs.items()}
    json.dump({"prompt": PROMPT, "tokens": COUNT, "runs": {n: [[round(t, 3), b.decode()] for t, b in r] for n, r in middle.items()},
               "seconds": {n: [round(x[-1][0], 2) for x in r] for n, r in runs.items()}}, open(c.HERE + "/results/race.json", "w"), indent=1)


if __name__ == "__main__": main()
