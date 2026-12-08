# Jefferson Hall Stack Finder

Find a book on the shelf in the USMA Library. Enter a Library of Congress call
number or a collection name and the page shows which floor and which part of the
building it is shelved in, on a 3D stack of the building's floor plans.

    python3 -m http.server 8000

Then open http://localhost:8000. Needs a server, not `file://`.

- `?kiosk=1` full-screen touch layout for the Help Kiosk
- `?cn=E181%20.W47` look this up on load
- `?loc=Dept%20History` choose a collection

Shelf data, provenance and open work are documented in `CLAUDE.md`.
