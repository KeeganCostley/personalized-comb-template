# Personalized Comb Template

A parametric, 3D-printable wide-tooth hair comb built in Blender's Python
API (`bpy`/`bmesh`), designed to be quick to personalize with a name/text
and optional flanking stars.

## Start here

- **[comb_template.py](comb_template.py)** — the blank starting point.
  Fill in `EMBOSS_LINES` (and tweak `STAR_OUTER_R` etc.) to personalize,
  or edit the body/tooth parameters to reshape the comb itself. Full
  instructions and design constraints are in the file's docstring —
  read it before changing the taper or emboss settings.
- **[comb_vitamin_cos.py](comb_vitamin_cos.py)** — a worked example built
  from the template (name text + two flanking stars), for reference.

## Folder layout

```
comb_template.py, comb_vitamin_cos.py   ← source scripts, edit these
*.blend                                 ← live Blender scene per script
PRINT/                                  ← current print-ready STLs only
renders/                                ← preview PNGs
archive/                                ← superseded/stale files
fonts/                                  ← font assets (e.g. Pixelify Sans)
```

## Running

Requires Blender (developed against 5.1) with Python access:

```
blender --background --python comb_template.py
```

This writes `<OUT_NAME>.blend` next to the script, `<OUT_NAME>.stl` into
`PRINT/`, and `<OUT_NAME>_preview.png` into `renders/` (`OUT_NAME`/`OUT_DIR`
are set near the top of the script). Give each variant its own `OUT_NAME`
so runs don't overwrite each other.

## Printing

`comb glow pla.json` is a Bambu Studio process preset tuned for this
part (0.12mm layers, 3 walls, 45% infill, top ironing) — import via
File → Import → Import Configs. It assumes a 0.4mm nozzle P2S-class
printer; adjust wall count/infill if you're on a different machine.

## Key design constraints (see comb_template.py for details)

- The tooth thickness taper is one-sided (bottom flat, top slopes down)
  so the comb prints face-down with **no supports**. Don't make it
  symmetric — that lifts the tips off the bed and creates an
  unsupported overhang.
- Emboss text width is measured from actual Blender font metrics at
  build time, and stars are placed relative to that — so resizing text
  is safe, just check the logged star-centre position stays inside the
  comb's half-width.
