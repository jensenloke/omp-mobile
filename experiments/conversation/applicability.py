"""Contrast positive scopes with negative, historical and unsupported readings.

Training only. The client never looks up a user phrase in these tables.
"""

import sys, json, random, hashlib
from pathlib import Path
from unicodedata import normalize
from collections import Counter

rng = random.Random(882441)


def digest(s):
    text = "".join(c for c in normalize("NFKC", s).casefold() if c.isalnum())
    return hashlib.sha256(text.encode()).hexdigest()


def sample(bank):
    return rng.choice(bank.split("|"))


def generate(train):
    data = {}

    def put(q, label):
        text = " ".join(q.lower().split())
        if digest(text) not in data:
            data[digest(text)] = (text, label)

    for q, k, m, folder, period in train:
        if k in ("photo", "scope"):
            put(q, "time" if period == "unclear" else "supported")

    def example(text, label):
        if rng.random() < 0.10:
            pairs = [i for i, c in enumerate(text[:-1]) if c.isalpha() and text[i + 1].isalpha()]
            if pairs:
                i = rng.choice(pairs)
                text = text[:i] + text[i + 1] + text[i] + text[i + 2 :]
        a = sample("|||||hi|ok|hey|could u|please|so|actually|wait|right|i said|now|ah|just")
        b = sample("|||||||thx|ok|ty|please|again|for me|if you can|pls|thanks|thank you|alright")
        put(f"{a} {text} {b}", label)

    def where():
        return sample(
            (
                "dcim|camera|camera roll|the camera directory|dcim/camera|camera folder|my camera|downloads|"
                "download|the downloads folder|download directory|documents|my docs|my documents|"
                "document folder"
            )
        )

    for _ in range(2200):
        x = where()
        noun = sample("photos|pictures|images|photographs|snaps|pics|shots")
        ask = sample(
            "show|list|gather|get|count|search for|find|look at|check|use|open|tell me the size of"
        )
        obj = sample(
            f"{x}|the {noun}|these {noun}|{noun} in {x}|my {noun} under {x}|the {x} {noun}|the files in {x}"
        )
        example(
            sample(
                (
                    f"no {obj}|no to {obj}|absolutely no {obj}|never {obj}|anything but {obj}|"
                    f"anywhere except {x}|except {obj}|leave {obj} alone|i reject {obj}|skip {obj}|cancel {obj}|"
                    f"avoid {obj}|stop looking at {obj}|i changed my mind about {obj}|{obj} is wrong|"
                    f"{obj} was incorrect|{obj} is off limits|i do not mean {obj}|not {obj}|forget about {obj}|"
                    f"do not {ask} {obj}|do not touch {obj}|i would prefer you did not {ask} {obj}|"
                    f"i do not want to {ask} {obj}|no need to {ask} {obj}|i never asked you to {ask} {obj}|"
                    f"don’t {ask} {obj}|i said no {obj}|please don’t bother with {obj}|i will not allow {obj}"
                )
            ),
            "withdraw",
        )
        example(
            sample(
                (
                    f"i already saw {obj}|i checked {obj} earlier|i looked inside {obj}|i have looked at {obj}|"
                    f"i have already checked {obj} myself|we found {obj} earlier|we did the {obj} search|"
                    f"they mentioned {obj}|you saw {obj} before|my friend checked {obj} for me|"
                    f"you previously checked {obj}|i counted {obj} myself|last night i opened {obj}|"
                    f"i was looking at {obj} earlier|i read about {obj}|my colleague explained {obj}|"
                    f"i see {obj} myself|my {noun} were on {x} before|i thought you had checked {obj}|"
                    f"i have been reviewing {obj}|i was talking about {obj} yesterday|i remember checking {obj}|"
                    f"i just browsed {obj}"
                )
            ),
            "past",
        )
        n = sample("2|two|5|10|eleven|14|seven|6|twenty|25|8|four|3|18")
        selection = sample(
            (
                f"the biggest|the largest|the smallest|the tiniest|the {n} biggest|my {n} smallest|"
                f"the largest {n}|the {n} largest|the first {n}|the earliest {n}|my oldest {n}|"
                f"the {n} oldest|the heaviest|the smallest {n}|the {n} earliest|the lightest|my oldest|"
                "the very first"
            )
        )
        order = sample(
            (
                "in alphabetical order|big to small|ordered by file name|sorted by size|by size|"
                "in size order|in ascending order|from small to large|in order of size|"
                "from oldest to newest|alphabetically|ranked by how big they are|by filename|"
                "in reverse order"
            )
        )
        direct = sample(
            "show me|what are|list|tell me|find|which are|get|give me|send the names of|sort|order|rank|how big are"
        )
        example(
            sample(
                (
                    f"{direct} {selection} {noun} in {x}|{direct} {selection} {x} {noun}|"
                    f"{selection} {noun} please|{selection} {noun} from {x}|{direct} {noun} in {x} {order}|"
                    f"{direct} the {x} {noun} {order}|{direct} my {noun} {order}|"
                    f"{direct} {selection} {noun} on my phone"
                )
            ),
            "order",
        )
        when = sample(
            (
                f"from before last week|before yesterday|before today|before last monday|older than {n} days|"
                f"more than {n} days old|at least {n} days old|between june and september|from {n} weeks ago|"
                f"over {n} days ago|from the previous month|in february|before 2024|last saturday|"
                f"from {n} months back|in the past month|outside the last {n} days|from the last {n} weeks|"
                f"during my holiday|from last year|from last christmas|before the last {n} days|"
                "yesterday evening|yesterday afternoon|today between 9 and 10|late last night|"
                "during the night|around noon|at 3pm|between 5 and 6 pm|before noon|last monday|"
                f"until yesterday|excluding today|before {n} days ago|from the past year"
            )
        )
        example(
            sample(
                (
                    f"{ask} {noun} in {x} {when}|{ask} {x} {noun} {when}|{ask} {noun} {when} under {x}|"
                    f"how many {noun} did i take {when}|the {x} {noun} {when}|"
                    f"what {noun} did i save to {x} {when}|{when} in {x}|{when}"
                )
            ),
            "time",
        )
        source = sample(
            (
                "on the cloud|on my pc|on a different device|on my old phone|on his phone|on my other phone|"
                "in the cloud|on google drive|on my desktop|on a friend’s camera|on a macbook|on the mac|"
                "on my computer|on icloud|on our server|from my work laptop|on my tablet|on her camera|"
                "in google photos|from a remote folder|and all subfolders|including subdirectories|"
                "inside every folder|all folders|and the hidden files|including hidden shots|"
                "including its subfolders|inside the other folders|and every folder inside it|"
                "across all directories|recursively"
            )
        )
        child = sample(
            (
                "vacation|ticket|group|travel|work|portraits|birthday|asia|events|today|test|favorites|feb|"
                "pets|family|work/projects"
            )
        )
        example(
            sample(
                (
                    f"{ask} {noun} from {x} {source}|how many {noun} in {x} {source}|{x} {noun} {source}|"
                    f"{noun} in {x} {source}|{ask} {source} in {x} for {noun}|{ask} {noun} in {x}/{child}|"
                    f"{ask} every folder in {x} for {noun}|all folders inside {x}|"
                    f"{ask} all subdirectories of {x}|{source} in {x}"
                )
            ),
            "outside",
        )
        other = sample(
            (
                "battery status|RAM|installed apps|my free space|open the camera|how full is the battery|"
                "the model number|compare with yesterday|find videos too|include videos|then edit them|"
                "send them to me|show the screenshot text|compare against last week|"
                "estimate when i will run out of space"
            )
        )
        example(
            sample(
                (
                    f"{ask} {noun} in {x} and {other}|{other} and {ask} {noun} in {x}|"
                    f"{ask} {noun} in {x} then {other}|first {ask} {noun} from {x}, then {other}|"
                    f"{ask} {noun} and videos in {x}|{ask} {noun} from {x} plus {other}"
                )
            ),
            "multiple",
        )
    # Contrastive positives keep correction-heavy turns and specific paths valid.
    for _ in range(1350):
        a = where()
        b = sample("documents|downloads|camera roll")
        noun = sample("photos|images|files|shots|pics|pictures")
        example(
            sample(
                (
                    f"all the {noun} in {a}|{noun} in {a} on this phone|look in {a}|i saved the {noun} in {a}|"
                    f"they are saved in {a}|i put them under {a}|{a} only|{a} for sure|yes {a} please|"
                    f"i mean {a} this time|{a} is the one|{a} folder|no, {a} instead|in {a}, not {b}|"
                    f"use {a}, forget {b}|{a} is right, not {b}|skip {b} and do {a}|i meant {a}, not {b}|"
                    f"{b} is wrong, {a} is right|sorry i was wrong. {a}|i just took these {noun} in {a}|"
                    f"can you check {a} again|now how many {noun} are in {a}|"
                    f"how many {noun} did i take in the past 3 days in {a}|the latest five {noun} in {a}|"
                    f"{a} from yesterday|just the {noun} taken today in {a}|"
                    f"give me names and sizes of my {noun} in {a}|total size of all {noun} in {a}"
                )
            ),
            "supported",
        )
    return data


if __name__ == "__main__":
    rows = generate(json.loads(Path(sys.argv[1]).read_bytes()))
    excluded = set(Path(sys.argv[2]).read_text().splitlines())
    actual = [v for k, v in rows.items() if k not in excluded]
    if len(sys.argv) == 4:
        Path(sys.argv[3]).write_text("".join(h + "\n" for h in sorted(rows.keys() & excluded)))
    print(len(actual), Counter(y for _, y in actual), file=sys.stderr)
    json.dump(actual, sys.stdout, ensure_ascii=False)
