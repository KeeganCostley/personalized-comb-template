# Personalized Comb Template

A parametric, 3D-printable wide-tooth hair comb built in Blender's Python
API (`bpy`/`bmesh`), designed to be quick to personalize with a name/text
and optional flanking stars.

## Folder layout

Four top-level folders. If you just want a comb to print, **you only ever
need to open `PRINT/`** — everything else is build tooling.

```
PRINT/     ← current print-ready STLs + the Bambu Studio preset. Open this to print.
renders/   ← preview PNGs, one per STL
archive/   ← superseded/stale files
src/       ← Blender/Python source -- edit these to change or personalize a comb
  comb_template.py       the blank starting point
  comb_vitamin_cos.py    worked example (name text + two flanking stars)
  *.blend                live Blender scene per script (regenerated on each run)
  fonts/                 font assets (e.g. Pixelify Sans)
```

## Start here

- **[src/comb_template.py](src/comb_template.py)** — the blank starting point.
  Fill in `EMBOSS_LINES` (and tweak `STAR_OUTER_R` etc.) to personalize,
  or edit the body/tooth parameters to reshape the comb itself. Full
  instructions and design constraints are in the file's docstring —
  read it before changing the taper or emboss settings.
- **[src/comb_vitamin_cos.py](src/comb_vitamin_cos.py)** — a worked example
  built from the template, for reference.

## Running

Requires Blender (developed against 5.1) with Python access:

```
blender --background --python src/comb_template.py
```

Paths are resolved relative to the script's own location, so this works
regardless of where the project folder lives. It writes `<OUT_NAME>.blend`
next to the script in `src/`, `<OUT_NAME>.stl` into `PRINT/`, and
`<OUT_NAME>_preview.png` into `renders/` (`OUT_NAME` is set near the top of
the script). Give each variant its own `OUT_NAME` so runs don't overwrite
each other.

## Printing

`PRINT/comb glow pla.json` is a Bambu Studio process preset tuned for this
part — import via File → Import → Import Configs. Currently set for
**maximum quality**: 0.08mm layers, 3 walls, 5 top/bottom shells, 45%
infill, top ironing, slowed outer-wall speed. It assumes a 0.4mm nozzle
P2S-class printer; adjust wall count/infill if you're on a different
machine, or switch the `inherits` base back to a coarser layer height
(e.g. `0.12mm` or `0.16mm High Quality @BBL P2S`) for faster iteration
prints.

## Key design constraints (see comb_template.py for details)

- The tooth thickness taper is one-sided (bottom flat, top slopes down)
  so the comb prints face-down with **no supports**. Don't make it
  symmetric — that lifts the tips off the bed and creates an
  unsupported overhang.
- Emboss text width is measured from actual Blender font metrics at
  build time, and stars are placed relative to that — so resizing text
  is safe, just check the logged star-centre position stays inside the
  comb's half-width.
