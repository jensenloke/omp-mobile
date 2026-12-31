"""Train scope decisions on paired changes of meaning, never on test questions.

A positive means one ordinary image metadata lookup could satisfy the
request. Locations, dates and the action are still separate predictions.
"""
from collections import Counter
from pathlib import Path
import hashlib, json, random, sys
from unicodedata import normalize


def digest(q):
    words = "".join(c for c in normalize("NFKC", q).casefold() if c.isalnum())
    return hashlib.sha256(words.encode()).hexdigest()


def pairs(base):
    rng = random.Random(82864167)
    # Retain a representative slice of each existing scope. Leave space
    # for difficult contrasts within the original memory budget.
    data = {digest(q): (q, t) for q, t in rng.sample(base, 33000)}

    def one(bank):
        return rng.choice(bank.split("|"))

    def put(s, decision):
        q = " ".join(s.lower().split())
        data.setdefault(digest(q), (q, decision))

    def contrast(a, b, reason):
        pre = one("||||||||uh|ok|hey|right|so|yeah|wait|actually|erm|alright|hi|pls|fine|hmm|now|oh")
        post = one("||||||||please|for me|if you can|ok|ty|thanks|pls|now")
        end = one("||||?|?|.|...|!")
        for phrase, label in [(a, "supported"), (b, reason)]:
            if rng.random() < 0.15:
                spots = [i for i in range(len(phrase)-1) if phrase[i].isalpha() and phrase[i+1].isalpha()]
                if spots:
                    i = rng.choice(spots)
                    phrase = phrase[:i] + phrase[i+1] + phrase[i] + phrase[i+2:]
            put(f"{pre} {phrase} {post}{end}", label)

    for _ in range(1850):
        f = one(
            "dcim/camera|the dcim folder|camera roll|my camera|dcim|camera folder|the camera directory|"
            "downloads|download|the download folder|my downloads|my documents|documents|my docs folder"
        )
        img = one("images|photos|pics|pictures|shots|snaps|photo files|photographs|image files")
        date = one("recently|today|this week|yesterday|over the last 5 days|in the last few days|lately|this past week")
        action = one(
            "list|give me the names of|show me|pull up|total the size of|count|get me a list of|"
            "check how many|tell me the sizes of|name|calculate the space used by|how many|how big are"
        )
        subject = one(
            f"the {img} in {f} {date}|my {img} under {f}|all {img} i added to {f} {date}|"
            f"my {f} {img}|the new {img} in {f}|the {img} that got saved to {f} {date}"
        )
        asker = one("can you|could you|would you|i need you to|i'd like you to|please|help me|just|")
        task = one(
            f"{asker} {action} {subject}|{asker} {action} {subject}|{action} {subject}|"
            f"how many {img} ended up in {f} {date}|how much room is taken by {subject}|"
            f"what is the total size of {subject}|which {img} did i save in {f} {date}"
        )
        place = one(
            f"{f}|{f} please|the ones from {f}|pick {f}|use {f}|"
            f"i usually keep them in {f}|you'll find all of them under {f}|i think it was {f}|"
            f"they are probably saved under {f}|that would be {f}|yes they should be in {f}|"
            f"{f} is where to look|try my {f}|all of those should be in {f}|start with {f}"
        )
        base_request = one(f"{task}|{place}")
        join = one(" -- |. |, | ... | and | but | though |, actually |. on second thought | then |, wait |; ")
        keep = one(
            "that's it|that is all|nothing else|just those|go ahead|just check that|only that|"
            "do that for me|no need to do anything else|leave everything else alone|sizes only|"
            "i just need a number|names and sizes|give me the total|the total is enough|just the filenames"
        )
        stop = one(
            "forget this|leave it|skip the search|sorry never mind|i withdraw that|don't do a thing|"
            "i changed my mind|don't run anything|scrap the idea|scratch the request|i take it back|"
            "we can do this some other time|cancel the whole thing|please stop|that's wrong, forget it|"
            "no lookup please|leave them alone|not anymore|scratch it|i'll do it myself|hold on, no|"
            "i don't need that now|hold off|stand down|call the whole thing off|no more checking|"
            "i didn't mean that|don't repeat it|forget it all|maybe later|don't start|not now|"
            "cancel that|actually no|sorry ignore that|no need for a search|don't access those files|"
            "let's do that later|please don't go ahead|i've decided against that|can we skip it"
        )
        contrast(base_request + join + keep, base_request + join + stop, "withdraw")

        here = one(
            "this phone|the current phone|this handset|here|my phone|this device|this android phone|"
            "the phone i'm on|my local phone|my current device|this mobile"
        )
        away = one(
            "my work device|my spare phone|a different phone|my last handset|my old mobile|my friend's tablet|"
            "a second device|my previous phone|the cloud|a shared drive|the family pc|my iphone|my old tablet|"
            "my laptop|the ipad|my wife's phone|my android tablet|their machine|my old phone|my desktop|"
            "somebody else's phone|his phone|my other mobile|the team's server|the remote device|her camera"
        )
        template = one(
            f"{base_request} on @|{base_request} on @|{base_request} from @|{action} the {img} on @ in {f}|"
            f"on @ please {action} {subject}|{f} on @|i meant {f} on @|"
            f"{action} {date} {img} in @'s {f}|the ones stored on @ in {f}|check @'s {f} for {img}"
        )
        contrast(template.replace("@", here), template.replace("@", away), "outside")

        other = one("today|yesterday|last month|the previous week|the day before|last sunday|this week|a week ago")
        unit = one("hour|minute|month|year|week|second") + "s"
        n = one("2|3|4|6|12|8|10|two|three|four|five|seven|14|20")
        if rng.random() < .36:
            prefix = one(f"{action} the {img} saved in {f} during the last {n}|{f}, the past {n}")
            contrast(prefix + " days", prefix + " " + unit, "time")
        else:
            sep = one(
                f"vs {other}|as compared to {other}|compared with {other}|versus {other}|"
                f"and {other} separately|and {other}, give separate totals|and {other} side by side|"
                f"and split them by day|broken down by date|for each day|in separate groups by date|"
                "how does that compare with before|and show me the difference since last week|by day"
            )
            when = one(f"{task}|{f} for {date}|{action} {img} in {f} from {date}")
            contrast(when + " " + one("only|together|as a single total|"), when + " " + sep, "time")

        non_photo = one(
            "clips|audio|movies|pdfs|files|videos|recordings|spreadsheets|notes|voice messages|songs|"
            "books|folders|subdirectories|documents|raw data|zip archives|music|presentations|text files"
        )
        what = one(
            f"{place}, just the @|{place}. only @|{f} for @|{place}, i'm talking about @|"
            f"{place} for those @|{f}. i only need the @|{place} but restrict it to @|"
            f"{action} the @ in {f} that i saved {date}|{action} the @ from {f}"
        )
        contrast(what.replace("@", img), what.replace("@", non_photo), "files")

        filter_by = one(
            "showing animals|including my dog|with any people in them|without people|containing red objects|"
            "where it's raining|that look good|that show a face|that contain addresses|of my kids|"
            "with mountains|of the ocean|taken indoors|with my car in the picture|with text in them|"
            "where everyone is smiling|containing a person|of cats|that are blurry|that show my family|"
            "with readable writing|with no faces in them|with my sister in them|of food|of receipts|of us"
        )
        visual = one(
            f"{place}, only the ones {filter_by}|{task} {filter_by}|{place}. just {img} {filter_by}|"
            f"{action} the {img} {filter_by} from {f}|{base_request}, but only if they're {filter_by}"
        )
        contrast(base_request, visual, "visual")

        phrase = one(
            f"how many {img} were saved to {f} {date}|what size {subject} are|how many {img} are in {f}|"
            f"which {img} were added to {f}|how much space {subject} take up"
        )
        speech = one(
            "i already told you|i explained|i know|you described|they showed us|she said she knows|"
            "i worked out|we spoke about|i previously showed you|i remember|i was asked|i noticed|i told him|"
            "i saw the report on|you already know|we discussed|we saw|someone told me|you told me"
        )
        request = one("show me|can you check|please tell me|i need|i'd like to know|do you know|any thoughts on|find out")
        contrast(request + " " + phrase, speech + " " + phrase, "past")

        cause = one(
            f"so few {img} were saved in {f} {date}|there are so many {img} in {f}|"
            f"my {img} vanished from {f}|{subject} take up so much room|the size of {subject} changed|"
            f"these {img} are in {f}|some {img} are missing from {f}|{f} doesn't have more {img}"
        )
        question = one(
            f"why {cause}|can you explain why {cause}|how come {cause}|help me understand why {cause}|"
            f"do you know why {cause}|what could explain why {cause}|how can i {task} myself|"
            f"tell me why {cause}|if i said {task}, what would you do|what would it mean to {task}|"
            f"any idea why {cause}|is it possible to {task} offline|how would i {task}|"
            f"my friend asked '{task}', what should i say|what tools would you use to {task}"
        )
        contrast(task, question, "explain")

        inside = one(
            f"look under {f}|{f} please|{f} for those|the ones inside {f}|only in {f}|"
            f"i believe they are in {f}|use {f} for that|they'll be under {f}|check {f}|the {f} folder"
        )
        reject = one(
            f"{f} is off limits|the place i don't want searched is {f}|they aren't in {f} anymore|"
            f"anywhere apart from {f}|{f} was wrong|do not look under {f}|not from {f}|"
            f"nothing from {f}|don't repeat the {f} search|i meant anywhere but {f}|"
            f"they used to be in {f} but not any longer|don't include {f}|{f} should be skipped|"
            f"i prefer you stay away from {f}|you can rule out {f}|definitely not {f}|never check my {f}"
        )
        contrast(inside, reject, "withdraw")
        if rng.random() < .6:
            contrast(place, place + join + one(
                "include all subfolders|look inside the subdirectories too|every nested folder please|"
                "plus its child folders|and search recursively|as well as all folders inside it"
            ), "outside")
    return data


if __name__ == "__main__":
    train = pairs(json.loads(Path(sys.argv[1]).read_bytes()))
    exclude = set(Path(sys.argv[2]).read_text().splitlines())
    output = [row for key, row in train.items() if key not in exclude]
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text("".join(h + "\n" for h in sorted(train.keys() & exclude)))
    print(len(output), Counter(t for _, t in output), file=sys.stderr)
    json.dump(output, sys.stdout, ensure_ascii=False)
