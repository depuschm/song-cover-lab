"""Reutter's original German words for verse 1 + refrain of "Der Überzieher" (public domain),
one syllable per score note, spelled with English (ARPAbet) phonemes because SoulX-Singer has no
German. Approximations: ü -> UW, ö -> ER, ich-Laut -> SH, ach-Laut -> K, final -er -> AH0,
German s before a vowel -> Z, w -> V, v -> F, st/sp at word start -> SH T / SH P.
"""


def bar(*sy):
    return [(t, p.split()) for t, p in sy]


LYRICS_DE = {
    4: bar(("Ken", "K EH1 N"), ("nen", "N AH0 N")),
    5: bar(("Sie", "Z IY1"), ("denn", "D EH1 N"), ("die", "D IY1"), ("Ge", "G AH0"), ("schich", "SH IH1 SH"),
           ("te", "T AH0"), ("von", "F AO1 N"), ("dem", "D EH1 M")),
    6: bar(("Ü", "UW1"), ("ber", "B AH0"), ("zie", "T S IY1"), ("her", "AH0"), ("schon", "SH OW1 N"),
           ("den", "D EY1 N"), ("sich", "Z IH1 SH")),
    7: bar(("kauf", "K AW1 F"), ("te", "T AH0"), ("der", "D EH1 R"), ("Herr", "HH EH1 R"), ("Fich", "F IH1 SH"),
           ("te", "T AH0"), ("bei", "B AY1"), ("der", "D EH1 R")),
    8: bar(("Fir", "F IH1 R"), ("ma", "M AA0"), ("Stern", "SH T EH1 R N"), ("und", "UH1 N T"), ("Sohn", "Z OW1 N"),
           ("Die", "D IY1"), ("ser", "Z AH0")),
    9: bar(("Pa", "P AA1"), ("le", "L AH0"), ("tot", "T OW1"), ("war'n", "V AA1 R N"), ("Pracht", "P R AA1 K T"),
           ("stück", "SH T UH1 K"), ("und", "UH1 N T"), ("der", "D EH1 R")),
    10: bar(("Preis", "P R AY1 S"), ("war", "V AA1 R"), ("gar", "G AA1 R"), ("nicht", "N IH1 SH T"),
            ("stark", "SH T AA1 R K"), ("neun", "N OY1 N"), ("und", "UH0 N T")),
    11: bar(("vier", "F IY1 R"), ("zig", "T S IH0 SH"), ("Mark", "M AA1 R K"), ("und", "UH1 N T"),
            ("acht", "AA1 K T"), ("zig", "T S IH0 SH"), ("nicht", "N IH1 SH T"), ("mal", "M AA1 L")),
    12: bar(("gan", "G AA1 N"), ("ze", "T S AH0"), ("fünf", "F UH1 N F"), ("zig", "T S IH0 SH"),
            ("Mark", "M AA1 R K"), ("Der", "D EH1 R"), ("Herr", "HH EH1 R")),
    13: bar(("Stern", "SH T EH1 R N"), ("sprach", "SH P R AA1 K"), ("Sein", "Z AY1 N"), ("Sie", "Z IY1"),
            ("froh", "F R OW1"), ("'sist", "S IH1 S T"), ("mein", "M AY1 N")),
    14: bar(("schön", "SH ER1 N"), ("ster", "S T AH0"), ("Pa", "P AA1"), ("le", "L AH0"), ("tot", "T OW1")),
    15: bar(("Geb'n", "G EY1 B N"), ("Sie", "Z IY1")),
    16: bar(("acht", "AA1 K T"), ("auf", "AW1 F"), ("die", "D IY1")),
    17: bar(("Pracht", "P R AA1 K T"), ("'swird", "S V IH1 R T"), ("ge", "G AH0")),
    18: bar(("stohl'n", "SH T OW1 L N"), ("bei", "B AY1"), ("Tag", "T AA1 K"), ("und", "UH1 N T")),
    19: bar(("Nacht", "N AA1 K T"), ("Sind", "Z IH1 N T"), ("Sie", "Z IY1")),
    20: bar(("mal", "M AA1 L"), ("im", "IH1 M"), ("Lo", "L OW0")),
    21: bar(("kal", "K AA1 L"), ("häng'n", "HH EH1 NG N"), ("Sie'n", "Z IY1 N")),
    22: bar(("vor", "F AO1 R"), ("sich", "Z IH1 SH"), ("auf", "AW1 F"), ("im", "IH1 M")),
    23: bar(("Saal", "Z AA1 L"), ("Schau'n", "SH AW1 N"), ("Sie'n", "Z IY1 N")),
    24: bar(("dann", "D AA1 N"), ("im", "IH1"), ("mer", "M AH0")),
    25: bar(("an", "AA1 N"), ("bleibt", "B L AY1 P T"), ("der", "D EH1 R")),
    26: bar(("Ü", "UW1"), ("ber", "B AH0"), ("zie", "T S IY1"), ("her", "AH0")),
    27: bar(("dran", "D R AA1 N"), ("seh'n", "Z EY1 N"), ("Sie", "Z IY1")),
    28: bar(("weg", "V EH1 K"), ("von", "F AO1 N"), ("dem", "D EH1 M")),
    29: bar(("Fleck", "F L EH1 K"), ("ist", "IH1 S T"), ("der", "D EH1 R")),
    30: bar(("Ü", "UW1"), ("ber", "B AH0"), ("zie", "T S IY1"), ("her", "AH0")),
    31: bar(("weg", "V EH1 K")),
}


# v2: closer to German. Short a -> AH1 (English "cup" vowel is nearer German [a] than AA),
# long/short ü -> IY1/IH1 and ö -> EY1 (unrounded, as in Berlin dialect: "Iberzieher", "scheen"),
# vocalised r after a vowel dropped (der, Herr, Mark, gar, war, vor, vier), long e in "dem".
V2 = {
    "Ü": "IY1", "stück": "SH T IH1 K", "fünf": "F IH1 N F", "schön": "SH EY1 N",
    "der": "D EH1", "Der": "D EH1", "Herr": "HH EH1", "Mark": "M AA1 K", "stark": "SH T AA1 K",
    "gar": "G AA1", "war": "V AA1", "war'n": "V AA1 N", "vor": "F AO1", "vier": "F IY1 AH0",
    "dem": "D EY1 M", "acht": "AH1 K T", "Pracht": "P R AH1 K T", "Nacht": "N AH1 K T",
    "dann": "D AH1 N", "an": "AH1 N", "gan": "G AH1 N", "ma": "M AH0",
}
LYRICS_DE2 = {b: [(t, V2[t].split() if t in V2 else p) for t, p in sy] for b, sy in LYRICS_DE.items()}
