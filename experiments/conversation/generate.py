"""Generate training inputs only. No prompt matching ships with the client."""

import itertools, json, random, sys, hashlib
from pathlib import Path
from collections import Counter
from unicodedata import normalize

rng = random.Random(311226)


def key(q):
    return "".join(c for c in normalize("NFKC", q).casefold() if c.isalnum())


def digest(q):
    return hashlib.sha256(key(q).encode()).hexdigest()


def one(s):
    return rng.choice(s.split("|"))


def items(s):
    return s.split("|")


def augment(text):
    if rng.random() < 0.17:
        pos = [i for i, c in enumerate(text[:-1]) if c.isalpha() and text[i + 1].isalpha()]
        if pos:
            j = rng.choice(pos)
            text = text[:j] + one(text[j + 1] + text[j] + "||" + text[j] * 2) + text[j + 2 :]
    return " ".join(
        (
            one(
                "|||please|hey|ok|ok can you|can u|hi|quick one|now|could you|i need you to|would you|tell me|just|so|actually"
            )
            + " "
            + text
            + " "
            + one("||||||please|for me|now|pls|thanks|on my phone|right now|if possible")
        ).split()
    ).lower()


rows = {}


def add(text, intent, mode=None, folder=None, period=None, *, plain=False):
    q = text.lower().strip() if plain else augment(text)
    if not key(q):
        return
    label = [intent, mode, folder, period]
    if q in rows and rows[q] != label:
        return
    rows[q] = label


def group(label, bank, n):
    for text in items(bank):
        add(text, label, plain=True)
        for _ in range(n):
            add(text, label)


group(
    "help",
    (
        "what can you do for me|what are you able to do|what can i ask you|what are your functions|"
        "which tools are available here|what tool calls can you make|what can i do with this thing|"
        "explain your abilities|show the commands you support|how do I use you|"
        "show me what you can help with|what do you do on android|what actions are supported|"
        "what's available in this chat|what local tools do i get|which features are enabled|"
        "how can you help|what exactly can this app do|what type of tasks can i give you|"
        "what kind of phone checks can you run|what capabilities do you have|show your capabilities|"
        "list the things you can do here|explain this assistant|what are your limits|"
        "how can i get started with omp|what are you good at|which tasks are possible offline|"
        "what kind of assistant are you|walk me through the features|what tools are there|"
        "what commands work here|what can this assistant do|give me some examples of things you do|"
        "what sort of questions can i ask|show me how to use this|how does this work|"
        "what can you now do with the tools|show commands|help me get started"
    ),
    11,
)
for _ in range(610):
    m = one("memory|ram|device memory|phone ram|system memory|working memory|my ram")
    a = one("process|program|app|application|service|background app|apps|processes")
    v = one(
        "using|consuming|taking|eating|taking up|hogging|occupying|chewing through|gobbling|wasting|grabbing"
    )
    add(
        one(
            (
                "what's V all the M|which A is V my M|what is V so much M|who is V up my M|"
                "identify the A V too much M|why is M so high|what uses the most M|show M per A|"
                "where did all my M go|which A have the biggest M usage|rank A by M|what is making M low|"
                "what ate the M|break down M by A|why have I run out of M|list the biggest M hogs|"
                "why is my M full|what's filling M up|what used all the M|is an A V up all my M|"
                "name the top M consumer|find what's V the M|what caused that M usage|what's draining M|"
                "M usage by A"
            )
        )
        .replace("M", m)
        .replace("A", a)
        .replace("V", v),
        "attribution",
    )
for _ in range(570):
    n = one(
        "photo|photograph|image|picture|jpeg|snap|photo i took|camera picture|png|screenshot|attached picture|attachment"
    )
    add(
        one(
            (
                "what can you see in my N|describe this N|what does this N show|what's written in the N|"
                "identify the animal in the N|inspect the N for faces|what number is displayed in my N|"
                "which of my Ns show a cat|find all Ns with a bicycle|what colour is the car in the N|"
                "read the level shown on the N|look at the N and tell me the time|"
                "what is shown in the last N|where was this N taken|who is in this N|see what's on my N|"
                "tell me what my N is of|how much space is left according to the N|"
                "what battery percentage is in the N|how many of those Ns contain people|"
                "can you see the dog in my N|which N has a blue bus|analyze this N"
            )
        ).replace("N", n),
        "visual",
    )
group(
    "question",
    (
        "can you see pictures|can this model take image inputs|how do i send you an attachment|"
        "is this model multimodal|does this chat support photos|will you be able to read my images|"
        "are you text only|how do you access my gallery|would you need my permission to do that|"
        "do you need permission to list camera files|do you ask for approval when reading pictures|"
        "does looking at photos require consent|if i asked you to list pictures would you scan them|"
        "how would you get stats about my photos|can you explain how to list my photos|"
        "how can i check the number of images in a folder myself|"
        "what would happen if I asked for a list of recent pictures|"
        "could you list my photos in theory|would you be able to search DCIM if i let you|"
        "is it possible to count my photos without opening them|"
        "teach me how to check camera storage|explain photo permissions|"
        "would scanning photos be private|how do i find my photos|"
        "how would you count the newest camera shots|"
        "do not actually run anything just explain how to do it|"
        "what if i wanted you to check my photos|if i say show me my photos what do you do|"
        "do you have access to the camera directory|are you allowed to open my gallery|"
        "could this see my photos without permission|why do you need access to files|"
        "is it possible to attach pictures|what types of images can you handle|"
        "how would you find photos from yesterday without looking at them"
    ),
    10,
)
group(
    "cancel",
    (
        "cancel|cancel it|stop|no thanks|don't|cancel that|forget that request|don't bother|"
        "i changed my mind|skip that|drop it|nevermind|never mind about those photos|stop looking|"
        "don't do that|do nothing|no don't do it|ignore that request|forget it|don't read anything|"
        "i'd rather you didn't|call it off|cancel the lookup|cancel the search|"
        "do not check those photos|stop searching|no more photos|leave it alone|"
        "forget the earlier question|no cancel|no pictures please|i don't want a report any more|"
        "cancel the photo list|no i take it back|skip my previous question|don't access that folder|"
        "ignore the photo request|back out|don't open my files"
    ),
    6,
)
group(
    "next",
    (
        "more|next|next page|keep going|show the rest|more of those|show the next batch|"
        "carry on with the list|the remaining ones|list the others|next ten|next 10 please|"
        "show the next ones|scroll down|continue the list|anything else in that folder|and the rest|"
        "let me see more|page two|go to the following page|show me the rest of the pictures|"
        "continue where you left off|see the rest please|show the remainder|the next screen|"
        "any more images"
    ),
    6,
)
group(
    "recap",
    (
        "what did you find|how many was that|what was the total|what was that count again|"
        "remind me how many|what was the size again|and how much space was that|what was the result|"
        "repeat the last result|repeat your answer|what did i ask you|repeat the count|"
        "sum that up for me|what did you just tell me|so how many is that|summarise what you found|"
        "just tell me the count again|how many did you find in there|"
        "that's how many photos in total|remind me of those numbers|recap please|"
        "can i hear that again|and the total size|what was the answer again|"
        "repeat the figures from before"
    ),
    6,
)
group(
    "retry",
    (
        "retry|try that again|try it now|try again please|give that another go|do that search again|"
        "run it again|check it again|let's retry|repeat the search|recheck now|"
        "ok i've granted permission try again|search again|the folder exists now try it again|"
        "it should work now retry|see if it works now|check that same folder again|"
        "do the same check now|try that once more|one more try|redo that search"
    ),
    6,
)
group(
    "other",
    (
        "how are you|hello|hi|thank you|thanks|yes|ok|fine|show me my device stats|"
        "summary of my phone|how much memory is left|how much ram is being used|"
        "what's my available ram|how much memory do my apps have available|show total ram|"
        "what is my ram usage|how much storage is left|disk left|free disk space|space used|"
        "why is my storage full|check memory|device status|ram and storage|how full is my phone|"
        "phone battery percentage|what is my current charge|what's the battery at|battery|"
        "is the phone charging|is it connected to a charger|battery health|when did I last charge|"
        "how much longer will my battery last|is my phone hot|phone temperature|android version|"
        "how many apps do i have|what model of phone is this|what can my processor do|"
        "where are my notes|how do i use my camera|take a picture|open the camera|"
        "what lens does the camera have|explain how a camera works|tips on taking pictures|"
        "what do you think about android|read notes in my workspace|"
        "which files are in the current directory|"
        "tell me how much free space i have and list screenshots|give me the screenshot details|"
        "when were those screenshots taken|which is the largest of those screenshots|"
        "latest screenshot size|how many screenshots|list the screenshots|"
        "show all my recent screenshots|extract the text from a screenshot using OCR|"
        "read my screenshot with OCR|run OCR on a picture|"
        "how large are the three latest screenshots|how does an llm work|help me write a story|"
        "help me debug this program|help me with a script|what do you know about my phone|"
        "what's the weather|what can you tell me about singapore|how can you build apps|"
        "help me to use the command line|what kind of camera is in this phone|"
        "explain how to make a pdf|are you online|what did my battery show|"
        "cancel that battery request|show this phone's software version|"
        "can you help me with a spreadsheet|which apps are installed|what is a process|"
        "what is the current time|compare prices in these files|what is the capital of Japan|"
        "help me write an email|what is a jpeg|show my photos and the battery|"
        "phone storage and the number of photographs|how to take better pictures on android|"
        "list the files in my home directory|how can i save memory|"
        "how to prevent apps using too much ram"
    ),
    9,
)
for _ in range(1000):
    n = one(
        (
            "audio files|videos|screenshots|PDF files|invoices|receipts|MP4s|documents|downloads|files|"
            "media files|folders|text documents|notes|movies|voice memos|spreadsheets|messages|music|"
            "songs|screenshots|screen captures|archives|code files|zip files|pictures and videos"
        )
    )
    add(
        one(
            (
                "how many|show me the most recent|give me stats on|list|check the size of|count|find my|"
                "show a list of all|what about|what are the newest|what did i get for|send the|open my|"
                "total up the size of|details for|tell me the names of"
            )
        )
        + " "
        + n
        + " "
        + one(
            (
                "|from today|from two days ago|in my downloads|in documents|in DCIM|on the phone|"
                "in the camera directory|in the last few days|in my projects|in the photos folder|yesterday|"
                "from last week|in phone-lab|in my camera roll|in this folder"
            )
        ),
        "other",
    )
for _ in range(450):
    add(
        one(
            (
                "send|delete|upload|move|copy|hide|rename|edit|compress|share|post|convert|import|print|"
                "mail|backup|back up|sync|resize|clean up|remove|write a script for|"
                "write a program to count|create a file of|how do i take|how to make|take|create"
            )
        )
        + " "
        + one(
            (
                "my photos|the new pics|camera images|those pictures|photographs|the newest photo|"
                "the photos i took recently|photos in DCIM|all the images in downloads|my camera shots|"
                "my gallery|pictures from yesterday|pictures under Documents"
            )
        ),
        "other",
    )
folders = dict(
    camera=(
        "DCIM|Dcim/Camera|the DCIM directory|my camera folder|camera|my camera roll|"
        "camera photos folder|the camera directory|/sdcard/DCIM/Camera|camera storage|"
        "the main camera folder|DCIM camera|the dcim folder"
    ),
    download="Downloads|Download|the downloads folder|my download directory|my downloads|download folder|/sdcard/Download",
    documents="documents|Documents folder|my documents directory|the documents folder|/sdcard/Documents|my documents",
    unknown=(
        "an external sd card|a custom directory|my cloud drive|a shared album|my laptop|"
        "another folder|Pictures|Pictures/Other|DCIM/Private|WhatsApp|my backup|my vacation album|"
        "my desktop|an album called Summer|my gallery backup|a folder named Beach|a subfolder|"
        "another directory|an external drive"
    ),
)


def choose_folder():
    f = rng.choice(["none"] * 5 + ["camera"] * 4 + ["download"] * 2 + ["documents"] * 2 + ["unknown"] * 2)
    return f, one(folders[f]) if f != "none" else ""


periods = dict(
    recent=(
        "over the last few days|recently|from a few days back|lately|over the past couple of days|"
        "from the past few days|in recent days|in the last few days|from these last few days|"
        "in the past few days|from the last several days|recent ones|most recently|just lately"
    ),
    today=(
        "today|from today|since this morning|earlier today|on today's date|from this morning|"
        "so far today|that were saved today"
    ),
    yesterday="yesterday|from yesterday|yesterday only|just yesterday|from the day before today|for yesterday",
    days=(
        "in the last # days|over # days|from the last # days|in the past # days|from these # days|"
        "for # days|over the past # days|going back # days|during the previous # days|within # days|"
        "for the last # calendar days"
    ),
    top="newest #|most recent #|last #|latest #|# most recent|# newest|first #|# latest",
    all="all|every one of|all of|the full set of|the entire collection of|each of",
    week="this week|from this week|this calendar week|since monday|since the start of the week",
    two="since yesterday|from yesterday to today|yesterday and today|for both today and yesterday",
    unclear=(
        "in May|on my holiday|on monday|last weekend|last week|last month|between two dates|"
        "in the last hour|from Tuesday|since last year|on friday|at night|from two weeks back|"
        "on the 18th|between 9 and 10|older than a week|in january|for this month|"
        "in the last 24 hours|after lunchtime|in february|taken on Christmas|before today|"
        "on the previous weekend"
    ),
)


def quantity():
    return one("two|three|four|five|six|seven|eight|nine|ten|twenty|2|3|4|5|6|7|12|14|15|20|25|31")


def what(p):
    thing = one(
        (
            "photos|photographs|pictures|pics|shots|snaps|images|image files|jpgs|jpegs|camera shots|"
            "photo files|photo filenames|snapshots"
        )
    )
    if rng.random() < 0.25:
        thing = (
            one("photos|pictures|pics|shots|snaps|images|photographs")
            + " "
            + one(
                (
                    "i took|i shot|i snapped|I captured|I got|I saved|i've taken|we took|i have|on my phone|"
                    "saved on the phone|taken on this device|added"
                )
            )
        )
    w = one(periods[p]).replace("#", quantity()) if p != "none" else ""
    if p == "recent" and rng.random() < 0.65:
        return one("recent|latest|most recent|new|newest|last few") + " " + thing
    if p == "top" or p == "all":
        return w + " " + thing
    if p != "none" and p != "unclear" and rng.random() < 0.15:
        thing = "all " + thing
    return (thing + " " + w).strip()


modes = dict(
    stats=(
        "how many|compute the size of|total size of|count my|stats of the|statistics about|"
        "how much space is taken up by my|what are the stats for|work out storage for|"
        "check the stats of|show me stats on|combined size of|give me a summary of my|"
        "total bytes used by|what is the count of|how big are the|check the number of|"
        "tell me the stats of|report on the|give me stats on|how much space do i use for|"
        "how many of my|total the sizes of|summarize|give me a count of|what's the size of|"
        "find the total size for|give me some stats for|count all the|stat summary for"
    ),
    list=(
        "list|list my|list out my|show me all the|show me the|which|what|find|bring up the|"
        "give me a list of|display the|can i see my|get me the names of the|show the file names for|"
        "name the|see my|show details of|make a list of my|give me a rundown of|"
        "get the filenames of|what are my|let me see the|pull up my|give me names and sizes of|"
        "show me a listing of|give me the dates of|get me a list of the|show a list of my|show my|"
        "look up my|find all my|list out all the"
    ),
)
for _ in range(4600):
    mode = one("list|stats")
    f, where = choose_folder()
    p = one("none|none|none|recent|recent|recent|today|yesterday|days|days|top|top|all|two|week|unclear")
    phrase = what(p)
    if f == "none":
        if rng.random() < 0.22:
            phrase += " " + one("on this device|in my gallery|on my phone|that i've taken")
    elif rng.random() < 0.65:
        phrase += " " + one("in|under|from|inside|stored in|saved in|in folder|in my|on") + " " + where
    elif rng.random() < 0.5:
        phrase = where + " " + phrase
    else:
        phrase = "in " + where + " " + phrase
    if rng.random() < 0.15:
        opt = (
            "count and size|summary|statistics|total size|stats|size in bytes|how many|count"
            if mode == "stats"
            else "names|list|filenames|names and dates|listing|file names"
        )
        phrase = phrase + ", " + one(opt)
    else:
        phrase = one(modes[mode]) + " " + phrase
    if rng.random() < 0.07:
        phrase = (
            one(
                (
                    "ignore my battery question|forget about ram|cancel my last question|"
                    "never mind the phone stats|don't check the device instead|drop that request instead|"
                    "forget the first one|i meant|change that to|instead of the phone status"
                )
            )
            + ", "
            + phrase
        )
    add(phrase, "photo", mode, f, p)
for _ in range(480):
    mode = one("list|stats")
    p = one("none|recent|today|yesterday|days|top|all")
    thing = one(
        (
            "camera photos|camera images|camera shots|camera snaps|camera pictures|camera roll photos|"
            "camera roll|DCIM photos|camera files"
        )
    )
    w = one(periods[p]).replace("#", quantity()) if p != "none" else ""
    if p == "recent":
        thing = one("recent|newest") + " " + thing
    elif p in ("top", "all"):
        thing = w + " " + thing
    else:
        thing += " " + w
    add(one(modes[mode]) + " " + thing, "photo", mode, "camera", p)
for k, bank in folders.items():
    for w in items(bank):
        add(w, "scope", "none", k, "none", plain=True)
for _ in range(1530):
    f, where = choose_folder()
    if f == "none":
        continue
    prev = one("|".join(s for k, s in folders.items() if k != f and k != "unknown"))
    a = (
        one(
            (
                "use W|W i meant|look under W|actually W instead|check W|in W|W|W|W only|search W|"
                "the one in W|just W|go with W|i mean W|from W|W is where they are|try W|no W|not X use W|"
                "X no W|forget X i meant W|X sorry W|switch to W|W not X|not X, W|don't look in X use W|"
                "look in W instead of X|I said W|they're under W|W instead|W rather than X|W for those|my W|"
                "you'll find them in W|the W directory"
            )
        )
        .replace("X", prev)
        .replace("W", where)
    )
    add(a, "scope", "none", f, "none", plain=rng.random() < 0.38)
for _ in range(650):
    p = one("today|yesterday|recent|days|top|all|unclear|two|week")
    w = one(periods[p]).replace("#", quantity())
    add(
        one(
            "actually W|just W|W|only W|change that to W|no W|make it W|do W instead|what about W|W only|use W"
        ).replace("W", w),
        "scope",
        "none",
        "none",
        p,
    )
for _ in range(460):
    mode = one("stats|list")
    v = (
        one("stats|the count and total size|a summary|the numbers|a count|how many|statistics|the size")
        if mode == "stats"
        else one(
            "a list|the file names|a listing|names and dates|names|list them|list those|names and sizes"
        )
    )
    f, w = choose_folder()
    add(
        one("actually|change that to|i want|i meant|instead show|just|only|no i prefer")
        + " "
        + v
        + one("| instead| for those| for them| this time")
        + (" in " + w if w else ""),
        "scope",
        mode,
        f,
        "none",
    )
for _ in range(490):
    mode = one(modes[one("stats|list")])
    f, w = choose_folder()
    phrase = mode + " " + what(one("recent|today|none|top")) + " " + w
    add(
        one(
            (
                "don't Q|do not Q|Q actually forget it|Q no cancel that|Q nevermind|Q no wait don't do that|"
                "Q but don't do anything|Q wait stop|Q sorry i'd rather not|Q no skip that|"
                "Q on second thought cancel"
            )
        ).replace("Q", phrase),
        "cancel",
    )
for _ in range(345):
    q = (
        one(modes[one("stats|list")])
        + " "
        + what(one("recent|top|days|none|today"))
        + " "
        + one(folders["camera"])
    )
    add(
        one(
            (
                "what if i said Q|what would happen if i asked you to Q|"
                "if i were to say Q would that need approval|explain how to Q|can you teach me how to Q|"
                "would you ask before you Q|how would you Q|could you Q without my permission|"
                "imagine i asked you to Q|how can i Q myself|if i ask you to Q would you see the pictures|"
                "would you be able to Q without asking"
            )
        ).replace("Q", q),
        "question",
    )
# Out-of-domain requests often share words with the controlled inventory.
for _ in range(830):
    action = one(
        (
            "find|look for|get|show the newest|open|what are the|help me find|search for|do you see|"
            "is there a|check for|locate|what's the biggest|how many|where is my|show details for|"
            "what files are in|download|show me free space for|when did i save|which is the biggest|"
            "are there any|list all|print out"
        )
    )
    content = one(
        (
            "pdfs|zip files|videos|subfolders|spreadsheets|workbooks|screenshots|screenshot files|"
            "plain text files|downloads|folders|recordings|code|files|Word documents|documents|notes|"
            "movies|files ending in mp4|powerpoint slides|invoices|attachments|music tracks|mp3 files|"
            "presentations|word files|data on disk|scripts"
        )
    )
    where = (
        one("in|from|under|saved in|added to|inside") + " " + one(folders[one("documents|camera|download")])
    )
    add(
        one("i need to |i'm trying to |can you |i'd like you to |let's |||")
        + action
        + " "
        + content
        + " "
        + where,
        "other",
    )
for _ in range(660):
    device = one(
        (
            "phone|handset|laptop|android|mobile|browser|screen|internet|device|computer|os|app|disk|"
            "processor|cpu|wifi|connection|system|phone's storage|network|battery|storage space|"
            "photo app"
        )
    )
    add(
        one(
            (
                "why is my A so slow|what is wrong with the A|help me figure out my A|"
                "what kind of A does this phone have|what is using up the A|what is eating the A|"
                "what is filling my A|how do I speed up my A|why is A slow|what's consuming A|is the A ok|"
                "how much A space is left|what is it that drains the A|can you find out about my A|"
                "what is using all my A|why is my A running out|i'm having trouble with my A|"
                "the A keeps crashing|could this A be a problem|what can an A do|where did the A go|"
                "can you explain my A|how much A is remaining|repair my A|how do i check the A|find A issues"
            )
        ).replace("A", device),
        "other",
    )
for _ in range(480):
    camera = one(
        (
            "camera|front camera|camera app|wide angle camera|rear camera|phone camera|new camera|"
            "camera module|camera on this device|handset camera|photo software"
        )
    )
    add(
        one(
            (
                "what A have i got|which A do i have|where's the A on the phone|open the A|"
                "why is the A slow|how do i turn on the A|what are the A specs|"
                "what features does the A have|how good is my A|does the A work|can you access the A|"
                "can you use the A|can you turn on the A|what type of A is there|show A specs|"
                "can this A shoot video|tell me about this A|how can i fix the A|"
                "how many megapixels is my A|does my A have zoom|A is blurry|"
                "what model A did they put in my android"
            )
        ).replace("A", camera),
        "other",
    )
for _ in range(360):
    add(
        one(
            (
                "how much|how many GB of|how much is available for|show|tell me about|report on|current|"
                "give me my|show remaining|free|what is my|what's the available|what is left of my|"
                "can you check|how much free"
            )
        )
        + " "
        + one(
            (
                "memory|working memory|ram|memory on my phone|system ram|memory available for apps|"
                "memory in use|app memory|RAM capacity|ram usage|free memory|memory usage"
            )
        )
        + " "
        + one(
            (
                "left|is free|do i have|on this phone|remaining|available|does my phone have|is left over|"
                "has been used|today|overall|total|for applications|in the system|in total"
            )
        ),
        "other",
    )
for _ in range(720):
    mode = one("list|stats")
    f, where = choose_folder()
    if f == "unknown":
        f, where = "none", ""
    p = one("today|yesterday|week|two|days")
    q = (
        one(modes[mode])
        + " "
        + one(
            "the latest|the most recent|newest|recent|new|all recent|the new|all|all my|last few|my recent"
        )
        + " "
        + one("photographs|images|jpgs|pictures|pics|photos|shots|snaps")
    )
    period = one(periods[p]).replace("#", quantity())
    w = " " + one("from|under|in|in my") + " " + where if where else ""
    add(q + one(w + " " + period + "| " + period + w), "photo", mode, f, p)
for _ in range(480):
    f, w = choose_folder()
    if f == "none":
        continue
    prev = one("|".join(s for k, s in folders.items() if k != f and k != "unknown"))
    p = one("days|today|yesterday|recent|none|top")
    mode = one("list|stats")
    q = one(modes[mode]) + " " + what(p)
    add(
        q
        + " "
        + one(
            (
                "in W not X|from X no W|under X actually W|in W rather than X|in X wait make that W|"
                "from W instead of X|in X sorry i meant W|in W ignore X|from W not from X"
            )
        )
        .replace("X", prev)
        .replace("W", w),
        "photo",
        mode,
        f,
        p,
    )
for _ in range(380):
    f, where = choose_folder()
    p = one("none|none|recent|recent|all|days|today|yesterday")
    thing = what(p)
    if f != "none":
        thing += " " + one("in|under|saved in|stored in|from") + " " + where
    add(
        one(
            (
                "stats on|stats for|summarise|how many|count|size summary of|i want stats of|numbers on|"
                "show me stats for|what stats do you have on|how many of|totals for|storage stats for|"
                "how much data in|total disk usage of"
            )
        )
        + " "
        + thing,
        "photo",
        "stats",
        f,
        p,
    )
for _ in range(330):
    f = one("camera|download|documents")
    where = one(folders[f])
    add(
        one(
            (
                "don't use W|cancel W|stop that W search|do not look in W|no forget W|not W never mind|"
                "skip W entirely|don't check W|W but cancel|don't look at my W|please don't use W|"
                "stop looking under W"
            )
        ).replace("W", where),
        "cancel",
    )

# Same folder pairs in both directions. Include distractors and word order
# contrasts so the model cannot solve the task from folder frequency.
place = {
    "camera": (
        "DCIM|DCIM/Camera|camera|camera roll|the camera roll|camera folder|the DCIM folder|"
        "my camera directory|my camera roll|the camera directory|dcim camera|the camera|"
        "the DCIM directory"
    ),
    "download": "Download|Downloads|my downloads|the Download folder|the downloads folder|the Download directory|downloads folder",
    "documents": "my documents|the Documents folder|documents|Documents directory|the documents directory|my documents folder",
}
for _ in range(1440):
    values = rng.sample(sorted(place), 2)
    l, r = [one(place[x]) for x in values]
    switch = one(
        (
            "X no Y|X sorry Y|X wait Y|X wait i meant Y|X sorry i meant Y|X actually make it Y|"
            "X actually Y|not X but Y|not X, Y|skip X use Y|X no use Y|change from X to Y|"
            "X scratch that Y|X on second thought Y|from X to Y|no to X yes to Y|X correction Y|"
            "X no I mean Y|i said X but i meant Y|not X look in Y|i meant Y not X|Y instead of X|"
            "Y not X|Y rather than X|Y and not X|go with Y not X|use Y ignore X|Y not the X|"
            "from Y not from X|look in Y not X|i only want Y not X|i want Y instead of X"
        )
    )
    lead = one("||actually|no|try|please|in|under|check|from|use")
    tail = one("|||please|this time|please|thanks|ok")
    for a, b, final in [(l, r, values[1]), (r, l, values[0])]:
        expr = switch.replace("X", a).replace("Y", b)
        if rng.random() < 0.24:
            mode = one("list|stats")
            p = one("none|yesterday|today|recent|top|days")
            add(one(modes[mode]) + " " + what(p) + " in " + expr, "photo", mode, final, p, plain=True)
        else:
            add(
                " ".join((lead + " " + expr + " " + tail).split()),
                "scope",
                "none",
                final,
                "none",
                plain=True,
            )
for _ in range(500):
    thing = (
        one(
            (
                "a breakdown of|how many of|the total capacity used for|amount of space for|"
                "how much space did|how much storage did|size stats on|how much disk space is used by|"
                "how much space do|how much space was used by|how much storage did i spend on|"
                "combined size of|what is the size of|total file size of|what were the sizes of"
            )
        )
        + " "
        + one(
            (
                "the photos|my images|photos|my snaps|new pictures|camera shots|the photographs|pics|images|"
                "pictures that i took|shots i got|photographs i took"
            )
        )
    )
    f, where = choose_folder()
    p = one("today|yesterday|recent|days|week|top")
    w = one(periods[p]).replace("#", quantity())
    if where:
        thing += " " + one("added to|in|from|saved in|under|stored in") + " " + where
    add(thing + " " + one("take |add up to |occupy |use |||") + w, "photo", "stats", f, p)
for _ in range(300):
    question = one(
        (
            "how much storage is free|how much space is left on my phone|what's my battery percentage|"
            "tell me the disk usage|what is my charge level|check my free space|battery level now|"
            "how many screenshots do i have|show me my battery health|give me my disk space|"
            "list my PDFs|tell me the android version|tell me my ram usage|how much memory is left|"
            "what's the charge|am i charging|what's the phone model|show my phone stats"
        )
    )
    add(
        one("drop|cancel|forget|skip|ignore|leave|don't check|stop checking|never mind about")
        + " "
        + one(
            (
                "my camera roll|pictures|the photo search|photos|those stats|the image request|"
                "looking for photos|that folder|DCIM|the camera folder|the photos|photos for now"
            )
        )
        + " "
        + one("instead |just |now |actually |i only want to know |but |")
        + question,
        "other",
    )
for _ in range(280):
    app = one(
        "app|process|service|running app|background app|program|application|android app|installed app"
    )
    add(
        one(
            "show me|break down|details of|tell me|compare|check|what is|rank|find out|which is the highest|explain"
        )
        + " "
        + one(
            (
                "memory consumption|RAM consumption|ram usage|memory in use|memory used|ram use|"
                "memory allocation|amount of RAM used|memory utilization|memory usage"
            )
        )
        + " "
        + one("by|for every|for each|by each|per|of each|of every|in each")
        + " "
        + app,
        "attribution",
    )
for _ in range(300):
    add(
        one(
            (
                "what do you do|what are you capable of|how can you help me|what are you good for|"
                "which tools work|what things can you do|what can i get you to do|list your tools|"
                "which features work|available features|what do i get to use|tell me your abilities|"
                "what are the possibilities|what can you call"
            )
        )
        + " "
        + one(
            (
                "locally|in offline mode|without a network|with no internet|"
                "without connecting to the internet|on this phone|while offline|without mobile data|"
                "on this device|using this setup|on android|here on the phone|with these upgrades|"
                "with a bad connection|while disconnected|with airplane mode on"
            )
        ),
        "help",
    )
for _ in range(330):
    add(
        one(
            (
                "i want to cancel|i want to stop|please call off|cancel|let us drop|forget about|quit|"
                "discontinue|no more|avoid|please do not run|skip"
            )
        )
        + " "
        + one(
            (
                "the request|the image inventory|that camera request|the scan|that lookup|"
                "the picture lookup|the search|the image search|the gallery search|the photo check|"
                "the earlier instruction|the picture count|the picture search|the camera search|"
                "that operation|the file listing|the camera roll check|the search for images|"
                "the photo search|the photo listing|the image list|that check|the last task|the whole thing|"
                "the DCIM scan|the last thing i asked for"
            )
        ),
        "cancel",
    )
for _ in range(330):
    add(
        one(
            (
                "would you need consent to|explain how you would|is it possible to|show me the steps to|"
                "how could i|how can i|would it be safe to|how do i|give instructions to|"
                "what are the steps to|teach me to|i'm only asking how to|describe how to|if i asked you to"
            )
        )
        + " "
        + one("find|count|locate|list|sum up|calculate sizes of|look up|review|check|scan|identify")
        + " "
        + one(
            (
                "my recent pictures|my photos|images|my photographs|camera images|new pictures|"
                "photos taken yesterday|my pictures in DCIM|some photos in the camera folder|"
                "the latest camera photos|the size of all images|the most recent pictures in my downloads|"
                "my photos in the camera directory"
            )
        ),
        "question",
    )

# Draw both accepted and rejected versions of each pair. Contrasts
# cover corrections, alternatives, and explicit uncertainty about location.
for _ in range(1040):
    pair = rng.sample(sorted(place), 2)
    l, r = [one(place[x]) for x in pair]
    switch = one(
        (
            "X was wrong make it Y|X is a mistake use Y|I want Y, X was wrong|meant Y rather than X|"
            "from X to Y instead|no to X yes Y|no X, instead check Y|not X please use Y|"
            "replace X with Y|X is the wrong one, go with Y|i wrote X but use Y|X oops sorry go with Y|"
            "X hold on use Y|i said X actually i meant Y|Y is correct X isn’t|yes Y no X|"
            "go with Y forget X|switch from X over to Y|scratch X I want Y|Y should be used not X|"
            "i don’t mean X i mean Y|skip X just Y|X actually just Y now|Y instead of the X|"
            "i prefer Y over X|Y forget about X|i changed my mind from X to Y|Y is the one not X|"
            "i want Y instead of X|leave X alone go to Y|drop X and search Y|ignore X just look in Y|"
            "Y is right, X was wrong|X was the earlier answer now Y|Y is fine but no X|"
            "ignore my answer X use Y|X no do Y|no not X pick Y"
        )
    )
    for a, b, final in [(l, r, pair[1]), (r, l, pair[0])]:
        phrase = switch.replace("X", a).replace("Y", b)
        add(phrase, "scope", "none", final, "none", plain=rng.random() < 0.65)
for _ in range(980):
    target = one(place[one("camera|download|documents")])
    add(
        one(
            (
                "not F|anything apart from F|anywhere except F|i didn’t mean F|i no longer want F|"
                "do not search in F|don’t even touch F|please skip F|don’t go to F|avoid F|no looking in F|"
                "definitely not the F folder|not the F directory|stop checking under F|i never said F|"
                "i said no to F|i do not mean F|any other folder but F|i do not want F|not in F|"
                "no i don’t want F|i don’t give permission for F|don’t open the F folder|"
                "do not access F yet|exclude F|no access to F|don’t look there in F|any folder except F|"
                "sorry i didn’t say F|F no, cancel that|F is incorrect|i haven’t approved F|"
                "withhold access to F|i didn’t ask you to look in F"
            )
        ).replace("F", target),
        "cancel",
        plain=rng.random() < 0.45,
    )
for _ in range(1210):
    target = one(place[one("camera|download|documents")])
    add(
        one(
            (
                "what counts as F|is F allowed|do you have access to F|how do i grant access to F|why F|"
                "is F correct|how can i find F|can you tell me what F is|could i say F|"
                "if i said F would you ask me|what if the folder was F|if i chose F what happens|"
                "what kind of files do i keep in F|what permission would you need for F|"
                "say i chose F as an example|is F supported|suppose i said F|"
                "can you use F without asking me first|for instance F|is F an option|"
                "does F work as an answer|why would you need to search F|will F require me to confirm|"
                "for example if i say F|how would it work with F|would you ask permission if I said F|"
                "what does F mean|what about permission on F|is F an actual location|what if I typed F|"
                "how do i set the default to F|can i change my F directory|i wonder if F is the right one|"
                "does the name need to be F|can you access F without my consent|does F work|"
                "how do i get into F"
            )
        ).replace("F", target),
        "question",
        plain=rng.random() < 0.3,
    )
for _ in range(670):
    pair = rng.sample(sorted(place), 2)
    l, r = [one(place[x]) for x in pair]
    add(
        one(
            (
                "X or Y|i'm not sure X or Y|maybe X or Y|both X and Y|not X and not Y|could it be X or Y|"
                "i don't know if it is X or Y|X vs Y which one|either X or Y|check X and Y|both X plus Y|"
                "all of X and Y|i said X or was it Y|can i use X or Y|which would you use X or Y|"
                "Y or X i don’t know|neither X nor Y|anything outside X and Y|try both X and Y|"
                "i haven't decided between X and Y|i want both X and Y|please search X and Y|"
                "i can't remember if i used X or Y|show the photos in X and Y"
            )
        )
        .replace("X", l)
        .replace("Y", r),
        "ambiguous",
        plain=rng.random() < 0.3,
    )
for _ in range(630):
    f = one("camera|download|documents")
    add(
        one(
            (
                "just F|they're in F|right in F|saved to F|it's always F|i picked F|yeah F|ok it's F|"
                "can we do F|the pics are in F|i meant F|can you try F|i think they are in F|"
                "all my pictures are in F|i have them in F|use F|just go with F|please stick with F|"
                "F is fine|F is where I save them|let’s use F|pick F|try the F folder|F works for me|"
                "i would say F|choose F|under F thanks|from F for now|F will do|sure F|F is what i meant"
            )
        ).replace("F", one(place[f])),
        "scope",
        "none",
        f,
        "none",
        plain=rng.random() < 0.4,
    )
for _ in range(1710):
    n = one(
        (
            "photos|pictures|images|pics|photographs|camera shots|photos i took|camera images|"
            "pictures i saved|camera roll photos|images on the phone"
        )
    )
    f = one(place[one("camera|download|documents")])
    subject = one(
        (
            "my cat|my dog|us|my car|my kids|love hearts|our house|a face|a blue sign|an airplane|"
            "people|the beach|a bus|the city|an animal|a sunrise|a road|my friends|my wife|flowers|"
            "my son|buildings|the sea|children|some trees|a car|me|the skyline|food|a mountain|"
            "a mountain view|blue skies|her|a logo|dogs|bird pictures|plants|animals|the lake|"
            "my parents|your family"
        )
    )
    a = one(
        (
            "how many|find|show all|count the|list|show me the|how big are the|do any|display|identify|"
            "how much space do|check my|give me a list of|show a tally of|how many of the|look through|"
            "pick out|which of the|what are the names of|locate|choose the best|what"
        )
    )
    q = one(
        (
            "N of X in F|N in F with X|N in F that contain X|N featuring X|N showing X in F|"
            "N from F that show X|N from F with X in them|N in F where you see X|N that are of X|"
            "N in F with pictures of X|N of X from yesterday|N with X on them|N from F that feature X|"
            "N in F of X|N that show X in F|N with X in F|N from yesterday with X|N about X in F|N of X|"
            "N in F taken in X|N of X on my phone|N where X is visible|N with X in the background from F"
        )
    )
    q = q.replace("N", n).replace("X", subject).replace("F", f)
    add(a + " " + q, "visual")
for _ in range(490):
    add(
        one(
            "find|count|list|show|pick|check|show me|total the size of|give me the names of|how many of my|how many|which"
        )
        + " "
        + one("pictures|photos|images|pics|snaps")
        + " "
        + one("from my|from the|of my|of the|taken at the|taken during my|taken near|taken in|geotagged in")
        + " "
        + one(
            (
                "hike|walk|zoo|beach|travel|holiday|family trip|class|school|summer trip|graduation|London|"
                "Korea|garden|ski trip|wedding|picnic|office|city|weekend trip|hotel|house|party|Singapore|"
                "Tokyo|conference|coast"
            )
        )
        + " "
        + one("in|under|from")
        + " "
        + one(place[one("download|camera|documents")]),
        "visual",
    )
for _ in range(420):
    add(
        one(
            (
                "pick my best|identify the blurry|find the darkest|which is the best|"
                "where are the most beautiful|choose the nicest|select my best|recognize the people in my|"
                "sort my favourite|choose my prettiest|identify duplicate|show all black and white|"
                "find the highest quality|which are my favourite|find my family|display the red|"
                "find the beach|give me the sunset|count food|show my vacation|find the portrait|"
                "identify the landscape"
            )
        )
        + " "
        + one("images|photos|pictures|shots|camera images")
        + " "
        + one("in|under|from")
        + " "
        + one(place[one("download|camera|documents")]),
        "visual",
    )
for _ in range(360):
    f, w = choose_folder()
    mode = one("list|stats")
    period = one(
        (
            "from the previous week|from last week|from the week before|last summer|in the last month|"
            "from previous months|for the previous month|from last weekend|from 2025|from this month|"
            "during the last year|from last January|last Wednesday|from the other week|two weeks ago"
        )
    )
    add(
        one(modes[mode])
        + " "
        + one("images|pics|photos|snaps|pictures")
        + " "
        + (w + " " if w else "")
        + period,
        "photo",
        mode,
        f,
        "unclear",
    )
for _ in range(430):
    f, w = choose_folder()
    mode = one("list|stats")
    add(
        one(modes[mode])
        + " "
        + one("images|pics|photos|snaps|pictures")
        + " "
        + (w + " " if w else "")
        + one(
            (
                "over the last week|in the past week|for a week|from the last week|over the past week|"
                "within the last week|from the past week|over a week|in the last week|for the past week"
            )
        ),
        "photo",
        mode,
        f,
        "seven",
    )
for _ in range(335):
    add(
        one(
            (
                "does this model understand images|can i use vision|is there vision support|"
                "how do i input photos|why is this a text only connection|does it accept image input|"
                "where can i add a picture|can you look at an image|does this model process photos|"
                "what about using an image|what kind of image input is supported|"
                "how can i get you to see a photo|can you make use of the vision model|"
                "can you use your vision|does this session allow images|can i supply an image|"
                "do you take images|what do you do with pictures|will you accept image attachments|"
                "can you process images here|how do i upload an image to you|"
                "explain what you can do with vision|are you able to see photos|which pictures can i upload|"
                "is your input text only|could i get you to look at my photos|can you see my screen|"
                "how do we attach an image here|does this chatbot accept images|how can i show you a photo"
            )
        ),
        "question",
    )
for _ in range(305):
    add(
        one("give me|list|summarize|show me|check|what are|a rundown on|i need to see")
        + " "
        + one(
            (
                "my device|my phone|my android phone|android|my system|the handset|the phone|"
                "the entire device|the device|my current phone|my mobile|my hardware"
            )
        )
        + " "
        + one("stats|statistics|information|status|info|summary|readings|details|metrics|specs"),
        "other",
    )

# Preserve the legacy phone router on its own positive checks. Only use the
# old training sources. The old test and challenge questions remain separate.
old = Path(__file__).resolve().parents[1] / "phone-checks"
for name in ["train.json", "extra.json"]:
    for label, entries in json.loads((old / name).read_bytes()).items():
        if label == "none":
            continue
        for q in entries:
            add(q, "other", plain=True)
            for _ in range(3):
                add(q, "other")
for label, nouns in json.loads((old / "variants.json").read_bytes()).items():
    for noun in nouns:
        for verb in [
            "my",
            "report",
            "whats the",
            "get me the",
            "can i see the",
            "i want to know the",
            "need the",
            "is there a way to check",
            "tell me the",
            "quickly check my",
            "what have we got for",
            "let me know my",
            "how is the",
            "what is my current",
            "how about",
        ]:
            add(
                verb
                + " "
                + noun
                + " "
                + one(
                    (
                        "|on the handset|on this system|on this android|here|for this device|on the phone|"
                        "at the moment|right now|in this phone"
                    )
                ),
                "other",
            )
for _ in range(410):
    add(
        one(
            (
                "how much|how full|what's my|how is the|read the|what is my|tell me my|what is left on my|"
                "check on my|how much more|how much longer|show|how much juice on my|hey how about the|"
                "report the"
            )
        )
        + " "
        + one(
            (
                "batt|batery|batterry|battery|batt %|batt percent|battery level|power|charge|"
                "charge remaining|battery percentage|cell|batt level|battery %|remaining capacity|"
                "battery stats"
            )
        )
        + " "
        + one("|left|now|at the moment|on this phone|for me|does my phone have|today|rn"),
        "other",
    )
for _ in range(550):
    add(
        one(
            (
                "number of|last|details about the|sizes and dates for my|list my|show the latest|"
                "size of the newest|how many|what is the timestamp on the latest|stats for my|"
                "summarize recent|check the last 3|when did i take the most recent|filename of last|"
                "total bytes for|find the newest|whats the total number and size of my|"
                "tell me the stats on the last few|my recent|give me the date and size of my"
            )
        )
        + " "
        + one(
            (
                "screenshots|screen shots|screen caps|screen captures|screenshot|screenshot files|"
                "screen capture|screenshots from today|screenshots i took|screengrabs|recent screenshots|"
                "screenshot images|screeshots|screenshoots|screenshot metadata|saved screenshots|"
                "screenshots on my phone"
            )
        ),
        "other",
    )
for _ in range(420):
    add(
        one(
            "how many|how much|whats the|show me the|list|what do i have for|i want to see the|tell me|give me"
        )
        + " "
        + one(
            (
                "files|videos|applications|apk files|audio tracks|movies|programs|packages|apks|apps|"
                "folders|pdfs|spreadsheets|documents|notes|storage left|file types|downloads"
            )
        )
        + " "
        + one(
            (
                "on my phone|in the snapshot|have i downloaded|on the device|installed|from Downloads|"
                "in Documents|from the last report|on this handset|in my workspace|total count|"
                "on my SD card|right now|used|in camera|by size|at last check"
            )
        ),
        "other",
    )
for _ in range(380):
    add(
        one(
            (
                "what is|how is|tell me|report|whats up with|can you get|any idea about|how much of|quick|"
                "give me|how about|show me"
            )
        )
        + " "
        + one(
            (
                "the RAM|the memory|app memory|available memory|free RAM|RAM situation|current ram|"
                "memory situation|RAM usage|RAM left|amount of RAM available|system storage|"
                "memory available to apps|working memory|storage used"
            )
        )
        + " "
        + one(
            (
                "for apps|figures|right now|currently|for a new app|left|reading|for my apps|available|"
                "used and available|in gigabytes|from the phone|only"
            )
        ),
        "other",
    )
for _ in range(440):
    add(
        one(
            (
                "what day is it|what is todays date|what time is it right now|"
                "please open my newest document|send the file to my PC|share an image with another person|"
                "transfer a photo|how to transfer files|find out the date|how do I create an album|"
                "how do I install an app|how can i copy files to a desktop|explain how to free space|"
                "can you make an image for me|how many pictures will my phone hold|"
                "how many more photos can fit|can you draw me a picture|how do I copy pictures|"
                "organise photos|how do i search the web|download my photos from the cloud|"
                "tell me something about phones|i have a question about dates|help me to write a letter|"
                "help me make an image|do you know what time it is|can you generate images|"
                "can you take a photo|would you send me a copy of a file|can you write a program|"
                "how does memory work|what is this number|can you help me with my homework|"
                "what is the operating system here|how do i upload a pdf|show android information|"
                "how many more pictures can i take with my free space|my phone is acting funny|"
                "what is the latest android release|explain the different image formats|"
                "check the news headlines|how do i make the text bigger|what is a pixel|what does SDK mean|"
                "show me my chipset|explain how to access the internet|which snapdragon chip am i using|"
                "what mobile cpu am i running|check my system on chip|can i see the current system version|"
                "what does my phone call itself|what is my hardware name|is this the pro model|"
                "what is the current charge status|how much battery have i got|"
                "give me my battery and nothing else|check storage that is all i need|"
                "check just storage this time|how many packages in the snapshot|"
                "how many apps did we see in the last scan|are my screenshots taking much space|"
                "how was this screenshot taken|how many pictures can i store on the phone|"
                "how do i set up the program|how do I get a file out of the project"
            )
        ),
        "other",
    )
for _ in range(550):
    add(
        one("save|move|send|export|delete|rename|cut and paste|back up|email|share|hide|upload|copy")
        + " "
        + one(
            (
                "all of my photos|the newest picture|pictures|camera images|photos|recent images|"
                "my photos from yesterday|the pictures i took recently"
            )
        )
        + " "
        + one("to|from|into|under|in")
        + " "
        + one(place[one("download|documents|camera")]),
        "other",
    )
for _ in range(415):
    f = one("camera|download|documents")
    p = one("today|yesterday|days|recent|all|top")
    w = one(periods[p]).replace("#", quantity())
    thing = one("photos|snaps|pictures|images|photographs|pics")
    where = one(place[f])
    if p in ("today", "yesterday", "recent", "days"):
        desc = one(
            w
            + (
                " T in F|T that were modified W in F|T in F that were modified W|T i took W saved in F|"
                "T in F from W|T in F modified W"
            )
        )
    else:
        desc = "W T in F"
    desc = desc.replace("T", thing).replace("W", w).replace("F", where)
    m = one("list|stats")
    add(
        (
            one("how many|how many of the|give me the count of|stats on|total size of|total bytes of")
            + " "
            + desc
            if m == "stats"
            else one(
                "list|find me|show|what are the|do i have any|is there a list of|give me the names of|show me a list of"
            )
            + " "
            + desc
        ),
        "photo",
        m,
        f,
        p,
    )
for _ in range(420):
    f = one("camera|download|documents")
    w = one(place[f])
    p = one("today|yesterday")
    add(
        one("how many of|number of|total size of|how many|stats about|show stats on")
        + " "
        + p
        + one("'s|’s")
        + " "
        + one("pictures|images|snaps|photos|pics")
        + " "
        + one("are in|were added to|are saved in|in|were saved in|did i put in|have i got in|are under")
        + " "
        + w,
        "photo",
        "stats",
        f,
        p,
    )
for _ in range(310):
    f = one("camera|download|documents")
    add(
        one(
            (
                "show|which is|tell me the name of|what is|give details for|when was|show the size of|list|"
                "display the name of|what is the size of|what is the name of"
            )
        )
        + " "
        + one("my newest|my latest|the last|the newest|the most recent|the latest")
        + " "
        + one("photo|snap|picture|image|shot|photograph")
        + " "
        + one("in|under|saved in|from")
        + " "
        + one(place[f]),
        "photo",
        "list",
        f,
        "one",
    )

if __name__ == "__main__":
    excluded = set(Path(sys.argv[1]).read_text().splitlines()) if len(sys.argv) > 1 else set()
    tuples = [[q, *y] for q, y in rows.items() if digest(q) not in excluded]
    print(len(tuples), str(Counter(t[1] for t in tuples)), file=sys.stderr)
    json.dump(tuples, sys.stdout, ensure_ascii=False)
