"""Draws the logo, the icon and the header of the README: assets/{icon,header-light,header-dark}.svg.

Every block is one of 16 reds, like the weights of the model, which are 4 bits each.
"""
import os, random

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
LETTERS = {
    "l": ["##", "##", "##", "##", "##", "##", "##"],
    "f": [".###", "##..", "####", "##..", "##..", "##..", "##.."],
    "m": ["......", "......", "#####.", "##.#.#", "##.#.#", "##.#.#", "##.#.#"],
    "3": ["####.", "...##", "...##", ".###.", "...##", "...##", "####."],
    ".": ["..", "..", "..", "..", "..", "##", "##"],
    "b": ["##...", "##...", "####.", "##.##", "##.##", "##.##", "####."],
    "o": [".....", ".....", ".###.", "##.##", "##.##", "##.##", ".###."],
    "d": ["...##", "...##", ".####", "##.##", "##.##", "##.##", ".####"],
}
DROP = ["....#....", "....#....", "...###...", "...###...", "..#####..", ".#######.", ".#######.", "#########", "#########", "#########", ".#######.", "..#####.."]
CSS = """<style>
@keyframes fall { 0%, 55% { transform: translateY(0); opacity: 0 } 58% { opacity: 1 } 92% { opacity: 1 } 100% { transform: translateY(36px); opacity: 0 } }
.d { opacity: 0; animation: fall 5s ease-in infinite }
@media (prefers-reduced-motion: reduce) { .d { animation: none } }
</style>"""


def red(level):
    """Color `level` of 16, from dark to bright."""
    low, high = (122, 10, 26), (240, 62, 80)
    return "#" + "".join(f"{round(a + (b - a) * level / 15):02x}" for a, b in zip(low, high))


def block(x, y, size, rng):
    return f'<rect x="{x}" y="{y}" width="{size - 2}" height="{size - 2}" rx="2" fill="{red(rng.randint(3, 15))}"/>'


def header(dot):
    rng, size, out, x = random.Random(4), 12, [], 0
    for letter in "lfm3.blood":
        rows = LETTERS[letter]
        for c in range(len(rows[0])):
            for r in range(7):
                if rows[r][c] == "#": out.append(block(x + c * size, 8 + r * size, size, rng) if letter != "." else
                                                 f'<rect x="{x + c * size}" y="{8 + r * size}" width="10" height="10" rx="2" fill="{dot}"/>')
        x += (len(rows[0]) + 1) * size
    width = x - size - 2
    # Thinner blocks run down below a few letters, and drops fall from them.
    for i, (at, length) in enumerate(((0, 2), (108, 1), (204, 2), (288, 1), (408, 2), (540, 1))):
        for r in range(length + 1):
            side, last = 7 - 2 * r + (r == length), r == length
            moving = f' class="d" style="animation-delay:{i * 1.7 % 5:.1f}s"' if last else ""
            out.append(f'<rect x="{at + (10 - side) / 2}" y="{95 + r * 10}" width="{side}" height="{side}" rx="2" fill="{red(rng.randint(5, 15))}"{moving}/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 160" width="{width}" height="160" role="img"><title>lfm3.blood</title>{CSS}\n' + "\n".join(out) + "\n</svg>\n"


def icon():
    rng, size = random.Random(9), 4
    out = [f'<rect x="{14 + c * size}" y="{8 + r * size}" width="3.4" height="3.4" rx=".7" fill="{red(rng.randint(3, 15))}"/>'
           for r, row in enumerate(DROP) for c, on in enumerate(row) if on == "#"]
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">\n<rect width="64" height="64" rx="14" fill="#16090c"/>\n' + "\n".join(out) + "\n</svg>\n"


def save(name, text):
    with open(os.path.join(ASSETS, name), "w") as f: f.write(text)


if __name__ == "__main__":
    save("header-light.svg", header("#1f2328"))
    save("header-dark.svg", header("#f0f6fc"))
    save("icon.svg", icon())
