"""Learn speech acts around a prior check. This model cannot cause a read."""

import hashlib, json, random, sys
from pathlib import Path
from unicodedata import normalize
from collections import Counter

rng = random.Random(81293)


def take(s):
    return rng.choice(s.split("|"))


def key(q):
    return hashlib.sha256(
        "".join(c for c in normalize("NFKC", q).casefold() if c.isalnum()).encode()
    ).hexdigest()


def generate(base):
    rows = {}

    def add(text, k, plain=False):
        q = text.lower()
        if not plain:
            if rng.random() < 0.12:
                seq = [i for i, x in enumerate(q[:-1]) if x.isalpha() and q[i + 1].isalpha()]
                if seq:
                    i = rng.choice(seq)
                    q = q[:i] + q[i + 1] + q[i] + q[i + 2 :]
            a = take("|||||ok|hey|well|oh|what|hello|um|alright|actually|sorry|please|so|ok then|hi")
            b = take("|||||please|here|right now|thanks|now|again|for me|then|this time|though|already")
            q = " ".join((a + " " + q + " " + b).split()) + take("||||?|.|??")
        rows.setdefault(key(q), (q, k))

    for q, k, *_ in rng.sample(base, len(base)):
        if k == "cancel":
            add(q, "withdraw", True)
        elif (
            k in ("photo", "other", "scope", "question", "help", "attribution", "visual", "next", "retry")
            and rng.random() < 0.10
        ):
            add(q, "other", True)
    for _ in range(3800):
        noun = take(
            (
                "task|operation|request|search|job|scan|review|lookup|command|check|tool call|audit|"
                "inspection|process|action|phone check|folder search|storage check|screenshot review|"
                "photo search|last task|previous request|last search|last command|first part|second part|"
                "next step"
            )
        )
        act = take(
            "stop|finish|pause|cancel|end|quit|abort|give up|break off|hang|freeze|fail|stall|time out"
        )
        past = take(
            (
                "stopped|paused|finished|ended|been cancelled|been aborted|failed|timed out|stalled|halted|"
                "frozen|closed|quit|been interrupted"
            )
        )
        job = take(
            f"the {noun}|your {noun}|our {noun}|that {noun}|my {noun}|this {noun}|that|it|everything|this"
        )
        when = take(
            (
                "here|there|in the middle|part way through|again|halfway|all of a sudden|so quickly|"
                "like that|so early|before the end|just now|after one step|once more|at that point||"
            )
        )
        status = take(
            (
                f"did you {act} {when}|why did you {act} {when}|have you {past} {when}|"
                f"are you done with {job}|why did {job} {act} {when}|has {job} {past}|did {job} {act}|"
                f"why has {job} {past}|are you still working on {job}|how come you {past} {when}|"
                f"you {past} {when}, why|why are you stopping {when}|why is {job} {past}|"
                f"what caused {job} to {act}|i thought you {past}. why|you just {past} {when}|"
                f"did you {act} {job}|you seem to have {past}|what made you {act} {when}|"
                f"you are no longer running {job} are you|have we {past} {when}|"
                f"why are we not continuing {job}|what prevented you from continuing {job}|"
                f"is {job} finished or still running|is {job} complete|how did {job} go|is {job} done|"
                f"what happened to {job}|why didn’t you keep going with {job}|was {job} cancelled|"
                f"what was the reason for stopping {job}|why did u {act} {when}"
            )
        )
        add(status, "progress")
        v = take("stop|end|pause|abort|drop|cancel|forget|suspend|quit|skip|halt|call off|discontinue")
        add(
            take(
                (
                    f"{v} {job}|please {v} {job}|i want you to {v} {job}|you can {v} {job}|could we {v} {job}|"
                    f"can you {v} {job}|would you {v} {job}|go ahead and {v} {job}|i need to {v} {job}|"
                    f"can you just {v} {when}|let us {v} {when}|let’s {v} {job}|could you {v} {when}|"
                    f"i need you to {v} {when}|leave {job} alone|hold off on {job}|no more of {job}|"
                    f"don’t proceed with {job}|do not continue {job}|never mind {job}|do not do {job}|"
                    f"we are done with {job}|that is enough of {job}|we can stop {when}|"
                    f"please do nothing else with {job}|i have decided not to continue {job}|"
                    f"on second thought {v} {job}"
                )
            ),
            "withdraw",
        )
    for _ in range(1600):
        target = take("we|you|u|the assistant")
        item = take("search|job|review|process|tool|read|operation|check|the last task|the device check")
        add(
            take(
                (
                    f"how far have {target} got|where are {target} up to|what did {target} do|"
                    f"what did {target} get done|what has happened so far|are {target} through|"
                    f"what is the current status of the {item}|how is the {item} going|progress on the {item}|"
                    f"how much is still pending for the {item}|where did {target} leave off|"
                    f"did {target} use a tool|which tools did {target} use|"
                    f"why is there no approval for the {item}|why was no confirmation needed|"
                    f"how come {target} did not ask for approval|have {target} completed the {item}|"
                    f"what did {target} complete before stopping|what is left of the {item}|"
                    f"was anything executed|are {target} still doing the {item}|what have {target} done so far|"
                    f"did the {item} actually happen|how did the {item} end up|"
                    f'why do i have to approve the {item}|when did {target} {take("stop|cancel|pause|quit")}|'
                    f"why is the {item} not complete|did the {item} run or not|"
                    f"is the {item} complete or was it cancelled"
                )
            ),
            "progress",
        )
        thing = take(
            (
                "charging|my phone|the app|the camera|android|the browser|my keyboard|my wifi|the video|"
                "bluetooth|the audio|my downloads|the battery|the screen|my music|the charger|"
                "the phone display|my network|my computer|my tablet|the signal|the mobile data"
            )
        )
        add(
            take(
                (
                    f"why did {thing} stop|why has {thing} stopped|how do i stop {thing}|how do you stop {thing}|"
                    f"why is {thing} pausing|what happens if i cancel {thing}|"
                    f"what caused {thing} to stop working|why does {thing} keep stopping|"
                    f"what should i do if {thing} stops|could {thing} be stopped|how do i cancel {thing}|"
                    f"how can i fix {thing} if it freezes|do not stop keep checking|"
                    f"you stopped. keep going with the {item}|don’t stop the {item}|"
                    f"i want to know how to stop the {item}"
                )
            ),
            "other",
        )
    return rows


if __name__ == "__main__":
    rows = generate(json.loads(Path(sys.argv[1]).read_bytes()))
    omit = set(Path(sys.argv[2]).read_text().splitlines())
    result = [r for k, r in rows.items() if k not in omit]
    if len(sys.argv) == 4:
        Path(sys.argv[3]).write_text("".join(x + "\n" for x in sorted(omit & rows.keys())))
    print(len(result), Counter(y for _, y in result), file=sys.stderr)
    json.dump(result, sys.stdout, ensure_ascii=False)
