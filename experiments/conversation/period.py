"""Refine the date field while holding all other proposal heads fixed.
This is an offline generator. Only numeric coefficients ship with the app.
"""

import json, random, sys, hashlib
from pathlib import Path
from unicodedata import normalize
from collections import Counter


def key(text):
    normalized = "".join(x for x in normalize("NFKC", text).casefold() if x.isalnum())
    return hashlib.sha256(normalized.encode()).hexdigest()


def expanded(base):
    rng = random.Random(7914682)

    def word(bank):
        return rng.choice(bank.split("|"))

    old = {key(q) for q, *_ in base}
    result = [[q, period] for q, _, _, _, period in base if period is not None]
    places = {
        "camera": "camera|camera folder|dcim|dcim/camera|camera roll|dcim camera|camera directory",
        "download": "download|downloads|downloads folder|download directory|downloads directory|download folder",
        "documents": "documents|documents folder|docs|docs directory|document folder|documents directory",
    }

    def add(text, period):
        s = word("|||||||hey|ok|hi|ah|yes|ok then|i mean|i guess|i believe|actually|probably|well|sorry|just")
        end = word("|||||||here|please|on my phone|i think|for me|on this one|thanks|on this device|ok")
        q = " ".join((s + " " + text + " " + end).split()) + word("|||||?|.")
        if rng.random() < 0.11:
            options = [j for j in range(len(q) - 1) if q[j].isalpha() and q[j + 1].isalpha()]
            if options:
                i = rng.choice(options)
                q = q[:i] + q[i + 1] + q[i] + q[i + 2 :]
        if key(q) not in old:
            result.append([q, period])
            old.add(key(q))

    for _ in range(3250):
        folder = rng.choice(list(places))
        name = word(places[folder])
        where = word(f"{name}|{name}|the {name}|my {name}")
        prep = word("under|in|inside|on|over in|into")
        who = word(
            "they|these|those|all of those|all of them|they all|the ones i mentioned|the ones we want|"
            "the ones i meant|my shots|the pictures|the ones i took|the photos"
        )
        verb = word(
            "are|should be|were|go|end up|can be found|normally go|would be|might be|should have gone|"
            "get saved|are saved|are stored|got moved|were put|are kept|are filed|usually get saved"
        )
        objects = word(
            "them|all of them|every one of them|the pictures|those|these|the ones i mean|everything"
        )
        person = word("i have|i|i may have|i usually|i would have|i probably|i sometimes")
        add(
            word(
                f"{who} {verb} {prep} {where}|{who} {verb} {prep} {where}|"
                f"{name} is where {who} {verb}|{person} put {objects} {prep} {where}|"
                f"i keep {objects} {prep} {where}|{person} saved {objects} {prep} {where}|"
                f"theyre {prep} {where}|they’re saved {prep} {where}|it is probably {where}|"
                f"that would be {where}|it would be {where}|it’s {where}|"
                f"you will find {objects} {prep} {where}|look {prep} {where}|"
                f"everything is kept {prep} {where}|all {prep} {where}|all from {where}|"
                f"try {where} on my phone|i think it was {where}|could be {where}|use {where} for those"
            ),
            "none",
        )
        if rng.random() < 0.42:
            all_dates = word(
                "all dates|all time|any date|from the beginning|across every date|from any day|"
                "no date filter|regardless of date|from all dates|from all days|all years|any time"
            )
            if rng.random() < 0.15:
                add(all_dates, "all")
            else:
                add(
                    word(
                        f"{where} {all_dates}|{all_dates} in {where}|all photos from {where}, {all_dates}|"
                        f"{who} {verb} {prep} {where}. use {all_dates}|{where} and {all_dates} please|"
                        f"from {where}, search {all_dates}|{where}. now use {all_dates}"
                    ),
                    "all",
                )
    return result


if __name__ == "__main__":
    rows = expanded(json.loads(Path(sys.argv[1]).read_bytes()))
    excluded = set(Path(sys.argv[2]).read_text().splitlines())
    omitted = set(key(row[0]) for row in rows if key(row[0]) in excluded)
    actual = [row for row in rows if key(row[0]) not in omitted]
    if len(sys.argv) == 4:
        Path(sys.argv[3]).write_text("".join(h + "\n" for h in sorted(omitted)))
    print(len(actual), Counter(row[1] for row in actual), file=sys.stderr)
    json.dump(actual, sys.stdout, ensure_ascii=False)
