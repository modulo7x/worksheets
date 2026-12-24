from itertools import product

from core import Module, page, pick_problems

LOW, HIGH = 0, 10  # range of both factors
POOL = list(product(range(LOW, HIGH + 1), repeat=2))  # every ordered pair of factors
MAX_PROBLEMS = len(POOL)  # 121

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


class BasicMultiplication(Module):
    title = "Basic Multiplication"
    order = 30
    description = "Vertical multiplication problems with factors from 0 to 10, up to 121 per page."
    options = [("count", "int")]
    defaults = {"count": MAX_PROBLEMS}
    labels = {"count": f"Number of problems (1-{MAX_PROBLEMS})"}

    def emit(self, options):
        v = self.parse(options)
        count = v["count"]
        if not 1 <= count <= MAX_PROBLEMS:
            raise ValueError(f"Number of problems must be between 1 and {MAX_PROBLEMS}.")

        probs = pick_problems(POOL, count)

        cols, font, gap = next(t[1:] for t in TIERS if count <= t[0])

        cells = "".join(
            f'<div class="cell"><div class="problem">'
            f'<div>{a}</div>'
            f'<div class="row"><span>&times;</span><span>{b}</span></div>'
            f'<div class="ans">&nbsp;</div>'
            f'</div></div>'
            for a, b in probs
        )
        body = (
            '<h1>Multiplication</h1>'
            f'<div class="grid" style="grid-template-columns:repeat({cols},1fr);'
            f'gap:{gap} 0.5rem;--fs:{font}">{cells}</div>'
        )
        return page("Multiplication worksheet", body, css=CSS)
