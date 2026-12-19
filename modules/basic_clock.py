import math
import random

from core import Module, page

COUNT = 20
MINUTE_STEP = 5  # times fall on the 5-minute marks; set to 1 for any minute

# Every possible time, 1:00 through 12:55 -- sampled without replacement,
# so a worksheet never repeats a time.
TIMES = [(h, m) for h in range(1, 13) for m in range(0, 60, MINUTE_STEP)]


def _face():
    """SVG markup for the clock face (circle, tick marks, numerals)."""
    parts = ['<circle cx="50" cy="50" r="48" fill="none" stroke="#000" stroke-width="2"/>']
    for i in range(60):
        a = math.radians(i * 6)
        major = i % 5 == 0
        r_in, r_out = (42 if major else 45), 47
        parts.append(
            f'<line x1="{50 + r_in * math.sin(a):.2f}" y1="{50 - r_in * math.cos(a):.2f}" '
            f'x2="{50 + r_out * math.sin(a):.2f}" y2="{50 - r_out * math.cos(a):.2f}" '
            f'stroke="#000" stroke-width="{1.6 if major else 0.7}"/>'
        )
    for n in range(1, 13):
        a = math.radians(n * 30)
        parts.append(
            f'<text x="{50 + 34 * math.sin(a):.2f}" y="{50 - 34 * math.cos(a):.2f}" '
            f'dy=".35em" text-anchor="middle" font-family="Arial, sans-serif" '
            f'font-size="10" fill="#000">{n}</text>'
        )
    return "".join(parts)


FACE = _face()


def clock_svg(hour, minute):
    hour_angle = (hour % 12 + minute / 60) * 30
    minute_angle = minute * 6
    return (
        f'<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">{FACE}'
        f'<line x1="50" y1="50" x2="50" y2="28" stroke="#000" stroke-width="4" '
        f'stroke-linecap="round" transform="rotate({hour_angle:.1f} 50 50)"/>'
        f'<line x1="50" y1="50" x2="50" y2="14" stroke="#000" stroke-width="2.4" '
        f'stroke-linecap="round" transform="rotate({minute_angle} 50 50)"/>'
        '<circle cx="50" cy="50" r="3" fill="#000"/></svg>'
    )


CSS = """
h1 { text-align: center; margin: 0 0 1.2rem; }
.grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 1.2rem .5rem;
        break-inside: avoid; }
.cell { display: flex; flex-direction: column; align-items: center; gap: .4rem; }
.cell svg { width: 100%; max-width: 1.3in; height: auto; }
.time { font: 1.1rem "Courier New", monospace; white-space: nowrap; }
.blank { display: inline-block; width: .38in; height: 1.2em; vertical-align: bottom;
         border-bottom: 1.5px solid #000; }
"""


class BasicClock(Module):
    title = "Basic Clock"
    description = "Twenty analog clocks showing different times (on the 5-minute marks) to read and write down."
    options = []

    def emit(self, options):
        cells = "".join(
            f'<div class="cell">{clock_svg(h, m)}'
            '<div class="time"><span class="blank"></span> : <span class="blank"></span></div>'
            '</div>'
            for h, m in random.sample(TIMES, COUNT)
        )
        body = f'<h1>What time is it?</h1><div class="grid">{cells}</div>'
        return page("Clock worksheet", body, css=CSS)
