import random

from core import Module, page

# Coins are shown at true relative size. name -> (cents, diameter in mm, label, fill color)
COINS = {
    "penny":   (1,  19.05, "1&cent;",  "#b87333"),
    "nickel":  (5,  21.21, "5&cent;",  "#b9b9c1"),
    "dime":    (10, 17.91, "10&cent;", "#d4d4da"),
    "quarter": (25, 24.26, "25&cent;", "#c6c6ce"),
}
INCH_PER_MM = 0.026  # display scale for coins (a quarter is about 0.63 in across)

# Bills are simple drawn "play money", not copies of real notes.
BILLS = {1: "#cfe8cf", 5: "#dcd0ec", 10: "#f6dfc0", 20: "#cfe5ec"}
BILL_WORDS = {1: "ONE DOLLAR", 5: "FIVE DOLLARS", 10: "TEN DOLLARS", 20: "TWENTY DOLLARS"}

MAX_PROBLEMS = 10  # most that fit on one page


def coin_html(name):
    _, mm, label, color = COINS[name]
    size = f"{mm * INCH_PER_MM:.3f}in"
    return (
        f'<svg class="coin" viewBox="0 0 100 100" style="width:{size};height:{size}">'
        f'<circle cx="50" cy="50" r="47" fill="{color}" stroke="#555" stroke-width="3"/>'
        f'<text x="50" y="62" text-anchor="middle" font-family="Arial, sans-serif" '
        f'font-size="34" font-weight="bold" fill="#333">{label}</text></svg>'
    )


def bill_html(denom):
    color, words = BILLS[denom], BILL_WORDS[denom]
    ink = "#2d4a3e"
    corner = f'font-family="Georgia, serif" font-size="15" font-weight="bold" fill="{ink}"'
    return (
        f'<svg class="bill" viewBox="0 0 235 100">'
        f'<rect x="2" y="2" width="231" height="96" rx="6" fill="{color}" stroke="{ink}" stroke-width="2"/>'
        f'<rect x="9" y="9" width="217" height="82" rx="3" fill="none" stroke="{ink}" stroke-width="1"/>'
        f'<circle cx="117.5" cy="50" r="27" fill="#fff" fill-opacity=".55" stroke="{ink}" stroke-width="1.5"/>'
        f'<text x="117.5" y="61" text-anchor="middle" font-family="Georgia, serif" '
        f'font-size="30" font-weight="bold" fill="{ink}">${denom}</text>'
        f'<text x="18" y="29" {corner}>{denom}</text>'
        f'<text x="217" y="29" text-anchor="end" {corner}>{denom}</text>'
        f'<text x="18" y="84" {corner}>{denom}</text>'
        f'<text x="217" y="84" text-anchor="end" {corner}>{denom}</text>'
        f'<text x="117.5" y="20" text-anchor="middle" font-family="Arial, sans-serif" '
        f'font-size="8" letter-spacing="1" fill="{ink}">{words}</text>'
        f'</svg>'
    )


def make_problem(include_bills):
    """Return (bill denominations, coin names), highest value first."""
    if include_bills:
        bills = [random.choice(list(BILLS))]
        coins = random.choices(list(COINS), k=random.randint(2, 4))
    else:
        bills = []
        coins = random.choices(list(COINS), k=random.randint(3, 7))
    coins.sort(key=lambda c: COINS[c][0], reverse=True)
    return bills, coins


CSS = """
h1 { text-align: center; margin: 0 0 1.2rem; }
.grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 1rem 1.2rem;
        break-inside: avoid; }
.cell { border: 1.5px solid #000; border-radius: 8px; padding: .5rem .6rem;
        display: flex; flex-direction: column; justify-content: space-between; gap: .5rem; }
.items { display: flex; flex-wrap: wrap; align-items: center; gap: .12in; }
.coin { display: block; }
.bill { width: 1.1in; height: auto; display: block; }
.total { font: 1.1rem Arial, sans-serif; white-space: nowrap; }
.blank { display: inline-block; width: 1.6in; height: 1.2em; vertical-align: bottom;
         border-bottom: 1.5px solid #000; }
"""


class MoneyCounting(Module):
    title = "Money Counting"
    description = "Sets of coins (and optionally a dollar bill) to add up; students write the total."
    options = [("count", "int"), ("include_bills", "bool")]
    defaults = {"count": 8}
    labels = {
        "count": f"Number of problems (1-{MAX_PROBLEMS})",
        "include_bills": "Include a dollar bill in each problem",
    }

    def emit(self, options):
        v = self.parse(options)
        count = v["count"]
        if not 1 <= count <= MAX_PROBLEMS:
            raise ValueError(f"Number of problems must be between 1 and {MAX_PROBLEMS}.")

        cells = []
        for _ in range(count):
            bills, coins = make_problem(v["include_bills"])
            items = "".join(bill_html(b) for b in bills) + "".join(coin_html(c) for c in coins)
            cells.append(
                f'<div class="cell"><div class="items">{items}</div>'
                '<div class="total">Total: $<span class="blank"></span></div></div>'
            )
        body = f'<h1>How much money?</h1><div class="grid">{"".join(cells)}</div>'
        return page("Money counting worksheet", body, css=CSS)
