"""Shared framework pieces for the worksheet app.

To add a new worksheet type, drop a file in the modules/ directory (or one of
its subfolders) that
defines one subclass of Module. It will show up on the index page
automatically (no restart needed, just reload the page).

A module's folder sets the heading it is grouped under on the index page:
modules/basic_arithmetic/ is "Basic Arithmetic" (or the `title` set in that
folder's __init__.py, which every folder needs), and files directly in
modules/ are "Miscellaneous". File names must be unique across folders.
To order a heading's modules, set `order` in that folder's __init__.py to a
list of file names (without .py); unlisted ones follow, sorted by title.

A module declares:
    title        - name shown on the index page
    description  - one-line blurb shown on the index page
    options      - list of (name, type) pairs; type is "int", "float",
                   "str" or "bool"
    defaults     - optional dict of default values, keyed by option name
    labels       - optional dict of friendlier form labels, keyed by name
    emit(options) - takes a list of (key, value) pairs of user-supplied
                   options and returns a complete, printable HTML page
                   (use page() below). Raise ValueError with a readable
                   message for bad input.

Modules that call an LLM should also declare a ("show_prompt", "bool")
option. When it is set, emit() returns prompt_page() with the messages that
would have been sent, and makes no LLM call.
"""
import random
from html import escape
from pathlib import Path
from urllib.parse import urlencode

DEFAULT_CATEGORY = "Miscellaneous"
CASTS = {"int": int, "float": float, "str": str}
FALSE_WORDS = ("", "0", "false", "off", "no")

PAGE_CSS = """
@page { margin: 0.6in; }
body { font-family: Georgia, serif; max-width: 8in; margin: 0 auto;
       padding: 1rem; color: #000; background: #fff; }
.toolbar { display: flex; gap: 1rem; align-items: center;
           padding: .5rem 0 1rem; font-family: sans-serif; }
.toolbar button { font: inherit; padding: .3rem .9rem; }
@media print {
  .no-print { display: none !important; }
  body { padding: 0; }
}
"""


def pick_problems(pool, count):
    """Choose `count` problems from `pool`, in random order. No problem repeats
    unless `count` exceeds the number of distinct problems in the pool; then
    every distinct problem is used once and the extras are random repeats."""
    if count <= len(pool):
        return random.sample(pool, count)
    picks = list(pool) + random.choices(pool, k=count - len(pool))
    random.shuffle(picks)
    return picks


class Module:
    title = "Untitled"
    description = ""
    category = DEFAULT_CATEGORY  # set by the app from the module's folder
    order = 0  # set by the app from the folder's `order` list
    options = []      # list of (name, type) pairs
    defaults = {}
    labels = {}
    slug = ""         # set by the app from the module's file name

    def label(self, name):
        return self.labels.get(name, name.replace("_", " ").capitalize())

    def parse(self, pairs):
        """Turn a list of (key, value) string pairs into a dict of typed
        values, applying defaults. Raises ValueError on bad input."""
        raw = dict(pairs)  # if a key repeats, the last one wins
        values = {}
        for name, typ in self.options:
            if typ == "bool":
                values[name] = str(raw.get(name, "")).strip().lower() not in FALSE_WORDS
                continue
            text = str(raw.get(name, "")).strip()
            if text == "":
                values[name] = self.defaults.get(name, CASTS[typ]())
                continue
            try:
                values[name] = CASTS[typ](text)
            except ValueError:
                raise ValueError(f"{self.label(name)} must be a valid {typ}.") from None
        return values

    def url(self, values, **overrides):
        """URL of this module's worksheet for the given parsed values."""
        merged = {**values, **overrides}
        query = []
        for name, typ in self.options:
            val = merged[name]
            if typ == "bool":
                if val:
                    query.append((name, "1"))
            else:
                query.append((name, str(val)))
        return f"/m/{self.slug}/worksheet?{urlencode(query)}"

    def emit(self, options):
        raise NotImplementedError


MATHJAX_VERSION = "4.0.0"  # pinned; used for the CDN URL and by fetch_mathjax.py
_LOCAL_MATHJAX = Path(__file__).parent / "static" / "mathjax" / "tex-svg.js"

MATH_HEAD = """<script>
window.MathJax = {
  loader: {load: ['[tex]/enclose']},
  tex: {packages: {'[+]': ['enclose']}}
};
</script>
<script defer src="__SRC__"></script>"""

# Keeps the Print button disabled until MathJax has finished typesetting.
MATH_GATE = """<script>
document.addEventListener('DOMContentLoaded', function () {
  var btn = document.getElementById('print-btn');
  var note = document.getElementById('print-note');
  if (window.MathJax && MathJax.startup && MathJax.startup.promise) {
    MathJax.startup.promise
      .then(function () { btn.disabled = false; })
      .catch(function () { note.textContent = 'Math rendering failed.'; });
  } else {
    note.textContent = 'The math library could not be loaded. Check your internet connection, or run fetch_mathjax.py to install a local copy.';
  }
});
</script>"""


def mathjax_src():
    """Prefer the local copy (see fetch_mathjax.py); fall back to the CDN."""
    if _LOCAL_MATHJAX.exists():
        return "/static/mathjax/tex-svg.js"
    return f"https://cdn.jsdelivr.net/npm/mathjax@{MATHJAX_VERSION}/tex-svg.js"


PROMPT_CSS = """
pre { white-space: pre-wrap; overflow-wrap: anywhere; border: 1px solid #999;
      padding: .8rem; font: .9rem/1.4 Consolas, monospace; }
"""


def prompt_page(messages, details=()):
    """Page showing an LLM request instead of sending it. `messages` is the
    chat message list; `details` is optional (name, value) pairs such as the
    model and server address."""
    info = "".join(f"<li>{escape(str(k))}: {escape(str(v))}</li>" for k, v in details)
    blocks = "".join(
        f"<h2>{escape(m['role'].capitalize())} message</h2>"
        f"<pre>{escape(m['content'])}</pre>"
        for m in messages
    )
    body = f"<h1>LLM prompt (not sent)</h1><ul>{info}</ul>{blocks}"
    return page("LLM prompt", body, css=PROMPT_CSS)


def page(title, body, css="", toolbar="", math=False):
    """Wrap worksheet content in a complete printable HTML page. Pass
    math=True if the body contains TeX in \\( ... \\) delimiters for MathJax
    to typeset (Print stays disabled until it has finished)."""
    math_head = MATH_HEAD.replace("__SRC__", mathjax_src()) if math else ""
    math_gate = MATH_GATE if math else ""
    print_button = ('<button id="print-btn" onclick="window.print()"'
                    + (" disabled" if math else "") + ">Print</button>")
    print_note = '<span id="print-note"></span>' if math else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{escape(title)}</title>
<style>{PAGE_CSS}{css}</style>
{math_head}
</head>
<body>
<div class="toolbar no-print">
  {print_button}{print_note}
  {toolbar}
</div>
{body}
{math_gate}
</body>
</html>
"""
