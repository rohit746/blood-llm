"""Compares this engine with others on one machine, taking turns so that they share the noise.

  compare.py synthetic ROUNDS OUT.json   random tokens: read 256, write 32 (each engine's own benchmark)
  compare.py chat ROUNDS OUT.json        the prompts in prompts.json, 96 greedy tokens each, with and without a drafter

Paths come from the environment; see the defaults below. Every sample is written to OUT.json.
"""
import collections, json, os, re, socket, statistics, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
env = lambda name, default: os.environ.get(name, default.replace("~", HOME))
BLOOD = env("LFM3", os.path.join(HERE, "..", "lfm3"))
MODEL = env("MODEL", "~/models/lfm3/LFM3-1.7B-QAD-Q4_0.gguf")
DRAFT = env("DRAFT", "~/models/lfm3/LFM3-1.7B-DFlash2-Q4_0.gguf")
LLAMA = env("LLAMA_BIN", "~/engines/llama.cpp/build/bin")
IK = env("IK_BIN", "~/engines/ik_llama.cpp/build/bin")
OV_PYTHON = env("OV_PYTHON", "~/engines/py/ov/bin/python")
OV_MODEL = env("OV_MODEL", "~/models/lfm3-ov")
LITERT_PYTHON = env("LITERT_PYTHON", "~/engines/py/lrt/bin/python")
LITERT_MODEL = env("LITERT_MODEL", "~/models/lfm3-litert/LFM3-1.7B_int4_gpu_ekv2048.litertlm")
READ, WRITE, REPS, CHAT = 256, 32, 2, 96


def output(*args):
    r = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=600)
    if r.returncode: raise RuntimeError(f"{args[0]}: {r.stderr[-500:]}")
    return r.stdout, r.stderr


def blood():
    err = output(BLOOD, "bench", MODEL, "-p", READ, "-n", WRITE, "-r", REPS)[1]
    found = {k: [float(x) for x in v.split()] for k, v in re.findall(r"^(read|write) .* all ([\d. ]+)$", err, re.M)}
    return found["read"], found["write"]


def ggml(folder, *flags):
    out = output(folder + "/llama-bench", "-m", MODEL, "-t", 4, "-p", READ, "-n", WRITE, "-r", REPS, "-o", "json", *flags)[0]
    rows = json.loads(out[out.index("["):])
    return [next(r["samples_ts"] for r in rows if bool(r["n_prompt"]) == kind) for kind in (True, False)]


def last_line(*args):
    r = json.loads(output(*args)[0].strip().split("\n")[-1])
    return r["read"], r["write"]


SYNTHETIC = {
    "lfm3.blood": blood,
    "llama.cpp": lambda: ggml(LLAMA, "-fa", 1),
    "ik_llama.cpp": lambda: ggml(IK, "-rtr", 1),
    "OpenVINO": lambda: last_line(OV_PYTHON, HERE + "/ov.py", OV_MODEL, READ, WRITE, REPS),
    "LiteRT-LM": lambda: last_line(LITERT_PYTHON, HERE + "/litert.py", LITERT_MODEL, READ, WRITE),
}


def blood_chat(prompt, *flags):
    err = output(BLOOD, "run", MODEL, "--greedy", "--ignore-eos", "-n", CHAT, *flags, "--", prompt)[1]
    read, write = re.search(r"prompt \d+ tokens, ([\d.]+) tok/s; generated \d+ tokens, ([\d.]+) tok/s", err).groups()
    return [float(read)], [float(write)]


def free_port():
    """A port that was just used can stay blocked for a minute, so every server gets a new one."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def start_server(port, *flags, folder=LLAMA):
    """Starts llama-server and waits until the model is loaded."""
    p = subprocess.Popen([folder + "/llama-server", "-m", MODEL, "-t", "4", "-c", "2048", "-np", "1", "-fa", "on", "--host", "127.0.0.1",
                          "--port", str(port), *flags], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(240):
        if p.poll() is not None: raise RuntimeError(f"the server quit with status {p.returncode}")
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2)
            return p
        except OSError: time.sleep(0.25)
    p.kill()
    p.wait()
    raise RuntimeError("the server did not start")


def server_chat(prompt, *flags, folder=LLAMA):
    port = free_port()
    p = start_server(port, *flags, folder=folder)
    try:
        text = f"<|startoftext|><|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n<think>\n"
        body = {"prompt": text, "n_predict": CHAT, "temperature": 0, "cache_prompt": False, "ignore_eos": True}
        request = urllib.request.Request(f"http://127.0.0.1:{port}/completion", json.dumps(body).encode(), {"Content-Type": "application/json"})
        t = json.load(urllib.request.urlopen(request, timeout=600))["timings"]
        return [t["prompt_per_second"]], [t["predicted_per_second"]]
    finally:
        p.terminate()
        p.wait()


CHATS = {
    "lfm3.blood": blood_chat,
    "lfm3.blood + drafter": lambda p: blood_chat(p, "--draft", DRAFT),
    "llama.cpp": server_chat,
    "ik_llama.cpp": lambda p: server_chat(p, "-rtr", folder=IK),
    "llama.cpp + drafter": lambda p: server_chat(p, "-md", DRAFT, "--spec-type", "draft-dflash2", "--spec-draft-n-max", "3"),
}


def main():
    kind, rounds, path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    if kind == "synthetic": turns = [(n, f, ()) for _ in range(rounds) for n, f in SYNTHETIC.items()]
    else: turns = [(n, f, (p,)) for _ in range(rounds) for p in json.load(open(HERE + "/prompts.json")) for n, f in CHATS.items()]
    results = collections.defaultdict(lambda: {"read": [], "write": []})
    for i, (name, f, args) in enumerate(turns):
        for attempt in range(3):
            try:
                read, write = f(*args)
                break
            except (OSError, RuntimeError) as e:
                print(f"{name} failed: {e}", file=sys.stderr, flush=True)
        else: sys.exit(f"{name} failed three times")
        results[name]["read"] += read
        results[name]["write"] += write
        json.dump(results, open(path, "w"), indent=1)
        print(f"{i + 1}/{len(turns)} {name}: read {read}, write {write}", file=sys.stderr, flush=True)
    for name, r in results.items():
        print(f"{name:22s}" + "".join(f"  {k} median {statistics.median(v):6.1f}  best {max(v):6.1f}" for k, v in r.items()))


if __name__ == "__main__": main()
