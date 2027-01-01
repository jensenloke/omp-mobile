"""Supplement the two existing continuation fits with balanced speech acts.

This synthetic generator is used offline only. An identical request can
appear inside direct speech, a withdrawal or a question about the UI.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys
from unicodedata import normalize


def key(s):
    return hashlib.sha256(''.join(c for c in normalize('NFKC', s).casefold() if c.isalnum()).encode()).hexdigest()


def augment(raw, broad):
    rng = random.Random(510650 if broad else 135055)
    records = {key(q): (q, t) for q, t in raw}

    def choose(s):
        return rng.choice(s.split('|'))

    def put(s, label):
        lead = choose('|||||sure|thanks|yes|ok|okay|alright|right|cool|great|fine|sorry|hey|and|so|well|nice|excuse me|um|mate|ah')
        end = choose('|||||please|thanks|now|for me|if possible|pls|thanks a lot|thank you|on here|cheers|thx|ok|for us')
        s = ' '.join((lead + ' ' + s + ' ' + end).lower().split()) + choose('|||.|?|!')
        if rng.random() < 0.13:
            pairs = [i for i in range(1, len(s)) if s[i-1:i+1].isalpha()]
            if pairs:
                i = rng.choice(pairs)
                s = s[:i-1] + s[i] + s[i-1] + s[i+1:]
        records.setdefault(key(s), (s, 'other' if label == 'mention' and not broad else label))

    for i in range(3750):
        modal = choose("|||pls|can you|will you|would you|would you mind|could you|please|let's|can we|"
                       "can u|could we|might we|any chance you could|i want you to|i need you to|you can|i’d like you to|why don't we")
        when = choose("|||||now|this time|again please|whenever you're free|once you're ready|when you can|"
                      "after that|as soon as possible|if you don't mind|if that's ok|when possible|from there")
        count = choose("a few|a couple|10|ten|six|twenty|five|three|several|a bunch|some")
        unit = choose("names|photos|items|entries|files|pictures|results|shots|filenames|images|lines|rows|details")
        chunk = choose("group|set|page|batch|lot|list|ten|10|few|section|bunch|screen|block")
        page = choose("page two|the next page|the following page|the next lot|page 2|the second page|the rest|"
                      f"another {chunk}|the next {chunk} of {unit}|the next {chunk}|the remaining {unit}|"
                      f"the rest of those {unit}|the rest of the {unit}|the rest of that list|{count} more|"
                      f"{count} more {unit}|more of the {unit}|a further {chunk} of {unit}|more of them|the remainder")
        show = choose("||show me|let me see|bring up|give me|display|retrieve|list|pull up|read out|include|get me")
        advance = choose(f"{show} {page}|{show} {page}|{show} {page}|go on to {page}|let's see {page}|"
                         f"move on to {page}|continue to {page}|go forward one page|keep showing me the {unit}|"
                         f"carry on with the list|continue the list where it stopped|keep listing those {unit}|"
                         f"pick up where you left off|display what comes after that|show the rest from there")
        ask_more = choose(f"{modal} {advance} {when}|{modal} {advance} {when}|{page} {when}|"
                          f"i'd like to see {page}|can i get {page}|what have you got on {page}|"
                          f"what comes next in the list|what about {page}|are there any more {unit} to show me|"
                          f"what's on {page}|what's left of the {unit}|let me have {page} {when}")
        target = choose("that|it|the same folder|those files|this folder|the previous lookup|the last check|"
                        "that operation|that request|your search|that folder|the same thing|the scan|your last task|that last search")
        again = choose("a second time|again|one more time|once more|another time|one last time|all over again")
        go = choose("another shot|another go|another try|one more chance|a second try|a second shot|"
                    "one more attempt|another chance|a fresh try|a new attempt|one last go")
        repeat = choose(f"repeat {target}|run {target} {again}|check {target} {again}|read {target} {again}|"
                        f"try {target} {again}|try {again}|restart {target}|recheck {target}|give {target} {go}|"
                        f"give it {go}|do that {again}|have {go}|make {go}|rerun {target}|retry {target}|"
                        f"redo {target}|try the same search|repeat the failed search|retry|try again")
        fixed = choose("|||the problem is gone|storage is back|permissions are ok now|i allowed that|i've fixed it|"
                       "access is allowed now|the folder is available|i remade that directory|the files are there now|"
                       "it should work this time|i fixed permissions|i moved it back|the folder is back|i sorted the access")
        ask_retry = choose(f"{fixed} {modal} {repeat} {when}|{fixed} {modal} {repeat}|{modal} {repeat} {when}|"
                           f"{go} please|{modal} give it {go} {when}|could you take {go} at {target}|"
                           f"{modal} {repeat} {fixed}|{modal} try again after the error|{fixed} please retry now")
        put(ask_more, 'next')
        put(ask_retry, 'retry')
        mention = rng.choice([advance, repeat, page, ask_retry, ask_more])
        change = choose("||on second thought|actually|wait|no|scratch that|sorry|oops|never mind|hold on|correction|"
                        "on reflection|hang on|in fact|come to think of it|i changed my mind|no wait|forget that")
        drop = choose("i have enough|that's plenty|we're done|no thanks|no more|nothing else|you can stop there|"
                      "i'm fine now|i'm good for now|i got what i needed|i'm all set|i'm done|leave that for later|"
                      "there's no need|i have everything i need|that will do|that's all i need|i can manage|don't bother|"
                      "call it off|cancel it|skip the rest|forget it|let's stop here|leave it alone|i got it|stop now|"
                      "don't worry about it|i no longer want that|i will do it myself|i'd rather you didn't|we can skip this")
        put(choose(f"{mention}. {change} {drop}|{mention}, {change} {drop}|{drop} so no need for {page}|"
                   f"{change} {drop}|{drop}, don't {repeat}|i didn't ask you to {advance}|we can stop without {page}|"
                   f"forget about {page}|no need to {repeat}|i'm not asking you to {repeat}|i won't need {page}"), 'cancel')
        put(choose(f"can you explain what happens if i say {mention}|what would it take to {repeat}|"
                   f"i remember asking you to {mention}|would we need permission to {repeat}|will you ask before you {advance}|"
                   f"if i let you {repeat} would you save it|do you mean i can {mention}|did i ask for {page}|"
                   f"what did you mean by {mention}|can you tell me how to {advance}|what does {page} mean|"
                   f"why would you {repeat}|you told me to {repeat}|would i have to {repeat}|i might want {page} later|"
                   f"i was wondering about {page}|can i {repeat} when i get home|would {page} be different"), 'mention')
        obj = choose("disk space|battery|usage|RAM|cell signal|battery status|a different app|my other phone|movies|"
                     "text files|the cloud|my laptop|my sister's phone|sound recordings|the instructions|the weather")
        put(choose(f"next i need help with {obj}|show me more about {obj}|{advance} for {obj} instead|"
                   f"{repeat} but do it on {obj}|check {obj} next|give me {page} for {obj}|"
                   f"i need additional details on {obj}|how do i check {obj} next|try checking {obj} this time"), 'other')
    return records


if __name__ == '__main__':
    mode, source, exclude = sys.argv[1:4]
    assert mode in ('broad', 'specialist')
    data = augment(json.loads(Path(source).read_bytes()), mode == 'broad')
    reserved = set(Path(exclude).read_text().splitlines())
    rows = [v for k, v in data.items() if k not in reserved]
    if len(sys.argv) > 4:
        Path(sys.argv[4]).write_text(''.join(h+'\n' for h in sorted(data.keys() & reserved)))
    print(len(rows), Counter(t for _, t in rows), file=sys.stderr)
    json.dump(rows, sys.stdout, ensure_ascii=False)
