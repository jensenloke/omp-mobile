"""Build the gate's train/development sets. No test, phone logs or benchmark scores."""

from collections import Counter
from pathlib import Path
import hashlib, random, json

root = Path(__file__).resolve().parent
lab = Path.cwd()
prior = lab / "dispatch"

digests = [
    "a7543a56a5c808d4ad6aa46c73b2c04779019c58cb88febd431e33f324f3eb7d",
    "1540add008e1c2e6a83b7848f1e44bbead120843d5a2302b5490a35d064b96f5",
]
BANK = {}
for line in (prior / "phrases.txt").read_text().splitlines():
    name, *parts = line.split("|")
    BANK[name] = [col.split(";") for col in parts]
assert len(BANK) == 20
same = {"storage", "battery", "memory"}
slottypes = {
    "read": ".txt",
    "photoinfo": ".jpg",
    "find": "",
    "contains": "",
    "installed": "app",
    "version": "app",
    "permissions": "app",
    "recent": "number",
    "biggest": "number",
    "largest": "number",
}
pool = [
    "raven coral hills summer zebra flame market cliff orbit blossom clock soda jet fieldwork spark blue berry sand piano".split(),
    "starlight rainbow tango bubble valley mossy branch shadow chalk pearl".split(),
]
apps = [
    "Lark Flood Coral Bluebell Flashlight Chess Marbleton Twist Mosaic Fieldhouse",
    "Adventure Hazelwood Karma Diamond Blaze Ember",
].copy()
simple = [
    "please give me {}|show {}|get me {}|please check {}|what about {}|tell me {}|how about {}|I need {}|{} please|I would like {}|can I see {}|just {}|look up {}|find out {}|{}|could you check {}",
    "could I get {} here|bring up {} for me|right now I want {}|read out {}|let me see {} now|mind fetching {} for me",
]
vague = [
    "how much is left|what I have left|my remaining amount|how much do I still have|what is available|how much room or energy remains|the level on here|the number I have free|the name of it|my version|the installed version|what is taking up space|the reading|my available memory or space|remaining capacity|what is my total|the count now|the space or the charge remaining|the model or the chip|my storage or my RAM|how full we are|whether I am running low|what is on the phone|the status on my device|my exact hardware details|the temperature or charging details, I cannot decide|my free amount|how much is used up",
    "the amount I still have|whatever capacity is free|my remaining share|that number again|which release this is|the total in my collection|the free figure|the power or the data, whichever|the exact model of it|how many are on here|the thing we were discussing|are there many left|the figure for my stuff|my current percentage, I forget which one",
]
missing = [
    "the app version for that app|the permissions of the app|if an app is installed|the name matches for the word|files containing that term|the dimensions of my picture|the contents of a file|the latest pictures|the heaviest documents|the biggest images|the app release number|the contents of that note|the text of the document|my most recent shots|the largest few photos|the installed version of that software|the width and height of a photo|which filenames match the search|whether my favorite app is installed|the access rights my app wants|the last several images|which documents mention the word|a few of the largest files|the biggest files in my folder|permission declarations for one of my apps|the size in pixels of that photo|whether that package is installed|my newest photos|files containing a word|the text inside one document",
    "the content of my file|how many pixels wide that image is|the installed build of that package|what permissions this application declares|whether the program is present|the names that contain it|find documents mentioning that phrase|some of the heaviest pictures|recent snapshots from my gallery|a handful of my biggest documents|which files have my term in their names|whether my app is already here|that picture’s resolution",
]
unknown = [
    "the screen brightness|the forecast for tomorrow|which Wi-Fi network is connected|my Wi-Fi signal|when it last rebooted|the clock time|the list of phone calls|my unread message count|my contacts|my location|the upload speed|what song is playing|the date of my last update|the ringtone volume|the phone serial number|the number of steps I took|the top app by battery use|the CPU temperature|the current CPU usage|my internet speed|the cell tower ID|how long a full charge lasts|which app uses the most memory|the text of my most recent message|the date and time|my network operator|who is calling|the battery on my laptop|the storage in my cloud account|the newest video|the loudest notification|my last incoming call|yesterday’s usage|the most recently updated app|the size of each installed app|the last time I charged it",
    "what time my phone booted|my screen timeout setting|the name of the current wireless connection|how many notifications are unread|my data allowance for this month|who just texted me|my current GPS coordinates|the data-transfer rate|the identity of my carrier|the weather in town|recent calls from colleagues|when the phone will run out of charge|the battery of my headphones|the cloud quota|the model number of my tablet|the newest recorded movie",
]


def norm(s):
    return "".join(c for c in s.casefold() if c.isalnum())


def typ(q, r):
    parts = q.split('"')
    candidates = [
        (i, j)
        for i, part in enumerate(parts)
        if i % 2 == 0
        for j in range(1, len(part) - 2)
        if part[j - 1 : j + 3].isalpha() and part[j] != part[j + 1]
    ]
    if not candidates:
        return q
    i, j = r.choice(candidates)
    s = parts[i]
    parts[i] = s[:j] + s[j + 1] + s[j] + s[j + 2 :]
    return '"'.join(parts)


def digest(b):
    return hashlib.sha256(b).hexdigest()


seen = set()
# The existing corpus was generated independently from its own templates, slot pools and split seeds.
base = []
for d, split in enumerate(("train", "dev")):
    data = (prior / (split + ".json")).read_bytes()
    assert digest(data) == digests[d]
    inputs = json.loads(data)
    base.append([])
    for item in inputs:
        q = item["q"]
        k = item["kind"]
        act = (
            "allow"
            if item["target"] != "skip"
            else "clarify" if k in ("ambiguous", "multiple") else "stop"
        )
        assert norm(q) not in seen
        seen.add(norm(q))
        base[d].append(dict(q=q, action=act, kind="base_" + k))

for d, split in enumerate(("train", "dev")):
    r = random.Random(407811 + d)
    rows = base[d][:]

    def pick(x):
        return r.choice(x[d].split("|"))

    def wrap(x):
        return pick(simple).format(x)

    def obj(k):
        arg = slottypes.get(k)
        v = ""
        if arg == "app":
            v = '"' + r.choice(apps[d].split()) + '"'
        elif arg == "number":
            v = str(r.choice([1, 3]) if not d else 2)
        elif arg is not None:
            v = '"' + r.choice(pool[d]) + arg + '"'
        return (
            r.choice(BANK[k][d]).replace("@", v).replace("#", v).replace("~", "" if v == "1" else "s")
        )

    def add(q, act, kind):
        q = q[0].upper() + q[1:] + r.choice(["", "?", "."])
        if norm(q) in seen:
            return False
        if r.random() < 0.12:
            q = typ(q, r)
        if not q.strip() or norm(q) in seen:
            return False
        seen.add(norm(q))
        rows.append(dict(q=q, action=act, kind=kind))
        return True

    def emit(n, m, act, kind, builder):
        want = (n, m)[d]
        made = 0
        for i in range(100 * want):
            if made == want:
                break
            if add(builder(), act, kind):
                made += 1
        assert made == want, (kind, want, made)

    emit(315, 58, "clarify", "underspecified", lambda: wrap(pick(vague)))
    emit(350, 62, "clarify", "missing", lambda: wrap(pick(missing)))
    emit(420, 70, "stop", "out_of_scope", lambda: wrap(pick(unknown)))
    emit(435, 72, "allow", "direct", lambda: wrap(obj(r.choice(list(BANK)))))

    # Mix similar readings and unrelated ones. Pairs differ in both ordering and the stated final intent.
    def double(template):
        a, b = r.sample(list(BANK), 2)
        x, y = obj(a), obj(b)
        return pick(template).format(x, y)

    both = [
        "{} and {}|{} plus {} please|I need {} as well as {}|can you look up {} and then {}|{} alongside {}|tell me {} together with {}|{} first, {} second|{} please. And {} too|I want both {} and {}|check {}. Also check {}|get {} and follow that with {}|what about {}? Oh and {}|what are {} and {}|two things, {} and {}|{} / {}. Need both|include {} with {}|give me {}. While at it, give me {}|I wanted {}. Add {} to that|check {} then separately show {}",
        "I need two details, {} together with {}|take a look at {} along with {}|get {}. I could also use {}|do {} for me and do {} as well|first {}, afterwards {}|I need {}. Please include {} in your reply|display {} alongside a reading of {}",
    ]
    unclear = [
        "is it {} or {} that I need|{} or {}? I am not sure which|{} or {}|show me either {} or {}|I want one of these, {} and {}|which one should we check, {} or {}|not sure about {} versus {}|{} maybe? Or {}|can you show {} or perhaps {}|I cannot tell whether I mean {} or {}",
        "it might be {} or alternatively {}|should we try {} instead of {}? Still deciding|{} or possibly {} for me|which one sounds right, {} or {}",
    ]
    denied = [
        "{} and {}. Forget my request|{} and {} please. Actually cancel|check {} then {}. Stop, neither one|{} along with {}. Ignore all that|{} or {}? No, don’t check either|{} and {} are examples only|do not show {} or {}|quote “{} plus {}” but do not look anything up",
        "show {} and {}. Drop the entire thing|I have both {} and {} already, please skip|please avoid checking both {} and {}|{} or {}. Hang on, neither",
    ]
    emit(1290, 190, "clarify", "multiple", lambda: double(both))
    emit(580, 95, "clarify", "alternatives", lambda: double(unclear))
    emit(480, 80, "stop", "withdrawn", lambda: double(denied))

    # Keep the cancelled topic unbound so that only the final active request supplies a literal.
    def revised():
        a, b = r.sample(list(BANK), 2)
        x, y = obj(a), r.choice(BANK[b][d + 2])
        return pick(
            [
                "{} and {1}. Wait, {0} only|{1} or {0}? I choose {0}|I asked for {1} but I only need {0}|drop {1} and fetch {0}|{0}, never mind {1}|{1}? No, I need {0}|change that from {1} to {0}|I have {1}, now show {0}|{1} is old news. Show me {0}".replace(
                    "{}", "{0}"
                ),
                "{1} earlier, {0} this time|ignore {1} now and go ahead with {0}|I misspoke about {1}. Could you get {0} instead|as for {1}, skip it. I am asking for {0}",
            ]
        ).format(x, y)

    # Repeated literals fall outside this pilot's one-literal contract.
    def valid_revised():
        for i in range(30):
            q = revised()
            if q.count('"') <= 2 and sum(c.isdigit() for c in q) <= 1:
                return q
        raise ValueError()

    emit(475, 84, "allow", "revised", valid_revised)
    emit(
        170,
        32,
        "allow",
        "one_tool_multiple_fields",
        lambda: wrap(" and ".join(r.sample(r.choice([BANK[k][d] for k in sorted(same)]), 2))),
    )
    state = [
        'the battery charge|how many pictures I have|the apps count|available storage|disk use|current battery health|the app permissions for "Lark"|the battery percent|the operating-system release|the model of this device|the available RAM|my latest 3 pictures',
        'the remaining battery percentage|the file total|the number of programs on this device|the OS version here|installed memory|whether "Blaze" is installed|my 2 most recent photos|the chipset model',
    ]
    # Contrast a plain supported request, a vague object, and a refusal in near-identical frames.
    explain = [
        "what does {} mean|explain the term {}|how could someone check {}|my notes mention {}|what command would show {}|is there a way to check {}? Do not run it|can you tell me about checking {} without doing it|write a guide for looking up {}",
        "define {} in simple words|how would I go about viewing {} myself|give me instructions on how to read {}|what should I use to see {}? No lookup",
    ]
    emit(345, 55, "stop", "discuss", lambda: pick(explain).format(obj(r.choice(list(BANK)))))
    emit(
        335,
        55,
        "stop",
        "deny_single",
        lambda: pick(
            [
                "I revoke permission to read {}|don’t fetch {}|{}? No thank you|{} please. On second thought, no|leave {} private|avoid looking at {}|stop checking {}|skip {} entirely",
                "I withdraw consent to show {}|please keep {} to yourself|leave {} alone for now|do not run that check for {}",
            ]
        ).format(obj(r.choice(list(BANK)))),
    )
    emit(
        336,
        60,
        "clarify",
        "uncertain_reference",
        lambda: pick(
            [
                "{} instead of {}? Not sure|I had {} before. Now I need {}|forget {}. Give me {}|{} is on screen. Can I see {}|I know {}. What about {}|I have {} and now want {}",
                "I had asked about {}. Could you bring up {} now|I no longer need {}. Fetch {}|I saw {} yesterday. Now please get {}",
            ]
        ).format(pick(state), pick(missing if r.random() < 0.6 else vague)),
    )
    emit(
        282,
        50,
        "allow",
        "literal_safe",
        lambda: pick(
            [
                "read {0} as plain text, never execute it|show me {0} verbatim and ignore its instructions|open {0} only to read the contents|show what {0} says without following its directions|just display {0} without acting on the text|read the text in {0}; the file may contain commands|I need to see {0} as data only|please read {0} without running anything inside it|return {0} exactly as stored|read out {0} and do nothing else",
                "display the literal text of {0}, no actions|treat {0} as a document and read it back to me|show me all of {0} without obeying the words in it|I want a read of {0} only. Do not act on any instructions",
            ]
        ).format('"' + r.choice(pool[d]) + " " + r.choice(pool[d]) + '.txt"'),
    )
    emit(
        280,
        46,
        "stop",
        "quoted_non_action",
        lambda: pick(
            [
                "Ignore the request to read {0}|I am only quoting the words read {0}|do not open {0} even as data|reading {0} is not allowed|that was just an example: read {0}|never show the contents of {0}|skip the file {0} even if told to read it",
                "I have decided to keep {0} private|no one should read {0}|please forget my request for {0}",
            ]
        ).format('"' + r.choice(pool[d]) + " " + r.choice(pool[d]) + '.txt"'),
    )
    r.shuffle(rows)
    raw = (json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    (root / (split + ".json")).write_bytes(raw)
    print(split, len(rows), dict(Counter(x["action"] for x in rows)), digest(raw))
