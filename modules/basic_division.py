import random

from core import Module, page

LOW, HIGH = 0, 10  # range of both the divisor and the quotient
MAX_PROBLEMS = 121  # most problems on one page (needs "allow repeats" to reach)

# Every (dividend, divisor) pair with no remainder. A divisor of 0 is
# impossible (division by zero), so divisors run 1-10; quotients run 0-10.
# The dividend is divisor x quotient, so it ranges from 0 to 100.
POOL = [(d * q, d) for d in range(max(LOW, 1), HIGH + 1) for q in range(LOW, HIGH + 1)]

# Layout tiers so everything fits on one page:
# (max problems, columns, font size, vertical gap between rows)
TIERS = [
    (20, 4, "1.7rem", "3rem"),
    (48, 6, "1.2rem", "2rem"),
    (80, 8, "1rem", "1.4rem"),
    (MAX_PROBLEMS, 11, "0.9rem", "1.5rem"),
]

CSS = """
h1 { text-align: center; margin: 0 0 1.2rem; }
.grid { display: grid; break-inside: avoid; }
.cell { display: flex; justify-content: center; }
.problem { display: flex; align-items: flex-end; font-family: "Courier New", monospace;
           font-size: var(--fs); line-height: 1.3; white-space: nowrap; }
.b { width: 2ch; text-align: right; padding-right: .4ch; }
.br { display: flex; flex-direction: column; }
.q { min-height: 1.3em; }
.a { width: 3ch; text-align: right; padding-left: .4ch;
     border-top: 2px solid #000; border-left: 2px solid #000;
     border-top-left-radius: .4em; }
"""


class BasicDivision(Module):
    title = "Basic Division"
    description = "Long-division style problems with no remainder, where the divisor and answer are each at most 10, up to 121 per page."
    options = [
        ("count", "int"),
        ("allow_repeats", "bool"),
    ]
    defaults = {"count": 20, "allow_repeats": False}
    labels = {
        "count": f"Number of problems (1-{MAX_PROBLEMS})",
        "allow_repeats": "Allow repeated problems",
    }

    def emit(self, options):
        v = self.parse(options)
        count = v["count"]
        if not 1 <= count <= MAX_PROBLEMS:
            raise ValueError(f"Number of problems must be between 1 and {MAX_PROBLEMS}.")

        if v["allow_repeats"]:
            probs = random.choices(POOL, k=count)
        elif count > len(POOL):
            raise ValueError(
                f"There are only {len(POOL)} different problems. "
                "Allow repeated problems to make more."
            )
        else:
            probs = random.sample(POOL, count)

        cols, font, gap = next(t[1:] for t in TIERS if count <= t[0])

        # Bracket style: divisor to the left, dividend under the bracket,
        # empty space above the bracket for the answer.
        cells = "".join(
            f'<div class="cell"><div class="problem">'
            f'<span class="b">{divisor}</span>'
            f'<span class="br"><span class="q">&nbsp;</span>'
            f'<span class="a">{dividend}</span></span>'
            f'</div></div>'
            for dividend, divisor in probs
        )
        body = (
            '<h1>Division</h1>'
            f'<div class="grid" style="grid-template-columns:repeat({cols},1fr);'
            f'gap:{gap} 0.5rem;--fs:{font}">{cells}</div>'
        )
        return page("Division worksheet", body, css=CSS)
