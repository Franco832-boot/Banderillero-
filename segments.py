"""Siete segmentos por celda y punto decimal independiente."""

STROKES = {
    "a": (1, 0, 9, 0), "b": (10, 1, 10, 8), "c": (10, 10, 10, 17),
    "d": (9, 18, 1, 18), "e": (0, 17, 0, 10), "f": (0, 8, 0, 1),
    "g": (1, 9, 9, 9),
}
GLYPHS = dict(zip("0123456789", ("abcdef", "bc", "abdeg", "abcdg", "bcfg",
                                  "acdfg", "acdefg", "abc", "abcdefg", "abcdfg")))
# Aproximaciones para las etiquetas heredadas del simulador.
GLYPHS.update(dict(A="abcefg", B="cdefg", C="adef", D="bcdeg", E="adefg",
                   F="aefg", G="acdef", H="bcefg", I="bc", J="bcde", K="cefg",
                   L="def", M="abcef", N="ceg", O="abcdef", P="abefg", Q="abcfg",
                   R="eg", S="acdfg", T="defg", U="bcdef", V="cde", W="bcdef",
                   X="bcefg", Y="bcdfg", Z="abdeg"))
GLYPHS.update({"-": "g", "_": "d", " ": "", "o": "cdeg", "i": "c"})


def draw_field(canvas, center, y, value, scale, color):
    cells = max(1, len(value) - value.count(".") - value.count(","))
    pitch = min(19, 113 / cells)
    unit = min(1.1, pitch / 14) * scale
    x = center - ((cells - 1) * pitch * scale + 10 * unit) / 2
    for char in value:
        if char in ".,":
            dot = x - pitch * scale + 13 * unit
            canvas.create_oval(dot-unit, y+17*unit, dot+unit, y+19*unit,
                               fill=color, outline="", tags="characters")
            continue
        for segment in GLYPHS.get(char, GLYPHS.get(char.upper(), "")):
            x1, y1, x2, y2 = STROKES[segment]
            canvas.create_line(x+x1*unit, y+y1*unit, x+x2*unit, y+y2*unit,
                               width=max(1, 2*unit), fill=color, tags="characters")
        x += pitch * scale
