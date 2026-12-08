#!/usr/bin/env python3
"""Build a single self-contained HTML file for the patron kiosk.

    npm install three@0.160.0          # once, in this folder
    python3 tools/build_single_file.py

Produces dist/stackfinder-kiosk.html: one file, no server, no network. Open it
with file:// and everything works, because the three.js build, OrbitControls and
all six floor plans are embedded in the document.

Why it exists: no web server can be installed on the kiosk hardware, and a
browser on file:// blocks both ES module imports and the texture fetches the
normal build relies on. Embedding removes both. See NOTES-internal.md for the
device and policy detail.

This output embeds the architectural drawings, so it is NOT for public hosting.
"""
import base64
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THREE = os.path.join(ROOT, "node_modules", "three")
PLANS = [f"floor{n:02d}.png" for n in range(1, 7)]


def need(path, hint):
    if not os.path.exists(path):
        sys.exit(f"missing {path}\n  {hint}")
    return path


def main():
    need(THREE, "run: npm install three@0.160.0")
    three_js = open(need(os.path.join(THREE, "build", "three.min.js"),
                         "three.min.js is absent; pin three@0.160.0"), encoding="utf8").read()

    # OrbitControls ships as an ES module. Strip its import and export, then run
    # it in a closure that pulls what it needs off the global THREE and hands
    # the class back the same way.
    oc = open(os.path.join(THREE, "examples", "jsm", "controls", "OrbitControls.js"),
              encoding="utf8").read()
    imported = re.search(r"import\s*\{([^}]*)\}\s*from\s*'three';", oc)
    if not imported:
        sys.exit("OrbitControls.js no longer starts with the expected import block")
    names = ", ".join(n.strip() for n in imported.group(1).split(",") if n.strip())
    oc = oc[imported.end():].replace("export { OrbitControls };", "")
    oc = (f"(function(){{\nconst {{ {names} }} = THREE;\n"
          f"{oc}\nTHREE.OrbitControls = OrbitControls;\n}})();")

    html = open(os.path.join(ROOT, "index.html"), encoding="utf8").read()
    app = re.search(r'<script type="module">([\s\S]*?)</script>', html)
    if not app:
        sys.exit("no module script found in index.html")

    # the app becomes a classic script against the global THREE
    code = app.group(1)
    code = re.sub(r"^\s*import .*?;\s*$", "", code, flags=re.M)
    code = "const OrbitControls = THREE.OrbitControls;\n" + code

    # textures become data URIs, so nothing is ever fetched
    data = {}
    for p in PLANS:
        with open(need(os.path.join(ROOT, p), "floor plans are gitignored; copy them in"), "rb") as f:
            data[p] = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    code = code.replace("loader.load(f.plan,", "loader.load(PLAN_DATA[f.plan],")
    plan_block = "const PLAN_DATA = {\n" + ",\n".join(
        f'  "{k}": "{v}"' for k, v in data.items()) + "\n};\n"

    out = html[:app.start()] + (
        "<script>" + three_js + "</script>\n"
        "<script>" + oc + "</script>\n"
        "<script>" + plan_block + code + "</script>"
    ) + html[app.end():]
    # the import map only existed to resolve the two imports we just removed
    out = re.sub(r'<script type="importmap">[\s\S]*?</script>\s*', "", out)


    # fonts and the logo are inlined too, or file:// leaves the page unstyled
    for name in sorted(os.listdir(os.path.join(ROOT, "fonts"))
                       if os.path.isdir(os.path.join(ROOT, "fonts")) else []):
        if not name.endswith(".woff2"):
            continue
        with open(os.path.join(ROOT, "fonts", name), "rb") as f:
            uri = "data:font/woff2;base64," + base64.b64encode(f.read()).decode()
        out = out.replace(f"url(fonts/{name})", f"url({uri})")
    logo = os.path.join(ROOT, "logo-light.svg")
    if os.path.exists(logo):
        with open(logo, "rb") as f:
            out = out.replace('src="logo-light.svg"',
                              'src="data:image/svg+xml;base64,'
                              + base64.b64encode(f.read()).decode() + '"')

    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    dest = os.path.join(ROOT, "dist", "stackfinder-kiosk.html")
    with open(dest, "w", encoding="utf8") as f:
        f.write(out)
    print(f"{dest}  {os.path.getsize(dest) / 1048576:.1f} MB")
    print("open it directly with file:// -- no server needed")


if __name__ == "__main__":
    main()
