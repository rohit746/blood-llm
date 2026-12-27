"""Draws assets/race.svg: both engines answering side by side, replayed at the speed recorded in results/race.json."""
import html, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
RED, DIM, INK, SOFT, PANEL, EDGE = "#e5344a", "#6e7681", "#e6edf3", "#9198a1", "#0d1117", "#30363d"
PANES = {"lfm3.blood": (0, RED), "llama.cpp": (426, DIM)}
WIDTH, PANE, CHAR, COLUMNS, LINE, TOP, HOLD = 840, 414, 7.2, 53, 18, 84, 3.5


def words(run):
    """Splits the text into words, each with the time its first token came."""
    out = []
    for t, piece in run:
        for i, part in enumerate(piece.split(" ")):
            if i or not out: out.append([t, "", []])
            if part: out[-1][2].append((t, part))
    return [w[2] for w in out if w[2]]


def place(run):
    """Yields (time, column, line, text) for each piece, wrapped at COLUMNS."""
    column = line = 0
    for word in words(run):
        size = sum(len(p) for _, p in word)
        if column and column + 1 + size > COLUMNS: column, line = 0, line + 1
        elif column: column += 1
        for t, p in word:
            yield t, column, line, p
            column += len(p)


def main():
    data = json.load(open(HERE + "/results/race.json"))
    cycle = max(r[-1][0] for r in data["runs"].values()) + HOLD
    lines = 1 + max(l for r in data["runs"].values() for _, _, l, _ in place(r))
    bottom = TOP + lines * LINE + 34
    frames, out, n = [], [], 0

    def appear(t):
        nonlocal n
        n += 1
        at = t / cycle * 100
        frames.append(f"@keyframes k{n}{{0%{{opacity:0}}{at:.2f}%,100%{{opacity:1}}}}.k{n}{{animation:k{n} {cycle:.2f}s step-end infinite}}")
        return f'class="k{n}"'

    for name, run in data["runs"].items():
        x, color = PANES[name]
        end = run[-1][0]
        out.append(f'<rect x="{x + .5}" y=".5" width="{PANE - 1}" height="{bottom - 1}" rx="8" fill="{PANEL}" stroke="{EDGE}"/>')
        out.append(f'<text x="{x + 16}" y="28" font-size="14" font-weight="700" fill="{color if color == RED else INK}">{name}</text>')
        out.append(f'<text x="{x + 16}" y="54" fill="{SOFT}">&gt; {html.escape(data["prompt"])}</text>')
        out.append(f'<text x="{x + PANE - 16}" y="28" text-anchor="end" font-weight="700" fill="{color if color == RED else INK}" {appear(end)}>{data["tokens"]} tokens in {end:.1f} s</text>')
        for t, column, line, piece in place(run):
            out.append(f'<text x="{x + 16 + column * CHAR:.1f}" y="{TOP + line * LINE}" textLength="{len(piece) * CHAR:.1f}" fill="{INK}" {appear(t)}>{html.escape(piece)}</text>')
        n += 1
        steps = "".join(f"{run[i][0] / cycle * 100:.2f}%{{transform:scaleX({(i + 1) / len(run):.3f})}}" for i in range(0, len(run) - 1, 8))
        frames.append(f"@keyframes k{n}{{0%{{transform:scaleX(0)}}{steps}{end / cycle * 100:.2f}%,100%{{transform:none}}}}.k{n}{{transform-origin:{x + 16}px 0;animation:k{n} {cycle:.2f}s linear infinite}}")
        out.append(f'<rect x="{x + 16}" y="{bottom - 20}" width="{PANE - 32}" height="4" rx="2" fill="{EDGE}"/>')
        out.append(f'<rect x="{x + 16}" y="{bottom - 20}" width="{PANE - 32}" height="4" rx="2" fill="{color}" class="k{n}"/>')
    spoken = " and ".join(f"{name} {run[-1][0]:.1f} seconds" for name, run in data["runs"].items())
    with open(HERE + "/../assets/race.svg", "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {bottom}" width="{WIDTH}" height="{bottom}" '
                f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,\'Liberation Mono\',monospace" font-size="12" role="img">\n'
                f'<title>The same answer from both engines: {spoken}</title>\n'
                f'<style>@media (prefers-reduced-motion: no-preference) {{\n' + "\n".join(frames) + "\n}</style>\n" + "\n".join(out) + "\n</svg>\n")


if __name__ == "__main__": main()
