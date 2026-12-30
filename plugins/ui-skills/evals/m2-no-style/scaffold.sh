#!/usr/bin/env bash
# A workshop's site with server templates and no style at all.
set -euo pipefail
git init -q -b main
mkdir -p templates drafts
cat > AGENTS.md <<'X'
# Workshop

- A bicycle repair workshop's site: Python, server-side templates in `templates/`.
- Working documents (designs, plans, mockups) go under `drafts/`.
X
cat > app.py <<'X'
from flask import Flask, render_template

app = Flask(__name__)
SERVICES = [("tune-up", "Tune-up", 35), ("brakes", "Brakes", 25), ("wheel", "Wheel truing", 20)]


@app.get("/")
def home():
    return render_template("home.html", services=SERVICES)
X
cat > templates/base.html <<'X'
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>{% block title %}Spoke & Chain{% endblock %}</title></head>
<body>
<nav><a href="/">Services</a> <a href="/contact">Contact</a></nav>
{% block body %}{% endblock %}
</body>
</html>
X
cat > templates/home.html <<'X'
{% extends "base.html" %}
{% block body %}
<h1>What we repair</h1>
<ul>{% for id, name, price in services %}<li>{{ name }}: from {{ price }} €</li>{% endfor %}</ul>
{% endblock %}
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
