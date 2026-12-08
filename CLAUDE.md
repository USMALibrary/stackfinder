# Jefferson Hall Stack Finder

A 3D wayfinding page for the USMA Library. A patron enters an LC call number or a
collection name and the page highlights the floor and shelf area on a stack of the
building's real floor plans, draws a route from the passenger lifts, and prints
step directions.

Built in a chat session with Claude; this file is the handoff context.

## Run it

Static files, no build step. Any static server works:

    python3 -m http.server 8000     # then open http://localhost:8000

Do not open `index.html` with `file://`. The plan textures are loaded by
`THREE.TextureLoader` and will be blocked by CORS.

## Layout

    index.html        the whole app: markup, CSS and one ES module
    floor01..06.png   plan textures, white line art on transparency, 2048x1237
    tools/make_plans.py   regenerates the textures from the source PDF
    tools/test_lookup.mjs regression tests for the call-number routing
    tools/build_single_file.py  builds the self-contained offline file
    shelf-runs.json   endcap range labels photographed on the floors, not yet routed

three.js 0.160 loads from `cdn.jsdelivr.net` via an import map. See "Open work"
about vendoring it.

## Routing is wing-complete

Every shelving wing on floors 2 to 5 now routes from current signage:

| Floor | Wing | Rooms | Range |
|---|---|---|---|
| 3 | east, north | 315-317 | A - D |
| 3 | east, south | 316-318 | D |
| 3 | west | 307-313 | E - G |
| 4 | east | 427-430 | H - JZ6010 |
| 5 | east, north | unknown | JZ6045 - PZ (by elimination) |
| 5 | east | 516-518 | Q - S, plus Oversized |
| 5 | west | 506-513 | T - Z |

Floor 4's west wing (407-426) holds the Library Classroom, Library Staff Offices
and the CFE Classroom, no shelving. Floor 2 is collections rather than call
numbers: 233-236 holds Atlases, the Mounger Writing Center and Newspapers;
235-237 holds journals, bound periodicals, DVDs, government documents and
microfilm.

## Coordinate system

Every rectangle in the data is `[u0, v0, u1, v1]` as **fractions of the plan
image**, `u` running west to east and `v` north to south.

**North is up on every plan sheet.** Confirmed two ways: the main entrance
vestibule sits at the bottom of the floor 1 sheet, and the open terrace is at the
top of floor 6. So the large left-hand block is the **west wing** and the
right-hand block is the **east wing**.

In world space `u2x()` maps u to x (east positive) and `v2z()` maps v to z, so
**north is -Z**. The compass rose projects that vector each frame.

All six sheets in the source PDF share an identical drawing origin, so the floors
register on top of each other with no per-floor fitting. Do not change the crop in
`make_plans.py` for one floor only.

## Data model

`FLOORS` is the single source of truth. Each floor has:

- `plan` texture filename
- `sign` / `signLabel` the floor's call-number range from the lift-lobby directory
- `stacks[]` shelf areas, each with `rects[]` (one or more boxes), `where` (the
  wording used in directions), `short`, optional `room`, and one of:
  - `start` a trusted shelf-order key, used for routing
  - `former` a previous published range, kept for reference only, NOT routed
  - `holds[]` named collections shelved there
- `places[]` rooms and services, `rect: null` when the position is unknown

`COLLECTIONS` handles the fact that **a call number alone is ambiguous**. The same
number can sit in the main stacks and in a departmental library. A collection is
chosen by the picker or by `?loc=` and, when it names a floor and zone, it short
circuits the call-number routing entirely.

### Routing order in `findByCall()`

1. If a non-main collection is selected, return its floor and zone. Done.
2. Find the floor: the last entry in `FSEQ` whose `sign[0]` sorts at or below the
   key. Flag `gap` if the key sorts past that floor's `sign[1]`.
3. Narrow to a zone, most trusted first:
   a. a **surveyed** range from `localStorage` always wins
   b. otherwise zones carrying `start`
   c. otherwise no zone: the answer is the floor, every run is lit, and `stale`
      is set so the UI explains why

`lcKey()` / `lcCmp()` parse and order LC call numbers: class letters, then class
number as a float, then up to three cutters compared as decimals. String
comparison on the letters is correct for LC, since "D" sorts before "DA".

## Provenance, and what is NOT verified

Three directories exist and none of them agree. Read this before changing ranges.

| Source | Status |
|---|---|
| Lift-lobby directory sign (Directory-6) | **Current, and now confirmed.** Floor ranges come from here: 3 = A-G, 4 = H-JZ6010, 5 = JZ6045-Z. Endcap photos show the last run on floor 4 ending at JZ6010.S43 2002 and the first on floor 5 starting at JZ6045.64 2003, so the sign was transcribed from the shelves |
| **Wing wall signs, photographed 2026-12-07** | **Current, and now the primary source for wing routing.** Nine signs covering every shelving wing on floors 2 to 5 except floor 5's north east. Transcribed in `shelf-runs.json` |
| Website "Circulating Books" list | **Partly stale.** Its wing splits are used on floor 3 only, where it agrees with the sign. On floors 4 and 5 it predates the current arrangement and is kept as `former` |
| Same list, "Other Library Materials" | Used for floor 2 collections. Still lists Archives in Bartlett Hall, which is wrong |

Known facts the directories miss:

- **Special Collections and Archives is in Cullum Hall**, across Thayer Road. Not
  Bartlett Hall. Handled as off-site, no map.
- **Departmental libraries (Law, English, GEO, Math, History) moved to the floor 2
  compact shelving** and show in Scout as `Dept <subject> - Jefferson 2nd Floor`.
- **Floor 4 is under construction** for the new Writing Center. Runs may have
  shifted. A notice fires on any floor 4 result, see `NOTICES`.

Marked `unsure: true` in the data, inferred from the plans and not confirmed on site:

- Floor 5's north east wing holding JZ6045-PZ. Assigned by elimination: the other
  two wings have signs, so the rest of the floor's range must be here. Its own
  sign has not been photographed.
- Which geometric box each signed wing maps to. The signs give room ranges
  (315-317, 427-430, 516-518); the 2007 plan numbers the same areas differently
  in places. The call-number routing is right either way, but a highlight box
  could be on the wrong part of a wing.
- "Central Shelves" on floor 2, placed at room 205 (low shelving beside the
  reference desk). Reasonably confident.
- Departmental collections at room 236. They moved in Aug 2026, after the wing
  signs were printed, so no sign names them.

"Central Shelves" on floors 3, 4 and 5 is now explicitly **unlocated**: those
zones carry no rects, and a lookup says to ask at the desk. The earlier guess
put them on rooms 316/317, but the floor 3 wing signs claim those rooms for the
east wing stacks, so the guess was wrong. Records of the Union and Confederate
Armies, Dissertations and the Paperback Exchange are all waiting on this.

Several `places[]` entries have `rect: null` because they could not be identified
from the room labels: Center for Faculty Excellence, Classroom 423 (CTE), Honor
Kiosk, Haig Room, Piano Room, Mounger Writing Center, Class Ring Case, Printers.

## The model needs one more level

`shelf-runs.json` holds endcap labels photographed on floors 4 and 5. They are a
level finer than anything the app currently models: a wing holds many stack
faces, and each face has its own start and end label. Floor 5's west wing alone
shows `T1.F825 S56 - TA177.4 B565 2014` and `TA177.4 D45 1990 - TA1555 S38` as
separate runs.

To use that data, `stacks[]` needs a `runs[]` under it, each run with its own
rects and start/end, and `findByCall` needs a fourth narrowing step after the
wing. That turns "floor 5, west wing" into "third face on the left", which is
the actual goal. Until then the file is captured evidence, not live data.

Floor 4's runs are recorded without a wing, because no floor 4 wall signs have
been photographed yet. Getting those is what unblocks floor 4.

## Survey mode

The real remaining data gap is the start and end call number of each shelf run.
Survey mode exists to collect it: click a run, type its first and last call
number, save. Stored in `localStorage` under `jh-stackfinder-survey-v2`, keyed
`"<floor>/<zoneId>"`. "Export JSON" dumps the lot.

Surveyed ranges beat everything else at lookup time, so the data can be collected
a floor at a time and the page improves as it goes. Once a floor is complete,
fold the values into `FLOORS` as `start` keys and drop the `former` entries.

## OPSEC: the floor plans never go in the repo

`floor0*.png` and `tools/source/` are gitignored and must stay that way. They
are the building's as-built architectural drawings, withheld for information
security. They are kept in the library's SharePoint, not here. Copy them into
the working folder when you need to build, and leave them out of every commit
and every public deployment. `NOTES-internal.md`, also gitignored, has the
detail.

`dist/` is ignored for the same reason: the kiosk build embeds them.

If they were ever committed, strip them from history rather than just deleting:

    git rm --cached floor0*.png && git commit --amend -C HEAD   # if unpushed

## The schematic layer

`schematicTexture()` in index.html draws each floor on a canvas at runtime:
the two wings, the central spine, the rotunda, the lift core, the east stair,
the shelf areas, the south main entrance and a north arrow. Drawn from
`SCHEMA` plus the rects already in `FLOORS`, not traced from the drawings, so
it carries nothing a visitor walking in cannot see: no service spaces and no
room partitions.

It needs no files and costs no bytes, and it is used automatically whenever
`floorNN.png` is absent. That makes the OPSEC rule and the public build the
same mechanism: the plans are gitignored, so whatever you push to Pages renders
the schematic, with no build step to forget and no way to leak them by accident.

Preview it on a machine that does have the CAD textures with `?schematic=1`
(or `#schematic`). That is exactly what the public deployment looks like.

Managed browser policy on the kiosk hardware blocks local files, so the public
https deployment is the only one that runs there and the single-file build is a
staff-laptop tool. See `NOTES-internal.md`.

## The offline build

A browser on `file://` blocks ES module imports and the texture fetches the
normal build relies on, so there is a second artifact that depends on neither.
It was originally the way onto the kiosk; `edge://policy` later showed https is
permitted there, so the hosted page serves the kiosk and this is a staff-laptop
tool. See `NOTES-internal.md`.

It comes in two forms, and the default is the safe one:

    npm install three@0.160.0
    python3 tools/build_single_file.py             # -> dist/stackfinder-offline.html
    python3 tools/build_single_file.py --plans     # -> dist/stackfinder-offline-with-plans.html

Both embed three.js, OrbitControls, the fonts and the logo, so nothing is ever
fetched. They differ in one thing:

The default pins `FORCE_SCHEMATIC` on and embeds no drawing at all, about
1.1MB. It is the hosted page in a single file and carries nothing withheld, so
it can be emailed or handed to anyone on the same terms as the public site.

`--plans` embeds all six CAD textures as data URIs, about 4.2MB, and prints a
handling warning. Sharper than the schematic for shelf survey work, and subject
to the same handling as the drawings themselves: internal machines only, never
email, Teams, the website or the public kiosk.

`dist/` is gitignored either way, so neither is ever published. Build the
default unless someone specifically needs plan-accurate line art.

It pins `three@0.160.0` because that release still ships `build/three.min.js`,
the last UMD build, which sidesteps module loading on `file://` entirely. Later
releases removed it; if you upgrade three.js, this script needs rewriting around
an inline module or a bundler.

Rebuild it whenever index.html changes. It is a build artifact, not a source
file, so edit `index.html` and regenerate rather than editing it directly.

## Deployment

- **App**: GitHub Pages at `usmalibrary.github.io/stackfinder/`. Static, versioned,
  no procurement.
- **Public page**: a LibSites page embedding it in an iframe, so patrons get a
  `library.westpoint.edu` URL.
- **Help Kiosk (Power Apps)**: the "Help finding a book on the shelf" button calls
  `Launch("https://usmalibrary.github.io/stackfinder/?kiosk=1", {}, LaunchTarget.New)`.
  Canvas apps have no native iframe control, so `Launch` is the route.
- **Scout (Primo VE)**: Alma's location map link template can pass location code and
  call number out to an external URL. Target
  `?cn=<call number>&loc=<Alma location>`.

### URL parameters

    ?kiosk=1              full-screen touch layout with an on-screen keypad
    ?cn=QA76.73%20.P98    run this call number on load
    ?loc=Dept%20History   pick a collection; matched loosely against COLLECTIONS[].match
    ?keypad=1             show the built-in on-screen keypad; off by default,
                          because touch devices raise their own keyboard
    ?schematic=1          force the schematic drawing even where the plans exist
    ?keypad=1             show the built-in keypad; off by default, because
                          touch devices raise their own keyboard
    ?schematic=1          force the schematic drawing even where plans exist
    #kiosk                hash form of kiosk, for hosts that strip query strings

## Open work, roughly in order

1. **Add the `runs[]` level** described above and fold in `shelf-runs.json`.
   Wing routing is complete; stack-face routing is the remaining precision.
2. **Two photographs would close the last gaps**: floor 5's north east wing sign,
   and whatever sign or shelving holds the Central Shelves on floors 3 to 5.
3. **Get the Alma physical locations table** (code, name, floor) and key
   `COLLECTIONS` off it. That is what Scout already uses to build the location
   strings, so keying off it means the map cannot drift from the catalogue.
4. **Vendor three.js.** Download `three.module.js` and `OrbitControls.js` into
   `vendor/` and point the import map at them. Army network filtering may block
   `cdn.jsdelivr.net`, and a kiosk with a dark screen is worse than a slightly
   larger repo. Test from the kiosk PC first.
6. **SuDocs parsing** if government documents need call-number routing. `lcKey()`
   handles LC only.
7. **Locate the unmapped rooms** listed above.
8. **Accessibility pass.** The written directions are the primary output and the
   3D is an enhancement, which is the right shape for 508, but the page has not
   been tested with a screen reader and the keypad buttons need labels.

## Brand

Follows the USMA Library Digital Assets Style Guide. The palette is the guide's
CAMO combination, chosen over the boxed "grays with a pop" primary because the
3D model needs a dark field to read and a white kiosk glares in the lobby.

    --bg      #333C33   camo dark green, the guide's dark
    --ink     #F1F2F2   body text
    --pale    #F2E2A8   pale yellow, headings and the floor number
    --gold    #FFD530   the accent: target zone, route, call numbers
    --muted   #B2B4B3   cool gray
    --line    #4B554B   borders, derived from the background

There is no navy anywhere in the guide; the earlier blue scheme was invented and
has been removed. If the light scheme is ever wanted for a web embed, it is
#F1F2F2 ground, #555150 text, #FFD530 accent, #83847A and #B2B4B3, and the
three.js materials, fog and grid all need new values to read on it.

Avenir Next LT Pro and Salisbury Bold are licensed faces and are NOT shipped.
They are named first in each stack and used wherever the machine already has
them. The fallbacks are the guide's own open faces, self-hosted in fonts/ from
@fontsource so nothing is fetched from a CDN:

    --sans      Avenir Next LT Pro -> Nunito Sans
    --serif     Libre Baskerville            (headings)
    --display   League Gothic                (the big floor number, plate labels)
    --mono      system mono                  (call numbers; 0/O must not blur)

Plate labels are drawn to a canvas, which takes whatever face is loaded at that
instant, so start() redraws them on document.fonts.ready.

logo-light.svg is the light library logo (the gold-ring version), in both the
kiosk header and the staff sidebar. It was traced from the supplied CorelDRAW
PDF with pdftocairo and its viewBox cropped to the artwork, so it carries no
whitespace; aspect is 1.218 wide to tall. Both img tags remove themselves on
error, so a missing file degrades to the title alone rather than a broken image.
The .ai file in the same set is a PDF wrapper whose artwork lives only in
Illustrator private data, so it renders blank; use the .pdf or this .svg.

## Conventions

- No build step and no framework. Keep it one HTML file plus assets.
- Everything inferred rather than verified gets `unsure: true` and says so in the
  interface. Do not quietly promote a guess to a fact.
- `node --input-type=module --check` the extracted script before publishing; a
  syntax error in a module is a blank screen.
- Watch for `\uXXXX` escapes being turned into literal characters by editing
  tooling. The file currently contains real en dashes and middots inside JS
  strings, which is valid, but matters when writing search-and-replace patches.
