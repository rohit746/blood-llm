"""Draws assets/benchmark-light.svg and assets/benchmark-dark.svg from results/chat.json."""
import json, os, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
THEMES = {
    "light": dict(ink="#1f2328", soft="#59636e", mine="#c026d3", other="#afb8c1", line="#d1d9e0"),
    "dark": dict(ink="#f0f6fc", soft="#9198a1", mine="#d946ef", other="#4c5561", line="#3d444d"),
}
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
NAMES, FULL, ROW = 150, 190, 28


def panel(rows, title, x, top, c):
    out = [f'<text x="{x}" y="24" font-size="14" font-weight="600" fill="{c["ink"]}">{title}</text>']
    base = x + NAMES
    for i, (name, value) in enumerate(rows):
        y, mine = 44 + i * ROW, name.startswith("blood")
        w = value / top * FULL
        out.append(f'<text x="{x}" y="{y + 14}" font-size="13" fill="{c["ink" if mine else "soft"]}"{" font-weight=" + chr(34) + "600" + chr(34) if mine else ""}>{name}</text>')
        out.append(f'<path d="M{base} {y + 2}h{w - 4:.1f}a4 4 0 0 1 4 4v8a4 4 0 0 1 -4 4h-{w - 4:.1f}z" fill="{c["mine" if mine else "other"]}"/>')
        out.append(f'<text x="{base + w + 8:.1f}" y="{y + 14}" font-size="13" fill="{c["ink"]}">{value:.1f}</text>')
    out.append(f'<path d="M{base} 40v{len(rows) * ROW}" stroke="{c["line"]}"/>')
    return out


def main():
    results = json.load(open(HERE + "/results/chat.json"))
    data = {k: sorted(((n, statistics.median(r[k])) for n, r in results.items()), key=lambda r: -r[1]) for k in ("write", "read")}
    height = 44 + ROW * len(results) + 34
    for theme, c in THEMES.items():
        spoken = "; ".join(f"{n} {v:.1f}" for n, v in data["write"])
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 {height}" width="840" height="{height}" font-family="{FONT}" role="img">',
               f"<title>Tokens per second when generating: {spoken}</title>"]
        out += panel(data["write"], "Generating", 8, max(v for _, v in data["write"]), c)
        out += panel(data["read"], "Reading the prompt", 440, max(v for _, v in data["read"]), c)
        out.append(f'<text x="8" y="{height - 8}" font-size="12" fill="{c["soft"]}">Median tokens per second on 12 chat prompts, higher is better. AMD EPYC (Zen 1), 4 vCPUs.</text></svg>')
        with open(f"{HERE}/../assets/benchmark-{theme}.svg", "w") as f: f.write("\n".join(out) + "\n")


if __name__ == "__main__": main()
