import random

from core import Module, page
from modules.basic_clock import clock_svg  # shared clock-face drawing

COUNT = 10  # problems per page (two clocks each)
STEP = 5    # all times and elapsed amounts are multiples of 5 minutes
HALF_DAY = 12 * 60


def clock_time(t):
    """Minutes after 12:00 -> (hour 1-12, minute) as shown on a clock."""
    return (t // 60 or 12, t % 60)


def make_problems():
    """COUNT distinct (start, end) pairs, in minutes after 12:00. Elapsed time
    is at least 5 minutes and always under 12 hours."""
    seen = set()
    while len(seen) < COUNT:
        start = random.randrange(0, HALF_DAY, STEP)
        elapsed = random.randrange(STEP, HALF_DAY, STEP)
        seen.add((start, (start + elapsed) % HALF_DAY))
    problems = list(seen)
    random.shuffle(problems)
    return problems


CSS = """
h1 { text-align: center; margin: 0 0 1.2rem; }
.grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 1rem .6rem;
        break-inside: avoid; }
.cell { display: flex; flex-direction: column; align-items: center; gap: .3rem; }
.clocks { display: flex; align-items: center; gap: .3in; }
.clocks svg { width: 1.2in; height: 1.2in; }
.arrow { font: 1.6rem Arial, sans-serif; }
.answer { font: .95rem Arial, sans-serif; white-space: nowrap; }
.blank { display: inline-block; width: .35in; height: 1.2em; vertical-align: bottom;
         border-bottom: 1.5px solid #000; }
"""


class TimeRange(Module):
    title = "Time Range"
    description = "Ten problems, each with a start clock and an end clock; students work out how much time passed (under 12 hours)."
    options = []

    def emit(self, options):
        cells = "".join(
            '<div class="cell"><div class="clocks">'
            f'{clock_svg(*clock_time(start))}<span class="arrow">&rarr;</span>'
            f'{clock_svg(*clock_time(end))}</div>'
            '<div class="answer">Elapsed time: <span class="blank"></span> hours '
            '<span class="blank"></span> minutes</div></div>'
            for start, end in make_problems()
        )
        body = f'<h1>How much time passed?</h1><div class="grid">{cells}</div>'
        return page("Time range worksheet", body, css=CSS)
