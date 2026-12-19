import random
from itertools import product

from core import Module, page

LOW, HIGH = 0, 10  # range of both the subtrahend and the difference
MAX_PROBLEMS = (HIGH - LOW + 1) ** 2  # 121: every (subtrahend, difference) pair

# Layout tiers so everything fits on one page:
# (max problems, columns, font size, vertical gap between rows)
TIERS = [
    (20, 4, "1.7rem", "3rem"),
    (48, 6, "1.1rem", "2rem"),
    (80, 8, "1rem", "1.1rem"),
    (MAX_PROBLEMS, 11, "0.9rem", "1rem"),
]

CSS = """
h1 { text-align: center; margin: 0 0 1.2rem; }
.grid { display: grid; break-inside: avoid; }
.cell { display: flex; justify-content: center; }
.problem { font-family: "Courier New", monospace; font-size: var(--fs);
           line-height: 1.3; text-align: right; width: 4ch; }
.row { display: flex; justify-content: space-between; }
.ans { border-top: 2px solid #000; min-height: 1.3em; }
"""


class BasicSubtraction(Module):
    title = "Basic Subtraction"
    description = "Vertical subtraction problems where the number subtracted and the answer are each 0 to 10, up to 121 per page."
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

        # Each problem is (subtrahend, difference); the minuend is their sum,
        # so it ranges from 0 to 20.
        if v["allow_repeats"]:
            pairs = [(random.randint(LOW, HIGH), random.randint(LOW, HIGH)) for _ in range(count)]
        else:
            pairs = random.sample(list(product(range(LOW, HIGH + 1), repeat=2)), count)

        cols, font, gap = next(t[1:] for t in TIERS if count <= t[0])

        cells = "".join(
            f'<div class="cell"><div class="problem">'
            f'<div>{sub + diff}</div>'
            f'<div class="row"><span>&minus;</span><span>{sub}</span></div>'
            f'<div class="ans">&nbsp;</div>'
            f'</div></div>'
            for sub, diff in pairs
        )
        body = (
            '<h1>Subtraction</h1>'
            f'<div class="grid" style="grid-template-columns:repeat({cols},1fr);'
            f'gap:{gap} 0.5rem;--fs:{font}">{cells}</div>'
        )
        return page("Subtraction worksheet", body, css=CSS)
