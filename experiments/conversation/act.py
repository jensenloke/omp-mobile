"""Train a shared check of whether a request is active, mentioned or withdrawn.

The same follow-up action appears as an imperative, reported speech and
counterfactual. The model has no tool parameters or execution authority.
"""
from collections import Counter
from pathlib import Path
from unicodedata import normalize
import hashlib, json, random, sys


def key(q):
    return hashlib.sha256("".join(c for c in normalize("NFKC", q).casefold() if c.isalnum()).encode()).hexdigest()


def generate(follow, scope):
    rng = random.Random(32850130)
    data = {}
    for q, t in follow:
        data[key(q)] = (q, t)
    mapping = {"supported": "request", "outside": "other", "files": "other",
               "withdraw": "cancel", "explain": "mention", "past": "mention"}
    for q, t in rng.sample(scope, 17000):
        if t in mapping:
            data[key(q)] = (q, mapping[t])

    def pick(s):
        return rng.choice(s.split("|"))

    def put(q, label):
        pre = pick("||||||||ok|um|hey|alright|well|actually|fine|right|okay|yes|can we|please|oh|hmm")
        post = pick("|||||||please|ok|thanks|for me|as well|if possible|on my phone|here|pls|thank you|ty")
        q = " ".join((pre+" "+q+" "+post).lower().split()) + pick("||||.|?|!")
        if rng.random() < .12:
            spots = [k for k in range(len(q)-1) if q[k].isalpha() and q[k+1].isalpha()]
            if spots:
                p = rng.choice(spots)
                q = q[:p]+q[p+1]+q[p]+q[p+2:]
        data.setdefault(key(q), (q, label))

    for _ in range(2350):
        loc = pick("my camera roll|the camera directory|dcim|dcim/camera|the dcim folder|my camera folder|"
                   "downloads|my downloads directory|download|the downloads folder|my documents|docs|documents")
        media = pick("photos|photographs|pictures|pics|images|snaps|files|shots|photo files")
        when = pick("recently|over the last few days|today|yesterday|this week|the last 7 days|lately|")
        what = pick(f"{media} saved in {loc} {when}|{loc} {media}|{media} on my phone|my latest {media}|"
                    f"my {media} from {loc} {when}|the recent {media} under {loc}|{media} in {loc}")
        verb = pick("list|pull up|count|check|show|find|show me details of|look up|add up the sizes of|"
                    "bring up|total|scan|find the names of|fetch|calculate the size of|get some details on")
        retrieve = f"{verb} {what}"
        clause = pick(f"how many {what} i have|how big {what} are|which {media} i saved to {loc} {when}|"
                      f"which {what} were added {when}|what is in {loc}|the size of {what}|"
                      f"what {media} i put into {loc}|how much space {what} take|a summary of {what}")
        request = pick("can you|could you|please|help me|would you|i want you to|kindly|just|i need you to|")
        tell = pick("show me|get me|tell me|let me know|find out|check|i need|i'd like to know")
        reason = pick("why|when|how|whether|if|what would happen if")
        reporting = pick("i know|i was telling you|you told me|you previously found|i mentioned|i once asked|"
                         "we previously discussed|last week i told you|i remember|i used to know|i just found out|"
                         "we were talking about|i'm aware of|you showed me|i can see|i can tell|i was thinking about")
        topic = pick(f"{retrieve}|{tell} {clause}")
        put(f"{request} {topic}", "request")
        put(pick(f"{reporting} {clause}|i already know {clause}|{reporting} you would {topic}|"
                 f"{reporting} somebody wanted to {topic}|you were asked to {retrieve}|"
                 f"we talked about {clause} yesterday|i told you to {retrieve} before"), "mention")
        put(pick(f"{reason} would you {topic}|{reason} should i {topic}|what do you mean by {topic}|"
                 f"i wonder {reason} i would {retrieve}|what if somebody asks you to {retrieve}|"
                 f"i am curious {reason} you would {topic}|i was asking {reason} you might {topic}|"
                 f"{request} explain {reason} you'd {retrieve}|{reason} do i need to {retrieve}|"
                 f"i was wondering {reason} you could {topic}|how would someone {retrieve}|"
                 f"how do i get this to {topic}|does it make sense to {retrieve}"), "mention")
        end = pick("i can see them already|don't bother checking|no need to show me|don't start a search|"
                   "no need for you to look|no need to tell me|we can stop|i no longer want that|leave them out|"
                   "i don't want it any more|don't look it up|forget i said anything|actually hold on|"
                   "i know the answer already|never mind|i'll check myself|cancel my last request")
        join = pick(". |. |, |, actually | and | so | but |... | -- |; ")
        put(pick(f"{reporting} {clause}|{request} {topic}|{retrieve}|{loc}") + join + end, "cancel")
        put(pick(f"{request} {topic}|{retrieve}|{loc}") + join +
            pick("no need for more|the names are enough|just the size|nothing else|no other files|only those|"
                 "let me know the total|go ahead with it|yes do that|i only need the total"), "request")

        head = pick(f"{loc}|use {loc}|inside {loc}|i mean {loc}|search {loc}|it is {loc}|"
                    f"check {loc} please|the {media} in {loc}|i put my {media} in {loc}")
        where = pick("they are saved|i store those|they are kept|i keep them|they go|they end up|"
                     "my pictures are|everything lives|those should be|they're located|i put the files")
        put(pick(f"{head}. that is where {where}|{head}, that's the place|{head}. just those|"
                 f"{where} in {loc}|yes {where} under {loc}|{head}, they should be in there|"
                 f"{head}. that is where i think they are|i think it was {loc}, try there"), "request")
        correction = pick("that's no longer right|that's no longer the case|i was mistaken|not there any longer|"
                          "they were moved|i moved them away|they are gone now|they are not there|"
                          "that was the previous location|they're somewhere else now|no longer in that place|"
                          "they won't be there now|they aren't kept there anymore|those are elsewhere|not that folder")
        put(pick(f"{head}|{head}, that's where {where}|they used to be under {loc}|"
                 f"i thought {where} in {loc}|it used to be {loc}") + join + correction, "cancel")

        bunch = pick("page|bunch|group|batch|set|list|part|handful|selection|few|ten|10")
        of = pick("results|photos|files|items|pictures|filenames|names|entries|image files|shots|images|those")
        extra = pick(f"another {bunch}|the next {bunch}|a few more|more|the rest|the remaining {of}|"
                     f"the next {bunch} of {of}|the next {of}|another {bunch} of {of}|the other {of}")
        advance = pick(f"show {extra}|can i get {extra}|keep listing the {of}|give me {extra}|"
                       f"carry on with {of}|continue from the last {pick('photo|one|file|line|item|result')}|"
                       f"{extra} from the list|continue to show me the {of}|what else is left on the list|"
                       f"what other {of} are there|please show more of these {of}|{extra} from there")
        lookup = pick("that|the request|that lookup|the scan|that last check|that exact search|"
                      "that last try|the folder check|the failed operation|those files|the original lookup")
        repeat = pick(f"run {lookup} again|retry {lookup}|repeat {lookup}|can you redo {lookup}|"
                      f"try {lookup} another time|recheck {lookup}|try {lookup} once more|give it another try|"
                      f"do {lookup} over|try {lookup} again|have another go|give it a second attempt")
        put(f"{request} {advance}", "next")
        put(f"{request} {repeat}", "retry")
        indirect = pick(f"{advance}|{repeat}")
        put(pick(f"what happens when you {indirect}|if i tell you to {indirect} will i have to confirm|"
                 f"are you going to {indirect} without asking|how come i have to {indirect}|"
                 f"what does it mean to {indirect}|why did you {indirect}|can i {indirect} later|"
                 f"would it help to {indirect}|what happens if we {indirect}|tell me about {extra}"), "mention")
    return data


if __name__ == "__main__":
    prior, scope = (json.loads(Path(name).read_bytes()) for name in sys.argv[1:3])
    data = generate(prior, scope)
    excluded = set(Path(sys.argv[3]).read_text().splitlines())
    rows = [r for k, r in data.items() if k not in excluded]
    if len(sys.argv) > 4:
        Path(sys.argv[4]).write_text("".join(h+"\n" for h in sorted(data.keys() & excluded)))
    print(len(rows), Counter(t for _, t in rows), file=sys.stderr)
    json.dump(rows, sys.stdout, ensure_ascii=False)
