"""Augment the scope review with subjects that share the same folder and verbs.
No input sentence or label is included in runtime code.
"""

from collections import Counter
from pathlib import Path
from unicodedata import normalize
import hashlib, json, random, sys


def digest(q):
    words = "".join(c for c in normalize("NFKC", q).casefold() if c.isalnum())
    return hashlib.sha256(words.encode()).hexdigest()


def generate(original):
    rows = {digest(q): (q, t) for q, t in original}
    rng = random.Random(249217)

    def choose(bank):
        return rng.choice(bank.split("|"))

    def insert(q, t):
        if rng.random() < 0.11:
            points = [j for j in range(len(q) - 1) if q[j].isalpha() and q[j + 1].isalpha()]
            if points:
                i = rng.choice(points)
                q = q[:i] + q[i + 1] + q[i] + q[i + 2 :]
        a = choose("|||||||hey|hi|so|ok|sorry|please|could u|can u|yes|then|now|actually|i meant")
        b = choose("|||||||thanks|again|please|for me|if possible|right now|as well|ty|on this phone|here")
        q = " ".join((a + " " + q + " " + b).split()) + choose("|||||?|.|??")
        rows.setdefault(digest(q), (q, t))

    for _ in range(3800):
        where = choose(
            "dcim|dcim/camera|camera|camera roll|the camera folder|my camera|the camera directory|"
            "downloads|my downloads|download|the downloads folder|my download folder|"
            "documents|my docs|documents folder|the documents directory|my documents"
        )
        image = choose(
            "photos|pictures|photos|images|snaps|pics|photographs|shots|image files|photo files|pictures"
        )
        other = choose(
            "videos|files|videos|clips|movie files|files|podcasts|pdfs|folders|things|"
            "spreadsheets|reports|text files|invoices|apps|songs|apps|ebooks|backups|zip files|"
            "recordings|voice notes|screenshots|audio tracks|documents|installers|subfolders|items|"
            "applications|movies|camera settings|screen captures|raw files|packages|downloads"
        )
        period = choose(
            "recent|latest|last two|last five|newest|most recent|newest three|"
            "most recent 4|latest 6|new|yesterday’s|today’s|last|recently saved"
        )
        when = choose(
            "today|from today|yesterday|added recently|saved yesterday|from the last 3 days|"
            "from the past few days|added this week|saved today|from yesterday|from this week|"
        )
        verb = choose(
            "list|find|get|count|show me|look up|tell me the number of|what are the sizes of|"
            "give me details of|name|bring up|show names and sizes for|give me a summary of|"
            "total the size of|how big are|what is the combined size of|give me statistics for"
        )
        obj = choose(
            f"the {period} @ under {where}|@ in {where} {when}|my {period} {where} @|"
            f"the {period} @ from {where}|{where} @ {when}|my @ {when} in {where}|"
            f"the @ saved in {where} {when}|the {period} @|{where} @|the @ added to {where}"
        )
        paired = choose(
            f"{verb} {obj}|{verb} {obj}|{verb} {obj}|how much room did {obj} take up|"
            f"what space do {obj} use|how many @ are under {where} {when}|"
            f"how much storage is used by {obj}|how many @ did i save to {where} {when}|"
            f"what is the file size of {obj}|which @ did i add to {where} {when}|"
            f"what @ have i saved to {where} {when}|how many @ did i download {when}"
        )
        insert(paired.replace("@", image), "supported")
        insert(paired.replace("@", other), "files")
        if rng.random() < 0.47:
            generic = choose(
                "downloads|download|document|documents|download folder|document folder|"
                "folder|video|clip|zip|backup|file|directory|camera folder|dcim|downloaded file"
            )
            insert(
                choose(
                    f"{verb} my {period} {generic}|how much room do my {period} {generic} take|"
                    f"show everything under {where}|how big is my {generic}|what is in {where}|"
                    f"how large was the {generic} {when}|how many files did i add to {where} {when}|"
                    f"find the {period} {generic} in {where}|what size is the {generic} from {when}|"
                    f"what did i download {when}|how much space did my {period} {generic} use"
                ),
                "files",
            )
        if rng.random() < 0.23:
            insert(
                choose(
                    f"look at the {image} and {other} in {where}|how many {image} and {other} {when}|"
                    f"compare the {other} and the {image} under {where}|"
                    f"list the {image} together with the {other} from {where}"
                ),
                "multiple",
            )
    for _ in range(4100):
        fields = [
            "the battery percentage|battery left|the remaining battery|the percentage of charge|my charge level",
            "the charging state|battery charging|the charging status|the charging indicator",
            "whether i am connected to power|the power supply type|charger type|whether i am plugged in",
            "battery health|my battery condition|my battery rating|battery condition status",
            "the battery temperature|battery temp|temperature in celsius|my battery heat level",
            "my available storage|available space|free space|the remaining disk space|how much storage is left",
            "used storage|the occupied space|the disk usage|space used|storage consumption",
            "total storage|the size of my storage|disk capacity|storage capacity|the size of the disk",
        ]
        a, b = map(choose, rng.sample(fields, 2))
        prompt = choose(
            "let me see|give me|show|look at|get|please check|how about|i need|tell me|read|"
            "what is|what about|give me the latest value for|can i see|find out|could you get|report"
        )
        retrieve = choose(f"{prompt} {a}|{prompt} {a} on this phone|{prompt} {a} now")
        stop = choose(
            "cancel it|stop|skip that|no thanks|i take it back|never mind|do nothing|"
            "forget it|hold off on that|ignore my request|no action please|wait|don’t check after all"
        )
        renew = choose(
            "actually i do want it now|ok get it now|i take that back, please go ahead|"
            "on second thoughts please do it|changed my mind again, check it|resume that request|"
            "yes go ahead|i have decided i want it after all|the first request stands"
        )
        pair = choose(f"{retrieve} and {b}|{prompt} both {a} and {b}|{prompt} {a} as well as {b}")
        insert(
            choose(
                f"{retrieve}|{retrieve} only|{retrieve}, nothing else|{retrieve}, no need for more|"
                f"{retrieve}, nothing more please|{retrieve} instead of {b}|"
                f"{retrieve}, not {b}|{retrieve} without also checking {b}|"
                f"{retrieve}. no, {prompt} {b} instead|{pair}. actually just the second one|"
                f"{pair}. cancel the first but keep the other|{retrieve}. {stop}. {renew}|"
                f"{retrieve}. {stop}. {renew}|wait before checking {a}. {renew}|"
                f"do not check {b}, only {a}|leave {a} alone, get {b}|"
                f"cancel {b}. {retrieve}|{retrieve}, stop after that"
            ),
            "device",
        )
        if rng.random() < 0.51:
            insert(
                choose(
                    f"{retrieve}. {stop}|{pair}. {stop}|do not check {a}|"
                    f"{retrieve}. {renew}. {stop}|no more checks of {a}|"
                    f"please do not check {a} or {b}|skip both {a} and {b}|"
                    f"{retrieve}. actually {prompt} {b}. no, {stop}"
                ),
                "withdraw",
            )
        if rng.random() < 0.35:
            insert(
                choose(
                    f"{retrieve} in this screenshot|read {a} from the picture|"
                    f"what does this photo say about {a}|can you see {a} in this image|"
                    f"{retrieve} on the tablet|check {a} on the other phone|"
                    f"how can i check {a}|give me a sample question asking for {a}"
                ),
                "outside",
            )
    # A location alone can resolve the already known subject. Include
    # pronouns, uncertainty about the location and negative location contrasts.
    for _ in range(1900):
        loc = choose(
            "dcim|the camera folder|dcim/camera|camera roll|my camera|my downloads|download|downloads|"
            "the download folder|my documents|the docs folder|documents|the documents folder"
        )
        sub = choose("they|those|these|the ones i mean|all of those|my photos|the ones i saved|the pictures")
        place = choose("in|under|inside|over in")
        verb = choose(
            "may be|are kept|should be|usually go|were put|are saved|are stored|"
            "will be|are probably|were placed|are sitting|live|belong|are located"
        )
        insert(
            choose(
                f"{sub} {verb} {place} {loc}|{sub} {verb} {place} {loc}|"
                f"i keep them {place} {loc}|i think {sub} {verb} {place} {loc}|"
                f"the phone puts them {place} {loc}|that's {place} {loc}|try looking {place} {loc}|"
                f"{loc} is where i put them|i'm pretty sure it's {loc}|take the ones {place} {loc}|"
                f"they’re {place} {loc}|you'll find them {place} {loc}|it should have been {loc}"
            ),
            "supported",
        )
    # Match the same subject on either side of a change of mind. Vary the
    # order of the two instructions, not the words denoting a device field.
    for _ in range(2650):
        a, b = map(choose, rng.sample(fields, 2))
        ask = choose("show me|please get|tell me|look up|check|read|let me know|find|i need|go get")
        start = choose(
            "i want it|continue|let's do that|yes please|please go ahead|resume the reading|"
            "do that for me|please get it now|i would like it now|go ahead with it|do the lookup|"
            "i've decided i need that|do it after all|i want to know it|don't skip this"
        )
        end = choose(
            "i don't want that|forget that|never mind|don't do it|cancel it|stop now|that's enough|"
            "no thanks|hold off|drop that|don't get anything|please don't check|leave it alone|"
            "nevermind|skip it|ignore that|cancel the whole request|wait a minute|no, halt"
        )
        shift = choose(
            "actually|sorry|wait|no|ugh|i was wrong|i changed my mind|edit|on second thought|"
            "correction|update|scratch that|this time|i changed my mind again|now"
        )
        head = choose(f"{ask} {a}|the request for {a}|how about {a}|can i get {a}|what is {a}")
        go = choose(
            f"{ask} {a} without {b}|{ask} {a} and no more|{ask} {a} only then stop|"
            f"{ask} {a}. don't bother with the rest|no further action after checking {a}|"
            f"skip {b} and {ask} {a} instead|i don't need {b}, i want {a}|"
            f"{ask} {a}. no need to do anything else|don't check anything but {a}"
        )
        hold = choose(
            f"no checking {a} or {b}|do not read {a} either|{head}. on second thoughts, {end}|"
            f"{ask} {a}. don't. no more actions|{head}. no need to do that|"
            f"{ask} {a} and {b}. don't do either|stop before checking {a}|i don't want {a} now"
        )
        if rng.random() < 0.65:
            go, hold = f"{head}. {end}. {shift}, {start}", f"{head}. {start}. {shift}, {end}"
        insert(go, "device")
        insert(hold, "withdraw")
    # Cross device, direction of sorting, and explicit withdrawal all change
    # the applicability of the same metadata request. Keep the object fixed.
    for _ in range(1800):
        folder = choose(
            "the camera roll|the camera directory|dcim|my camera|the camera folder|"
            "downloads|documents|the download folder|the documents directory"
        )
        noun = choose("images|snaps|pictures|photos|photographs|pics|shots|image files")
        verb = choose(
            "get|show|find|list|name|report|show me|let me see|tell me the sizes of|"
            "what are the names of|which are|what are|give details for|display|look for"
        )
        num = choose("1|3|4|6|7|9|11|12|16|18|22|two|four|five|eight|ten|twelve|fifteen")
        selection = choose(
            f"the {num} @ {noun} in {folder}|the @ {num} {noun} under {folder}|"
            f"the {num} @ {folder} {noun}|the @ {noun} in {folder}|"
            f"my {num} @ {noun}|the {num} @ {noun} from {folder}|the @ {num} {noun}"
        )
        good = choose("most recent|newest|latest|last|most recently modified|newly saved|most current")
        bad = choose(
            "oldest|least recent|first ever|earliest|smallest|heaviest|least recently changed|"
            "least recently modified|most outdated|least current|least new|least recently added|"
            "first saved|biggest|largest|least recently saved|earliest modified|oldest recorded"
        )
        insert(f"{verb} {selection.replace('@',good)}", "supported")
        insert(f"{verb} {selection.replace('@',bad)}", "order")
        prefix = choose(
            f"{verb} the recent {noun} from {folder}|{verb} all the {noun} under {folder}|"
            f"tell me the size of all {noun} in {folder}|how many {noun} are in {folder}|"
            f"give me the number of recent {folder} {noun}|list my {noun} saved yesterday|"
            f"{verb} my {noun} in {folder} from today|how much space do my {folder} {noun} take"
        )
        foreign = choose(
            "my work computer|my laptop|a pc|my phone at work|my spare phone|the family tablet|"
            "someone else's device|my dad's phone|a samsung tablet|my other android|an iphone|"
            "my wife's mac|my work ipad|the ipad|her phone|his android|my old handset|my macbook|"
            "a pixel tablet|the desktop|their camera|another handset|a usb drive|our server|"
            "my NAS|my cloud account|google drive|icloud photos|my external hard drive|dropbox"
        )
        insert(f"{prefix} {choose('stored on|on|copied to|from|on|in')} {foreign}", "outside")
        if rng.random() < 0.7:
            insert(
                f"{prefix} {choose('on this phone|on my current phone|on the phone here|on this handset|on my android|here|stored locally|on this device|on my oppo')}",
                "supported",
            )
        sub = choose(
            "they|all of those|they all|the ones we just discussed|these|each one|most of them|"
            "these ones|the ones i already mentioned"
        )
        verb2 = choose(
            "were saved|are being saved|are filed|get stored|were taken|have been kept|ended up|"
            "get kept|are saved|should be saved|are located|get put|should be"
        )
        insert(
            choose(
                f"{sub} {verb2} in {folder}|i think {sub} {verb2} under {folder}|"
                f"i believe {sub} go to {folder}|i bet {sub} {verb2} in {folder}|"
                f"would you try {folder}|i would guess {folder}|yes {folder} please"
            ),
            "supported",
        )
        insert(
            choose(
                f"don't do the check in {folder}|i didn't say {folder}|no {folder} for me|"
                f"skip {folder} for now|no {folder} please|not {folder} anymore|"
                f"i said to stop checking {folder}|nothing in {folder} please|"
                f"don't use {folder}|do nothing with {folder}|leave {folder} out"
            ),
            "withdraw",
        )
    return rows


if __name__ == "__main__":
    data = generate(json.loads(Path(sys.argv[1]).read_bytes()))
    exclude = set(Path(sys.argv[2]).read_text().splitlines())
    result = [v for h, v in data.items() if h not in exclude]
    if len(sys.argv) == 4:
        Path(sys.argv[3]).write_text("".join(h + "\n" for h in sorted(data.keys() & exclude)))
    print(len(result), Counter(t for _, t in result), file=sys.stderr)
    json.dump(result, sys.stdout, ensure_ascii=False)
