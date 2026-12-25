import importlib
import pkgutil

from flask import Flask, abort, render_template, request
from jinja2 import DictLoader

import modules
from core import DEFAULT_CATEGORY, Module

app = Flask(__name__)

TEMPLATES = {
    "layout.html": """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} - Math Worksheets</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 40rem; margin: 2rem auto; padding: 0 1rem; }
  label { display: block; margin: .8rem 0 .2rem; }
  input[type=number], input[type=text] { padding: .3rem; width: 12rem; }
  button { margin-top: 1.2rem; padding: .5rem 1.2rem; font: inherit; }
  .error { background: #fde8e8; border: 1px solid #c33; padding: .6rem 1rem; border-radius: 4px; }
  .desc { color: #555; }
  ul.modules { list-style: none; padding: 0; }
  ul.modules li { display: flex; justify-content: space-between; align-items: center;
                  gap: 1rem; padding: .7rem 0; border-bottom: 1px solid #ddd; }
  .btn { white-space: nowrap; padding: .4rem .9rem; border: 1px solid #444; border-radius: 4px;
         text-decoration: none; color: inherit; background: #f4f4f4; }
  .btn:hover { background: #e6e6e6; }
</style>
</head>
<body>
{% block body %}{% endblock %}
</body>
</html>""",

    "index.html": """{% extends "layout.html" %}{% block body %}
<h1>Math Worksheets</h1>
{% if groups %}
{% for category, items in groups %}
<h2>{{ category }}</h2>
<ul class="modules">
{% for slug, m in items %}
  <li>
    <div><a href="{{ url_for('module_form', slug=slug) }}">{{ m.title }}</a>
      {% if m.description %}<div class="desc">{{ m.description }}</div>{% endif %}</div>
    <a class="btn" href="{{ url_for('module_worksheet', slug=slug) }}" target="_blank" rel="noopener">Create worksheet</a>
  </li>
{% endfor %}
</ul>
{% endfor %}
{% else %}
<p>No modules found in the modules directory.</p>
{% endif %}
{% for name, err in errors.items() %}
  <p class="error">Could not load module "{{ name }}": {{ err }}</p>
{% endfor %}
{% endblock %}""",

    "form.html": """{% extends "layout.html" %}{% block body %}
<p><a href="{{ url_for('index') }}">&larr; All worksheets</a></p>
<h1>{{ m.title }}</h1>
{% if m.description %}<p class="desc">{{ m.description }}</p>{% endif %}
{% if error %}<p class="error">{{ error }}</p>{% endif %}
<form action="{{ url_for('module_worksheet', slug=slug) }}" method="get" target="_blank">
{% for f in fields %}
  {% if f.type == 'checkbox' %}
    <label><input type="checkbox" name="{{ f.name }}" value="1" {{ 'checked' if f.checked }}> {{ f.label }}</label>
  {% else %}
    <label for="{{ f.name }}">{{ f.label }}</label>
    <input id="{{ f.name }}" name="{{ f.name }}" type="{{ f.type }}" value="{{ f.value }}"
           {% if f.type == 'number' %}step="{{ f.step }}"{% endif %}>
  {% endif %}
{% endfor %}
  <button type="submit">Create worksheet</button>
</form>
{% endblock %}""",
}
app.jinja_loader = DictLoader(TEMPLATES)


def load_modules():
    """Find every Module subclass (one per file) in the modules package and its
    subfolders. A subfolder is a category, named after the folder unless its
    __init__.py sets `title`. Returns (modules by slug, load errors by name).
    Re-scanned on each request so new module files appear without restarting."""
    importlib.invalidate_caches()
    found, errors = {}, {}

    def scan(paths, prefix, category=None, order=()):
        for info in sorted(pkgutil.iter_modules(paths), key=lambda i: i.name):
            name = prefix + info.name  # e.g. basic_arithmetic.basic_addition
            try:
                mod = importlib.import_module(f"modules.{name}")
            except Exception as exc:  # a broken module shouldn't take down the app
                errors[name] = f"{type(exc).__name__}: {exc}"
                continue
            if info.ispkg:
                if category is None:  # only one level of folders
                    heading = getattr(mod, "title", info.name.replace("_", " ").title())
                    scan(mod.__path__, f"{name}.", heading, getattr(mod, "order", ()))
                continue
            for obj in vars(mod).values():
                if (isinstance(obj, type) and issubclass(obj, Module)
                        and obj is not Module and obj.__module__ == mod.__name__):
                    if info.name in found:  # the file name is the URL
                        errors[name] = f"another module is already named {info.name}"
                    else:
                        inst = obj()
                        inst.slug = info.name
                        inst.category = category or DEFAULT_CATEGORY
                        inst.order = (order.index(info.name) if info.name in order
                                      else len(order))  # unlisted ones go last
                        found[info.name] = inst
                    break

    scan(modules.__path__, "", order=getattr(modules, "order", ()))
    return found, errors


def group_modules(mods):
    """[(category, [(slug, module), ...]), ...], with categories in
    alphabetical order except that the default one always comes last. Within a
    category, modules are sorted by their order, then title."""
    groups = {}
    for slug, m in mods.items():
        groups.setdefault(m.category, []).append((slug, m))
    for items in groups.values():
        items.sort(key=lambda item: (item[1].order, item[1].title.lower()))
    return sorted(groups.items(),
                  key=lambda g: (g[0] == DEFAULT_CATEGORY, g[0].lower()))


def get_module(slug):
    mods, _ = load_modules()
    if slug not in mods:
        abort(404)
    return mods[slug]


def form_fields(m, args):
    """Describe the form inputs for a module, prefilled from args if the
    form was submitted, otherwise from the module's defaults."""
    submitted = bool(args)
    fields = []
    for name, typ in m.options:
        default = m.defaults.get(name)
        label = m.label(name)
        if typ == "bool":
            if submitted:
                checked = args.get(name, "").lower() not in ("", "0", "false", "off", "no")
            else:
                checked = bool(default)
            fields.append(dict(name=name, label=label, type="checkbox", checked=checked))
        else:
            if submitted:
                value = args.get(name, "")
            else:
                value = "" if default is None else default
            input_type = "number" if typ in ("int", "float") else "text"
            step = "any" if typ == "float" else "1"
            fields.append(dict(name=name, label=label, type=input_type, value=value, step=step))
    return fields


def render_form(slug, m, error=None, status=200):
    html = render_template(
        "form.html", title=m.title, slug=slug, m=m, error=error,
        fields=form_fields(m, request.args))
    return html, status


@app.route("/")
def index():
    mods, errors = load_modules()
    return render_template("index.html", title="Home",
                           groups=group_modules(mods), errors=errors)


@app.route("/m/<slug>")
def module_form(slug):
    return render_form(slug, get_module(slug))


@app.route("/m/<slug>/worksheet")
def module_worksheet(slug):
    m = get_module(slug)
    pairs = list(request.args.items(multi=True))
    try:
        return m.emit(pairs)
    except ValueError as exc:
        return render_form(slug, m, error=str(exc), status=400)


if __name__ == "__main__":
    import os
    import threading
    import webbrowser

    # Open the browser once. The debug reloader runs this block twice (parent
    # and child process); only the parent has WERKZEUG_RUN_MAIN unset.
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        threading.Timer(1.5, webbrowser.open, args=["http://127.0.0.1:5000"]).start()
    app.run(debug=True)
