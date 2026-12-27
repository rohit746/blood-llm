<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
  <img src="assets/header-light.svg" width="560" alt="lfm3.blood">
</picture>

**One model. One CPU. Every byte of the engine in Blood.**

Runs LFM3-1.7B without a GPU, and with no C, assembly or BLAS kernels to lean on.

<p>
  <a href="https://github.com/anomalyco/blood"><img src="https://img.shields.io/badge/Blood-0.0.24-d11a2f?style=flat-square&labelColor=16090c" alt="Blood 0.0.24"></a>
  <img src="https://img.shields.io/badge/Linux-x86--64_+_AVX2-d11a2f?style=flat-square&labelColor=16090c" alt="Linux, x86-64 with AVX2">
  <img src="https://img.shields.io/badge/weights-GGUF_Q4__0-d11a2f?style=flat-square&labelColor=16090c" alt="GGUF Q4_0 weights">
  <img src="https://img.shields.io/badge/binary-676_KB-d11a2f?style=flat-square&labelColor=16090c" alt="676 KB binary">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-d11a2f?style=flat-square&labelColor=16090c" alt="MIT license"></a>
</p>

[Quick start](#quick-start) · [Benchmarks](#benchmarks) · [How it works](#how-it-works) · [Correctness](#correctness) · [Limits](#limits)

<img src="assets/race.svg" width="840" alt="The same prompt in both engines. lfm3.blood writes 96 tokens in 4.1 seconds, llama.cpp writes the same 96 tokens in 7.5 seconds.">

<sub>A replay at real speed: the median of 9 recorded runs of each engine, same weights, 4 threads each. LFM3 thinks before it answers, so this is the start of its thoughts.</sub>

</div>

**lfm3.blood** is an inference engine for a single model: [LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B) by
Liquid AI. Supporting nothing else leaves room to tune everything for it. It loads the official GGUF file, tokenizes,
runs the network and samples, and all of that is written in [Blood](https://github.com/anomalyco/blood).

- **Fast on cheap hardware.** On a 4 vCPU server it generates about 1.6 times as fast as llama.cpp and ik_llama.cpp do with the same file.
- **Guesses ahead.** With the optional drafter it checks several tokens in one pass. The output stays the same, bit for bit.
- **Repeatable.** Neither the batch size, the number of threads nor the drafter changes a single bit of the result.
- **Checked.** Tokens and predictions are compared with llama.cpp on the same weights. See [Correctness](#correctness).

> [!NOTE]
> This is an experiment in how far Blood can be pushed, on a language that is itself pre-alpha. It is an independent
> project, not affiliated with Liquid AI or the makers of Blood.

## Quick start

You need [Blood 0.0.24](https://github.com/anomalyco/blood), Clang 16 or newer, a CPU with AVX2, FMA and F16C, and about 2 GB of free memory.

```sh
git clone https://github.com/rohit746/lfm3.blood && cd lfm3.blood
blood build -o lfm3

curl -LO https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF/resolve/main/LFM3-1.7B-QAD-Q4_0.gguf
./lfm3 run LFM3-1.7B-QAD-Q4_0.gguf "Why is the sky blue? One sentence."
```

```text
We need to answer: "Why is the sky blue? One sentence." The user asks for a one-sentence explanation. […]</think>
The sky is blue because molecules in Earth’s atmosphere scatter short‑wavelength blue light much more
efficiently than other colors—a process called Rayleigh scattering—so the scattered light reaching our
eyes from every direction is predominantly blue.
```

LFM3 thinks before it answers, so its thoughts come first.

### Add the drafter

The [DFlash2 drafter](https://huggingface.co/LiquidAI/LFM3-1.7B-DFlash2-GGUF) is a small second model (232 MB) that guesses the next few tokens:

```sh
curl -LO https://huggingface.co/LiquidAI/LFM3-1.7B-DFlash2-GGUF/resolve/main/LFM3-1.7B-DFlash2-Q4_0.gguf
./lfm3 run LFM3-1.7B-QAD-Q4_0.gguf --draft LFM3-1.7B-DFlash2-Q4_0.gguf "Why is the sky blue?"
```

### Commands

| Command | What it does |
|---|---|
| `lfm3 run MODEL [options] PROMPT` | Answers one chat message |
| `lfm3 bench MODEL [options]` | Measures reading and generating speed |
| `lfm3 tokens MODEL TEXT` | Prints the token ids of a text |
| `lfm3 dump MODEL IDS OUT` | Writes the final state of every token, for comparisons |

<details>
<summary><b>Options</b></summary>

| Option | Meaning | Default |
|---|---|---|
| `-t N` | Threads | 4 |
| `-n N` | Most tokens to generate | 1024 (`bench`: 64) |
| `-p N`, `-r N` | `bench`: prompt tokens and repetitions | 256, 5 |
| `--system TEXT` | System message | none |
| `--greedy` | Always take the best token | off |
| `--temp X`, `--top-k N` | Sampling temperature and number of candidates | 0.1, 50 |
| `--penalty X` | Repetition penalty | 1.1 |
| `--seed N` | Random seed | 1 |
| `--draft FILE` | Drafter to guess ahead with | none |
| `--guesses N`, `--sure X` | Most tokens to guess, and how likely the whole guess must be | 3, 0.4 |
| `--raw` | Continue the text as it is, without the chat format | off |
| `--ids`, `--ignore-eos` | Print token ids; keep going after the end of the answer | off |

</details>

## Benchmarks

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/benchmark-dark.svg">
  <img src="assets/benchmark-light.svg" width="840" alt="Median tokens per second on chat prompts. Generating: lfm3.blood with drafter 23.8, lfm3.blood 22.7, ik_llama.cpp 14.4, llama.cpp 13.7, llama.cpp with drafter 10.5. Reading: 69.3, 69.9, 42.4, 34.3 and 29.9.">
</picture>
</div>

Medians in tokens per second, measured in December 2026 on a VPS with 4 vCPUs of a first-generation AMD EPYC and 8 GB
of memory. Every engine used 4 threads, and they took turns so that all of them shared the machine's noise.

**Chat prompts.** 12 prompts of 20 to 40 tokens, 96 greedy tokens each, 24 runs per engine:

| Engine | Reading | Generating |
|---|---:|---:|
| **lfm3.blood + drafter** | 69.3 | **23.8** |
| **lfm3.blood** | **69.9** | 22.7 |
| ik_llama.cpp | 42.4 | 14.4 |
| llama.cpp | 34.3 | 13.7 |
| llama.cpp + drafter | 29.9 | 10.5 |

**Random tokens**, as `llama-bench` does it. 256 to read, 32 to generate, 16 runs per engine (8 for LiteRT-LM):

| Engine | Reading | Generating |
|---|---:|---:|
| **lfm3.blood** | **72.1** | **17.2** |
| ik_llama.cpp | 63.0 | 15.6 |
| llama.cpp | 49.3 | 16.4 |
| OpenVINO | 44.4 | 6.3 |
| LiteRT-LM | 26.3 | 10.4 |

> [!NOTE]
> **How to read these numbers**
> - The server is shared, and single runs vary by a factor of two. Every sample is in [`bench/results`](bench/results).
> - Generating after random tokens is nearly a tie with llama.cpp (11 of 16 turns won). It is this engine's worst case:
>   random text leaves tens of thousands of tokens in the running, so the shortcut in the output layer stops paying.
> - The drafter's gain is small and depends on the text. It was faster in 16 of these 24 runs, and in 22 of 24 in an earlier session.
> - The kernels have since changed how they access memory. In direct comparisons the current build was as fast, within the noise.
> - These results are for one machine. CPUs with AVX-512 or VNNI favor engines that use them, and this one doesn't.

<details>
<summary><b>Versions, settings and how to repeat it</b></summary>

- llama.cpp `fd36a77` with `-fa 1` and ik_llama.cpp `8de58ee` with `-rtr 1`: the fastest of ten settings tried. Both ran the same Q4_0 file as lfm3.blood.
- OpenVINO GenAI 2026.5.1 with its SDPA attention, on [OpenVINO/LFM3-1.7B-int4-ov](https://huggingface.co/OpenVINO/LFM3-1.7B-int4-ov).
- LiteRT-LM 0.21.0 with YNNPACK, on the int4 file of [litert-community/LFM3-1.7B-LiteRT](https://huggingface.co/litert-community/LFM3-1.7B-LiteRT).

`bench/compare.py` takes the paths of engines and models from environment variables, listed at its top.

```sh
python3 bench/compare.py synthetic 8 bench/results/synthetic.json
python3 bench/compare.py chat 2 bench/results/chat.json
python3 bench/chart.py    # redraws the chart above

cd bench && python3 record.py && python3 race.py    # records and redraws the race at the top
```

</details>

## How it works

```mermaid
flowchart LR
    P[Prompt] --> T[Tokenizer] --> L["24 layers<br/>13 convolution · 11 attention"]
    L --> S["Screen 128,000 tokens<br/>by the signs of their weights"] --> E["Exact scores for<br/>the few that could win"] --> C[Sampler] --> O[Text]
    C -. last token .-> D["Drafter<br/>guesses up to 3"] -. checked in one pass .-> L
```

Generating is limited by memory, because every pass reads all 825 MB of packed weights. Reading a prompt is limited by
arithmetic. The two need different tricks:

- **Weights packed for one instruction.** A 32-byte load holds two columns of 16 rows, so one `vpmaddubsw` works on all
  16 rows. The sums may wrap around in 16 bits: they start at `-8 * sum(x)`, which cancels the offset of the 4-bit
  weights, and the true sum always fits. One core does 42 to 52 billion multiply-adds per second, close to the most
  this CPU's integer multiplier can do.
- **An instruction Blood doesn't have.** There is no intrinsic for `vpmaddubsw`, so [`dot.blood`](dot.blood) spells it
  out in exactly the shape LLVM recognizes.
- **Loads without hidden calls.** Reading through a pointer checks it for null in a helper that the compiler
  doesn't always inline, and in the innermost loop that call cost two thirds of the speed. The kernels copy fixed-size
  blocks into local arrays instead, which LLVM turns into plain vector loads.
- **Fetching ahead.** Asking for weights 4.5 KB early raised generation from 26 to 34 tokens per second in the best passes.
- **A two-step output layer.** Scoring all 128,000 tokens exactly would read another 215 MB per token. A 33 MB table
  with only the signs of the weights finds the few hundred that could win, and only those get exact scores.
- **A team of threads that spins.** A pass has about 150 parallel steps, many shorter than 50 microseconds, which is too
  short for a scheduler. Threads that wait too long offer their core to other programs.
- **Careful guessing.** The drafter stops when all of its guesses being right gets less likely than 40%. That was the best rule on recorded text.

<details>
<summary><b>Where to find what</b></summary>

| File | Contents |
|---|---|
| [`main.blood`](main.blood), [`args.blood`](args.blood) | Commands, the main loop and options |
| [`gguf.blood`](gguf.blood), [`mem.blood`](mem.blood) | GGUF reader, file maps and huge pages |
| [`bpe.blood`](bpe.blood), [`unicode.blood`](unicode.blood) | Tokenizer |
| [`model.blood`](model.blood), [`attention.blood`](attention.blood) | The network, phase by phase |
| [`kernel.blood`](kernel.blood), [`dot.blood`](dot.blood), [`vec.blood`](vec.blood) | 4-bit matrix kernels and vector math |
| [`head.blood`](head.blood), [`sample.blood`](sample.blood) | Two-step output layer and sampler |
| [`draft.blood`](draft.blood) | DFlash2 drafter |
| [`team.blood`](team.blood) | Threads |
| [`bench/`](bench) | Comparison with other engines |

</details>

## Correctness

Compared with llama.cpp on the same file:

| Check | Result |
|---|---|
| Tokenizer, 10 texts with about 89,000 tokens, random Unicode included | Identical |
| Best next token over 225 positions | 96.9% agree. llama.cpp agrees with itself at 97.8% when only its batch size changes |
| Mean loss on that text | 1.784, against 1.786 to 1.789 |
| Two-step output layer against a full search, 3,895 states | Same best token every time |

`blood test` checks the kernels against the definition of Q4_0, and the tokenizer, sampler, file reader and options.

## Limits

- It runs LFM3-1.7B in Q4_0 and nothing else.
- It needs Linux on x86-64 with AVX2.
- `run` answers one message and exits. There is no chat session and no server.

## License and credits

The code is under the [MIT license](LICENSE).

The model and the drafter are by [Liquid AI](https://huggingface.co/LiquidAI), under the
[LFM Open License](https://huggingface.co/LiquidAI/LFM3-1.7B/blob/main/LICENSE). They are not part of this repository.
[llama.cpp](https://github.com/ggml-org/llama.cpp) is the reference this engine is checked against.
