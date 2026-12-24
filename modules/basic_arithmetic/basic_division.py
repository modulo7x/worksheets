from core import Module, page, pick_problems

LOW, HIGH = 0, 10  # range of both the divisor and the quotient
MAX_PROBLEMS = 121  # most problems that fit on one page (the 110 distinct ones plus a few repeats)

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
.problem { font-size: var(--fs); line-height: 1.3; white-space: nowrap; }
.q { min-height: 1.3em; }  /* empty space above the bracket for the answer */
"""


def tex(divisor, dividend):
    """TeX for one long-division problem, e.g. 8 )56 (MathJax's enclose extension)."""
    return r"\(" + str(divisor) + r"\enclose{longdiv}{" + str(dividend) + r"}\)"


class BasicDivision(Module):
    title = "Basic Division"
    order = 40
    description = "Long-division style problems with no remainder, where the divisor and answer are each at most 10, up to 121 per page."
    options = [("count", "int")]
    defaults = {"count": len(POOL)}  # every distinct problem: 110
    labels = {"count": f"Number of problems (1-{MAX_PROBLEMS})"}

    def emit(self, options):
        v = self.parse(options)
        count = v["count"]
        if not 1 <= count <= MAX_PROBLEMS:
            raise ValueError(f"Number of problems must be between 1 and {MAX_PROBLEMS}.")

        probs = pick_problems(POOL, count)

        cols, font, gap = next(t[1:] for t in TIERS if count <= t[0])

        # Each problem: blank space for the answer, then the bracket drawn by
        # MathJax (divisor on the left, dividend under the bracket).
        cells = "".join(
            f'<div class="cell"><div class="problem">'
            f'<div class="q">&nbsp;</div>'
            f'<div>{tex(divisor, dividend)}</div>'
            f'</div></div>'
            for dividend, divisor in probs
        )
        body = (
            '<h1>Division</h1>'
            f'<div class="grid" style="grid-template-columns:repeat({cols},1fr);'
            f'gap:{gap} 0.5rem;--fs:{font}">{cells}</div>'
        )
        return page("Division worksheet", body, css=CSS, math=True)
