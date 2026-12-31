"""Distinguish requests to repeat or page from talk about those actions.
No real sessions, repeated consent or tool results are training input.
"""
from collections import Counter
from pathlib import Path
from unicodedata import normalize
import hashlib, json, random, sys


def digest(q):
    return hashlib.sha256("".join(c for c in normalize("NFKC", q).casefold() if c.isalnum()).encode()).hexdigest()


def make(base):
    rng = random.Random(530312)
    rows = {}

    def pick(s):
        return rng.choice(s.split("|"))

    def put(s, label):
        s = " ".join(s.lower().split())
        if rng.random() < .085:
            points = [i for i in range(len(s)-1) if s[i].isalpha() and s[i+1].isalpha()]
            if points:
                p = rng.choice(points)
                s = s[:p]+s[p+1]+s[p]+s[p+2:]
        rows.setdefault(digest(s), (s, label))

    for q, intent, *_ in base:
        if intent in ("retry", "next", "recap", "cancel"):
            rows.setdefault(digest(q), (q, intent if intent!="recap" else "other"))
    for q, *_ in rng.sample([row for row in base if row[1] in ("photo", "question", "visual", "other")], 2400):
        rows.setdefault(digest(q), (q, "other"))
    for _ in range(1950):
        pre = pick("|||||ok|alright|yes|hey|sorry|well|yep|right|sure|thanks|now|please|great|fine|just")
        ask = pick("||||please|can you|could you|pls|would you|can u|go ahead and|i want you to|let's|i'd like you to")
        post = pick("|||||thanks|please|pls|now|for me|if possible|again please|as well|if you can|thank you")
        number = pick("ten|10")
        show = pick("|||show me|bring up|can i have|let me see|give me|display|pull up|get|show|i'd like|i want")
        page = pick(
            f"the next page|the following results|the next set|the next {number}|more photos|"
            f"the next batch|more|the remaining ones|the next few|the rest|more results|"
            f"the next {number} files|another page|the rest of the list|the other photos|"
            "the rest of them|the following page|the rest of the names|the remaining files|the second page"
        )
        advance = pick(
            f"{show} {page}|{show} {page}|{show} {page}|next|next page|more|carry on|"
            "keep listing|keep going|continue|continue that list|go to the next page|continue from there|"
            "carry on with it|continue listing|show more photos|let's see the rest|go further down"
        )
        op = pick("it|that|that search|the last check|this photo search|the same folder|the lookup|the scan|the search")
        once = pick("once more|again|one more time|another time|afresh")
        repeat = pick(
            f"retry|try again|retry {op}|repeat {op}|check {op} {once}|try {op} {once}|"
            f"do {op} {once}|read {op} {once}|run {op} {once}|rerun {op}|redo {op}|try {once}|"
            "have another go|recheck that folder|try that last one again|give that another try|"
            "start over|give it another go|give it one more shot|repeat the last search"
        )
        lead = pick(
            "|||||permissions fixed|the folder exists now|i've allowed access|i've fixed that|it's there now|"
            "i created the folder|that should work now|my phone is ready|i can open it now|i enabled access"
        )
        put(f"{pre} {ask} {advance} {post}", "next")
        put(f"{pre} {lead} {ask} {repeat} {post}", "retry")

        todo = pick(f"{advance}|{repeat}|{page}")
        stop = pick(
            "forget it|scratch that|not now|later|do nothing|no thanks|don't|give it a rest|hold off|"
            "don't do it|i've changed my mind|i take that back|i'm done|i'll do it|call it off|cancel|"
            "wait i changed my mind|stop|skip this|that's enough|leave it alone|i didn't mean that"
        )
        end = pick(
            f"{todo} {pick('. |, | -- |, no | actually ')} {stop}|do not {todo}|don't {todo}|"
            f"please never {todo}|no need to {todo}|let's not {todo}|no more {page}|"
            f"i don't want {page}|i'm not asking you to {todo}|{page} can wait|don't ever {todo}|"
            f"{stop}. do not {todo}|stop, don't {todo}|avoid {todo}|there's no need to {todo}|"
            f"i'm fine without {page}|forget about {page}|no to {page}|i won't need {page}"
        )
        put(f"{pre} {end} {post}", "cancel")

        source = pick(
            "video files|pdfs|movies|downloads|a friend's device|camera settings|screen captures|"
            "my desktop|the cloud|my other phone|the phone's model|the battery|my remaining disk space|"
            "new pictures only|faces|cars|dogs|items with people in them|photographs of food|records|notes"
        )
        spec = pick(
            f"{todo}, but only {source}|{todo} with {source}|{todo} for {source}|next, check {source}|"
            f"continue with {source}|more information about {source}|{page} from {source}|"
            f"try {source} instead|{todo} on {source}|{todo} and check {source}|next show me {source}|"
            f"show {source} next|{todo} and include {source}|try again except use {source}"
        )
        put(f"{pre} {spec} {post}", "other")

        verb = pick("retry|repeat|next|continue|restart|try again|next page|more")
        question = pick(
            f"what is {verb}|what does {verb} mean|explain {verb} to me|what if i say {verb}|"
            f"how do i {todo}|can i {todo} on my own|do i have to {todo}|when would we {todo}|"
            f"what will happen if you {todo}|if we {todo} will it work|would you have to {todo}|"
            f"how does {verb} work|if i ask you to {todo} what will you do|what is {page} for|"
            f"why {todo}|why would i want {page}|will {page} be different|i was told to {todo}|"
            f"you said to {todo}|you already tried to {todo}|can we {todo} tomorrow|{todo} next week|"
            f"when should i {todo}|what's the rule for {verb}|would {verb} need my permission|"
            f"{verb} is the word i typed|how can i {todo} in another app|i said {verb} last time"
        )
        put(f"{pre} {question} {post}", "other")
    return rows


if __name__ == "__main__":
    data = make(json.loads(Path(sys.argv[1]).read_bytes()))
    exclude = set(Path(sys.argv[2]).read_text().splitlines())
    output = [row for h, row in data.items() if h not in exclude]
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text("".join(h+"\n" for h in sorted(data.keys() & exclude)))
    print(len(output), Counter(t for _, t in output), file=sys.stderr)
    json.dump(output, sys.stdout, ensure_ascii=False)
