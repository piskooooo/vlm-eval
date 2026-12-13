"""Generate Field Cards into a NEW directory. Only regeneration needs Pillow."""

import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

# Original block lettering. Seven rows of five bits, two hex digits per row.
GLYPHS = {
    "A": "0e11111f111111",
    "B": "1e11111e11111e",
    "C": "0f10101010100f",
    "D": "1e11111111111e",
    "E": "1f10101e10101f",
    "F": "1f10101e101010",
    "G": "0f10101311110f",
    "H": "1111111f111111",
    "I": "1f04040404041f",
    "J": "0702020212120c",
    "K": "11121418141211",
    "L": "1010101010101f",
    "M": "111b1515111111",
    "N": "11191515131111",
    "O": "0e11111111110e",
    "P": "1e11111e101010",
    "Q": "0e11111115120d",
    "R": "1e11111e141211",
    "S": "0f10100e01011e",
    "T": "1f040404040404",
    "U": "1111111111110e",
    "V": "11111111110a04",
    "W": "1111111515150a",
    "X": "11110a040a1111",
    "Y": "11110a04040404",
    "Z": "1f01020408101f",
    "0": "0e11131519110e",
    "1": "040c040404040e",
    "2": "0e11010204081f",
    "3": "1e01010e01011e",
    "4": "02060a121f0202",
    "5": "1f10101e01011e",
    "6": "0e10101e11110e",
    "7": "1f010204080808",
    "8": "0e11110e11110e",
    "9": "0e11110f01010e",
    ".": "00000000000606",
    " ": "00000000000000",
    "-": "0000001f000000",
}
INK, PAPER, WHITE = "#192d43", "#f6f4ed", "#ffffff"
COLORS = {
    "blue": "#2167d7",
    "green": "#138449",
    "red": "#d92d35",
    "orange": "#f78419",
    "purple": "#8c40c4",
}


def lettering(d, x, y, message, size, color=INK):
    for char in message:
        for row, bits in enumerate(bytes.fromhex(GLYPHS[char])):
            for col in range(5):
                if bits & (16 >> col):
                    a, b = x + col * size, y + row * size
                    d.rectangle((a, b, a + size - 1, b + size - 1), color)
        x += 6 * size


def symbol(d, x, y, shape, color, r):
    if shape == "triangle":
        d.polygon([(x, y - r), (x - r, y + r), (x + r, y + r)], color)
    else:
        method = d.ellipse if shape == "circle" else d.rectangle
        method((x - r, y - r, x + r, y + r), color)


def document(d, i):
    number = [
        "K271",
        "F609",
        "T814",
        "R503",
        "H962",
        "X138",
        "D475",
        "M320",
        "V756",
        "J084",
    ][i]
    cents = [3865, 901, 12040, 5800, 1739, 4507, 2980, 614, 8525, 10492][i]

    def money(n):
        return f"{n // 100}.{n % 100:02d}"

    x = 60 + (i % 3) * 18
    d.rectangle((x + 9, 34, x + 489, 462), "#c1c8c5")
    d.rectangle((x, 24, x + 480, 452), WHITE)
    accent = list(COLORS.values())[i % 5]
    d.rectangle((x, 24, x + 480, 107), accent if i % 2 else INK)
    lettering(d, x + 24, 47, "INVOICE " + number, 6, WHITE)
    lettering(d, x + 24, 140, "ORDER  " + str(3542 + i * 41), 4)
    for j, (label, amount) in enumerate([("GOODS", cents - 350), ("SHIPPING", 350)]):
        y = 200 + 55 * j
        lettering(d, x + 24, y, label, 5)
        lettering(d, x + 458 - 30 * len(money(amount)), y, money(amount), 5)
    d.rectangle((x + 24, 321, x + 456, 325), accent)
    lettering(d, x + 24, 360, "TOTAL", 6)
    lettering(d, x + 458 - 36 * len(money(cents)), 360, money(cents), 6)
    return {"invoice": number, "total": money(cents)}


def product(d, i):
    kind = [
        "mug",
        "bottle",
        "book",
        "pencil",
        "bag",
        "book",
        "mug",
        "bag",
        "bottle",
        "pencil",
    ][i]
    name = [
        "blue",
        "red",
        "green",
        "purple",
        "orange",
        "blue",
        "orange",
        "purple",
        "green",
        "red",
    ][i]
    paint = COLORS[name]
    d.ellipse((145, 378, 495, 416), "#dad9d1")
    if kind == "mug":
        x = 373 if i == 0 else 157
        d.rounded_rectangle((x, 165, x + 112, 308), 48, PAPER, paint, 25)
        x = 172 if i == 0 else 250
        d.rounded_rectangle((x, 128, x + 220, 390), 45, paint)
        d.ellipse((x, 100, x + 220, 165), WHITE, paint, 10)
        d.ellipse((x + 18, 120, x + 202, 155), "#65422b")
    elif kind == "bottle":
        d.rounded_rectangle((237, 146, 403, 396), 45, paint)
        d.rectangle((285, 82, 355, 160), paint)
        d.rounded_rectangle((278, 52, 362, 98), 8, INK)
        d.rounded_rectangle((255, 189, 265, 309), 5, WHITE)
    elif kind == "book":
        d.rounded_rectangle((187, 75, 453, 396), 17, paint)
        d.rounded_rectangle((195, 346, 448, 389), 15, WHITE)
        for y in (359, 370, 381):
            d.line((217, y, 445, y), "#acb7c7", 2)
        d.line((219, 79, 219, 345), INK, 6)
        lettering(d, 252, 149, "ATLAS", 6, WHITE)
    elif kind == "pencil":
        d.polygon([(275, 156), (365, 156), (320, 46)], "#deb87a")
        d.polygon([(305, 83), (335, 83), (320, 46)], INK)
        d.rounded_rectangle((275, 336, 365, 402), 15, "#f59098")
        d.rectangle((275, 150, 365, 350), paint)
        d.line((298, 150, 298, 342), WHITE, 5)
        d.rectangle((275, 340, 365, 365), "#818d9c")
    else:
        d.arc((240, 66, 400, 260), 180, 360, INK, 16)
        d.polygon([(187, 164), (453, 164), (485, 394), (155, 394)], paint)
        for x in (248, 392):
            d.ellipse((x - 9, 180, x + 9, 198), WHITE)
    return {"object": kind, "color": name}


def sign(d, i):
    word = [
        "CEDAR",
        "NORTH",
        "RIVER",
        "HILL",
        "WEST",
        "MAPLE",
        "PARK",
        "LAKE",
        "PINE",
        "EAST",
    ][i]
    code = [
        "B-704",
        "R-261",
        "T-819",
        "K-093",
        "M-417",
        "D-682",
        "F-358",
        "H-925",
        "V-146",
        "X-570",
    ][i]
    paint = [INK, "#184b38", "#623050"][i % 3]
    d.rectangle((297, 300, 343, 479), "#a4afae")
    d.rounded_rectangle((34, 60, 606, 354), 30, paint)
    d.rounded_rectangle((47, 73, 593, 341), 21, outline=WHITE, width=4)
    lettering(d, 326 - 39 * len(word), 109, word, 13, WHITE)
    lettering(d, 190, 239, code, 9, "#ffdf82")
    return {"word": word, "code": code}


def counts(d, i):
    circles, squares = [
        (3, 2),
        (1, 5),
        (0, 4),
        (6, 1),
        (2, 3),
        (4, 0),
        (5, 4),
        (2, 6),
        (7, 2),
        (4, 3),
    ][i]
    shapes = ["circle"] * circles + ["square"] * squares + ["triangle"] * (1 + i % 3)
    for j, shape in enumerate(shapes):
        index = (j * 5 + 7 * i) % 12
        x = 91 + 151 * (index % 4) + (j * 7) % 19 - 9
        y = 89 + 151 * (index // 4) + (j * 13) % 23 - 11
        symbol(
            d, x, y, shape, list(COLORS.values())[(j + i) % 5], 37 + ((j + i) * 7) % 20
        )
    return {"circles": str(circles), "squares": str(squares)}


def position(d, i):
    direction = [
        "left",
        "above",
        "below",
        "right",
        "above",
        "left",
        "right",
        "below",
        "right",
        "above",
    ][i]
    name = [
        "red",
        "green",
        "blue",
        "orange",
        "purple",
        "blue",
        "green",
        "red",
        "purple",
        "orange",
    ][i]
    dx, dy = {
        "left": (-224, 0),
        "right": (224, 0),
        "above": (0, -206),
        "below": (0, 206),
    }[direction]
    x, y = 310 + (i % 3 - 1) * 40, 240 + (i % 2) * 12
    symbol(d, x - dx // 2, y - dy // 2, "square", INK, 58)
    symbol(d, x + dx // 2, y + dy // 2, "circle", COLORS[name], 61)
    symbol(d, 82 if i % 2 else 555, 60 if i % 3 else 421, "triangle", "#a8adb0", 29)
    return {"direction": direction, "color": name}


def uncertainty(d, i):
    code = [
        "V71",
        "absent",
        "unknown",
        "not_applicable",
        "K29",
        "D84",
        "unknown",
        "absent",
        "not_applicable",
        "R36",
    ][i]
    mark = [
        "square",
        "triangle",
        "circle",
        "square",
        "circle",
        "triangle",
        "square",
        "circle",
        "triangle",
        "circle",
    ][i]
    d.rounded_rectangle((56, 81, 584, 399), 28, WHITE, INK, 5)
    symbol(d, 162, 240, mark, "#2167d7", 72)
    if code != "not_applicable":
        lettering(d, 284, 148, "CODE", 6)
        d.rectangle((276, 213, 534, 332), PAPER, INK, 3)
        if code != "absent":
            lettering(d, 318, 242, "A12" if code == "unknown" else code, 9)
        if code == "unknown":
            d.rectangle((288, 222, 522, 320), INK)
    return {"code": code, "mark": mark}


TASKS = {
    "documents": (
        document,
        "Read invoice (the ID after INVOICE) and total (the final amount, two decimals, no currency sign).",
    ),
    "objects": (
        product,
        "Identify object (mug, bottle, pencil, bag or book) and color (main body, basic English color).",
    ),
    "signs": (
        sign,
        "Read word (top line) and code (bottom line, including the hyphen).",
    ),
    "counts": (
        counts,
        "Count circles and squares separately. Ignore triangles. Use decimal digits, including zero.",
    ),
    "positions": (
        position,
        "Give direction of the circle relative to the square (left, right, above or below) and color of the circle in basic English.",
    ),
    "uncertainty": (
        uncertainty,
        "Read code from the CODE box and mark (blue shape name). Return null for a blank, covered or missing box.",
    ),
}


def generate(destination):
    destination.mkdir(parents=True)
    for group, (name, (task, instruction)) in enumerate(TASKS.items()):
        items = []
        for i in range(10):
            key = f"{10 * group + i + 1:03}"
            image = Image.new("RGB", (640, 480), PAPER)
            values = task(ImageDraw.Draw(image), i)
            image.save(destination / (key + ".png"))
            truth = {
                k: (
                    {"state": v}
                    if v in ("unknown", "absent", "not_applicable")
                    else {"state": "value", "value": v}
                )
                for k, v in values.items()
            }
            items.append({"id": key, "images": [key + ".png"], "truth": truth})
        prompt = (
            instruction
            + " Return only a JSON object with keys "
            + ", ".join(items[0]["truth"])
        )
        prompt += ". Each value must be a string or null if unreadable."
        manifest = {
            "schema_version": 1,
            "version": "1",
            "dataset_id": "fieldcards-" + name,
            "prompt": prompt,
            "items": items,
        }
        (destination / (name + ".json")).write_text(
            json.dumps(manifest, indent=2) + "\n"
        )
    sources = [*destination.iterdir(), Path(__file__)]
    hashes = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(sources)
    }
    (destination / "provenance.json").write_text(
        json.dumps({"sha256": hashes}, indent=2) + "\n"
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: generate.py NEW_DIRECTORY")
    generate(Path(sys.argv[1]))
