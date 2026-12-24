"""Word problems for the four basic operations, written by an LLM.

The code chooses each problem's operation and numbers (so the math is always
right) and asks an OpenAI-compatible server only to wrap them in a short story.
Server address, model and API key are set in config.py.
"""
import json
import random
import re
from html import escape

from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

import config
from core import Module, page, prompt_page

OPERATIONS = ["addition", "subtraction", "multiplication", "division"]
SYMBOLS = {
    "addition": "+",
    "subtraction": "\u2212",
    "multiplication": "\u00d7",
    "division": "\u00f7",
}

# grade -> (largest number for adding/subtracting, largest factor for multiplying/dividing)
GRADE_LIMITS = {1: (20, 5), 2: (100, 5), 3: (1000, 10), 4: (10000, 12), 5: (100000, 20), 6: (1000000, 30)}

MAX_PROBLEMS = 20
MAX_OPERATIONS = 4  # most steps a single problem can require
ATTEMPTS = 3  # tries to get a usable story for each problem before using a plain one


def make_spec(op, grade):
    """Pick numbers for one problem. All answers are positive whole numbers."""
    big, mm = GRADE_LIMITS[grade]
    lo = max(1, big // 10)
    if op == "addition":
        total = random.randint(2 * lo, big)
        a = random.randint(lo, total - lo)
        b = total - a
        how = f"add {a} and {b}"
    elif op == "subtraction":
        a = random.randint(lo + 1, big)
        b = random.randint(1, a - 1)
        how = f"subtract {b} from {a} (start with {a} and take away {b})"
    elif op == "multiplication":
        a, b = random.randint(2, mm), random.randint(2, mm)
        how = f"multiply {a} by {b}"
    else:
        quotient, b = random.randint(2, mm), random.randint(2, mm)
        a = quotient * b
        how = f"divide {a} equally by {b} (the answer is a whole number)"
    return {"numbers": (a, b), "how": how, "expression": f"{a} {SYMBOLS[op]} {b}"}


def make_multi_spec(ops, steps, grade):
    """Pick a chain of `steps` operations, each applied to the previous result.
    Every intermediate result is a positive whole number within the grade's
    limit. Operation types are not repeated until all of `ops` have been used."""
    big, mm = GRADE_LIMITS[grade]
    lo = max(1, big // 10)
    for _ in range(5000):
        kinds = []
        while len(kinds) < steps:
            kinds += random.sample(ops, len(ops))
        kinds = kinds[:steps]
        random.shuffle(kinds)

        if "division" in kinds:  # start with something that can be divided
            x = random.randint(2, mm)
            for _ in range(kinds.count("division")):
                x *= random.randint(2, mm)
        elif kinds[0] == "multiplication":
            x = random.randint(2, mm)
        else:
            x = random.randint(max(2, lo), big // 2)
        if x > big:
            continue

        numbers, expression = [x], str(x)
        how = [f"start with {x}"]
        previous = None
        for op in kinds:
            if op == "addition":
                room = big - x
                if room < 1:
                    break
                b = random.randint(min(lo, room), room)
                x, step = x + b, f"add {b}"
            elif op == "subtraction":
                if x < 2:
                    break
                b = random.randint(lo if lo <= x // 2 else 1, x - 1)
                x, step = x - b, f"subtract {b}"
            elif op == "multiplication":
                factors = [f for f in range(2, mm + 1) if x * f <= big]
                if not factors:
                    break
                b = random.choice(factors)
                x, step = x * b, f"multiply by {b}"
            else:
                divisors = [d for d in range(2, mm + 1) if x % d == 0 and x > d]
                if not divisors:
                    break
                b = random.choice(divisors)
                x, step = x // b, f"divide equally by {b}"
            if (previous in ("addition", "subtraction")
                    and op in ("multiplication", "division")):
                expression = f"({expression})"
            expression += f" {SYMBOLS[op]} {b}"
            numbers.append(b)
            how.append(step)
            previous = op
        else:
            return {"numbers": tuple(numbers), "how": ", then ".join(how),
                    "expression": expression}
    raise ValueError(
        f"Could not make a grade {grade} problem with {steps} operations of the "
        "chosen types. Use fewer operations, more types or a higher grade."
    )


def build_messages(batch, grade, theme):
    """The chat messages asking for one story per spec in `batch`."""
    steps = len(batch[0]["numbers"]) - 1
    if steps == 1:
        length = "1-3"
        task = ("Each item below gives the operation and the numbers it must use. Write a short "
                "story problem (1-3 sentences) that a student solves by doing exactly that "
                "operation with exactly those numbers.")
        extra = ""
    else:
        length = f"2-{steps + 2}"
        task = (f"Each item below gives {steps} operations, in order, and the numbers they must "
                f"use. Write a short story problem ({length} sentences) that a student solves "
                "by doing exactly those operations, in that order, with exactly those numbers. "
                "Each operation after the first applies to the result of the one before.")
        extra = ("\n- Ask only for the final result, and never state an intermediate result."
                 "\n- Use each listed number exactly as many times as it is listed.")
    lines = "\n".join(f"{i}. {s['how']}" for i, s in enumerate(batch, 1))
    theme_line = f"\n- Set the problems in this world: {theme}." if theme else ""
    prompt = (
        f"Write {len(batch)} different word problems for grade {grade} students. "
        f"{task}\n\n"
        "Rules:\n"
        "- Write every given number as digits, and use no other numerals anywhere.\n"
        "- Do not give the answer, and do not name the operation.\n"
        "- Finish with a clear question.\n"
        "- Vary the names, settings and objects. Keep it friendly and suitable for school."
        f"{extra}{theme_line}\n\n"
        f"Items:\n{lines}\n\n"
        'Reply with JSON only, in this form: {"problems": [{"id": 1, "text": "..."}, ...]}'
    )
    return [
        {"role": "system", "content": "You write short arithmetic word problems for school students."},
        {"role": "user", "content": prompt},
    ]


def ask_llm(batch, grade, theme):
    """Ask the server for one story per spec in `batch`. Returns {position: text}
    (positions start at 1); missing or malformed entries are simply absent."""
    client = OpenAI(
        base_url=config.LLM_BASE_URL,
        api_key=config.LLM_API_KEY,
        timeout=config.LLM_TIMEOUT,
        max_retries=0,
    )
    try:
        response = client.chat.completions.create(
            model=config.LLM_MODEL,
            messages=build_messages(batch, grade, theme),
            temperature=0.9,
            response_format={"type": "json_object"},
        )
    except APITimeoutError:
        raise ValueError(
            f"The LLM server at {config.LLM_BASE_URL} took longer than "
            f"{config.LLM_TIMEOUT:g} seconds to answer."
        ) from None
    except APIConnectionError:
        raise ValueError(
            f"Could not connect to the LLM server at {config.LLM_BASE_URL}. Is it running? "
            "The address can be changed in config.py or with the WORKSHEETS_LLM_URL "
            "environment variable."
        ) from None
    except APIStatusError as exc:
        raise ValueError(
            f"The LLM server returned an error ({exc.status_code}): {exc.message} "
            f"Check that the model \"{config.LLM_MODEL}\" is installed (for Ollama, run "
            "'ollama list'), or change LLM_MODEL in config.py."
        ) from None
    return parse_texts(response.choices[0].message.content or "")


def parse_texts(raw):
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    try:
        data = json.loads(raw)
        items = data["problems"] if isinstance(data, dict) else data
        return {
            int(item["id"]): str(item["text"]).strip()
            for item in items
            if isinstance(item, dict) and "id" in item and "text" in item
        }
    except (ValueError, KeyError, TypeError):
        return {}


def uses_exactly(text, numbers):
    """True if the text contains the given numbers and no other numerals."""
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)  # 1,250 -> 1250
    return sorted(re.findall(r"\d+", text)) == sorted(str(n) for n in numbers)


def plain_problem(spec):
    return f"Solve: {spec['expression']}"


def write_problems(specs, grade, theme):
    texts = {}
    pending = list(range(len(specs)))
    for _ in range(ATTEMPTS):
        if not pending:
            break
        got = ask_llm([specs[i] for i in pending], grade, theme)
        still_pending = []
        for position, i in enumerate(pending, 1):
            text = got.get(position)
            if text and uses_exactly(text, specs[i]["numbers"]):
                texts[i] = text
            else:
                still_pending.append(i)
        pending = still_pending
    for i in pending:  # the model never produced a usable story for these
        texts[i] = plain_problem(specs[i])
    return [texts[i] for i in range(len(specs))]


CSS = """
h1 { text-align: center; margin: 0 0 1.2rem; }
.grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 1.2rem 1.6rem; }
.item { display: flex; gap: .4rem; break-inside: avoid; font: 1rem/1.4 Georgia, serif; }
.num { font-weight: bold; min-width: 1.6rem; }
.answer { margin-top: .35in; font-family: Arial, sans-serif; white-space: nowrap; }
.blank { display: inline-block; width: 1.6in; height: 1.2em; vertical-align: bottom;
         border-bottom: 1.5px solid #000; }
"""


class WordProblems(Module):
    title = "Word Problems"
    description = (
        "Short story problems for addition, subtraction, multiplication and division, "
        "written by an LLM (needs an OpenAI-compatible server such as Ollama; see config.py)."
    )
    options = [
        ("count", "int"),
        ("grade", "int"),
        ("operations", "int"),
        ("addition", "bool"),
        ("subtraction", "bool"),
        ("multiplication", "bool"),
        ("division", "bool"),
        ("theme", "str"),
        ("show_prompt", "bool"),
    ]
    defaults = {"count": 10, "grade": 2, "operations": 1, "theme": ""}
    labels = {
        "count": f"Number of problems (1-{MAX_PROBLEMS})",
        "grade": "Grade level (1-6)",
        "operations": f"Operations needed to solve each problem (1-{MAX_OPERATIONS})",
        "addition": "Include addition (none checked = all four operations)",
        "subtraction": "Include subtraction",
        "multiplication": "Include multiplication",
        "division": "Include division",
        "theme": "Theme (optional, e.g. dinosaurs or soccer)",
        "show_prompt": "Show the LLM prompt instead of calling the LLM",
    }

    def emit(self, options):
        v = self.parse(options)
        count, grade = v["count"], v["grade"]
        if not 1 <= count <= MAX_PROBLEMS:
            raise ValueError(f"Number of problems must be between 1 and {MAX_PROBLEMS}.")
        if grade not in GRADE_LIMITS:
            raise ValueError("Grade level must be between 1 and 6.")
        steps = v["operations"]
        if not 1 <= steps <= MAX_OPERATIONS:
            raise ValueError(f"Operations per problem must be between 1 and {MAX_OPERATIONS}.")
        theme = " ".join(v["theme"].split())[:60]

        ops = [op for op in OPERATIONS if v[op]] or OPERATIONS
        if steps == 1:
            kinds = [ops[i % len(ops)] for i in range(count)]  # an even mix, shuffled
            random.shuffle(kinds)
            specs = [make_spec(op, grade) for op in kinds]
        else:
            specs = [make_multi_spec(ops, steps, grade) for _ in range(count)]

        if v["show_prompt"]:
            return prompt_page(
                build_messages(specs, grade, theme),
                [("Model", config.LLM_MODEL), ("Server", config.LLM_BASE_URL)],
            )

        texts = write_problems(specs, grade, theme)

        cells = "".join(
            f'<div class="item"><span class="num">{i}.</span><div>'
            f'<div class="text">{escape(text)}</div>'
            '<div class="answer">Answer: <span class="blank"></span></div>'
            '</div></div>'
            for i, text in enumerate(texts, 1)
        )
        body = f'<h1>Word Problems</h1><div class="grid">{cells}</div>'
        return page("Word problems worksheet", body, css=CSS)
