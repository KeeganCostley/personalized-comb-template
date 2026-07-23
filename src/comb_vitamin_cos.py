"""
Taiwan recycled-PP wide-tooth comb — "Vitamin Cos" gift variant.
Same body as comb.py, swapped emboss: bigger name text flanked by two
debossed stars instead of the phone-number lines.
Run headless:  blender --background --python comb_vitamin_cos.py
Produces:  comb_vitamin_cos.blend (in OUT_DIR), comb_vitamin_cos.stl (in PRINT/),
           comb_vitamin_cos_preview.png (in renders/)

All dimensions are in millimetres (1 Blender unit = 1 mm).
Tweak the PARAMETERS block and re-run to adjust.
"""

import bpy, bmesh, math, os
from mathutils import Vector

# ----------------------------- PARAMETERS (mm) -----------------------------
W            = 71.0    # overall width
H            = 51.0    # overall height
T            = 5.0     # thickness (slab)
N_TEETH      = 9       # number of teeth
TOOTH_W      = 4.7     # tooth width AT THE BASE (where it meets the spine)
TOOTH_TAPER  = 0.7     # inward taper per side from base -> tip (bigger = pointier)
SLOT_DEPTH   = 29.0    # how far the slots cut up from the bottom (free tooth length)
TOP_CORNER_R = 11.0    # radius of the two top corners
EDGE_BEVEL   = 1.0     # soft rounding of the printed edges (chamfer, incl. inside the slots)
BEVEL_SEGS   = 3
TIP_THICK    = 2.6     # tooth thickness at the very tip (mm) -- tapers down from T
TAPER_CUTS   = 6       # number of horizontal slices used to shape the thickness taper

# One word per FACE (not per side): "vitamin" debossed into the top face,
# "cos" debossed into the bottom face. Two through-hole stars sit at fixed,
# symmetric positions near the edges -- shared by both faces since they cut
# all the way through. Each word gets the whole face to itself (between the
# two stars), so both can run bigger than when they shared one face.
#
# Flip convention: the comb is flipped "like a page" (rotated about its
# vertical axis) to see the back, which mirrors left/right -- so the bottom
# word is built pre-mirrored in X, and reads correctly after that flip.
EMBOSS_WORD_TOP    = "vitamin"   # debossed into the top face
EMBOSS_WORD_BOTTOM = "cos"       # debossed into the bottom face, pre-mirrored
EMBOSS_SIZE   = 12.0    # cap height (mm) -- Pixelify Sans Bold renders wider than the default font
EMBOSS_BOTTOM_SCALE = 1.175   # "cos" runs this much bigger than "vitamin" (it has more spare room)
EMBOSS_HEIGHT_SCALE = 1.25   # stretch text taller (Y only) without changing its width
EMBOSS_DEPTH  = 0.5     # how deep the text/stars are pressed in
EMBOSS_Y      = 40.0    # vertical centre of the text on the spine
EMBOSS_FONT   = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "fonts", "PixelifySans-Bold.ttf")
EMBOSS_CORNER_ROUND = 0.0   # rounds the pixel font's sharp stair-step corners a touch (mm), 0 = off
# NOTE: this font's geometry is packed too tightly (down to ~0.49mm between
# vertices) for a vertex bevel to round safely -- even a 0.1mm offset produced
# ~40,000 degenerate faces and 500+ non-manifold edges. Left disabled until a
# more careful, geometry-aware approach is worth building.
STAR_EDGE_MARGIN = 8.5  # distance from the comb's outer edge to each star's centre (fixed, symmetric)
WORD_GAP      = 3.0     # minimum gap between a star and the nearest letter (used as a fit check)
STAR_POINTS   = 5
STAR_OUTER_R  = 3.5     # star point radius (mm)
STAR_INNER_R  = 1.4     # star inner/valley radius (mm)
STAR_THROUGH  = True    # cut stars all the way through (keyring hole) instead of just debossing

OUT_NAME = "comb_vitamin_cos"

# Paths are relative to this script's own location (src/), so the project
# can live anywhere: <project>/src/this_script.py, <project>/PRINT/, <project>/renders/
SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_DIR     = SCRIPT_DIR                                  # .blend saved next to the script
PRINT_DIR   = os.path.join(PROJECT_DIR, "PRINT")
RENDER_DIR  = os.path.join(PROJECT_DIR, "renders")
os.makedirs(PRINT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)
# ---------------------------------------------------------------------------

# Derived geometry
GAP_W  = (W - N_TEETH * TOOTH_W) / (N_TEETH - 1)   # slot width at the base
PITCH  = TOOTH_W + GAP_W
SLOT_R = GAP_W / 2.0                                # rounded slot top
Y_DOME = SLOT_DEPTH - SLOT_R                         # top of the gap: teeth taper in Z below this line

print("=== Comb parameters (Vitamin Cos) ===")
print(f"  W={W}  H={H}  T={T}  teeth={N_TEETH}")
print(f"  base tooth_w={TOOTH_W:.3f}  tip tooth_w={TOOTH_W-2*TOOTH_TAPER:.3f}  "
      f"taper/side={TOOTH_TAPER}")
print(f"  gap_w(base)={GAP_W:.3f}  pitch={PITCH:.3f}  slot_depth={SLOT_DEPTH}")
print(f"  thickness taper: {T} -> {TIP_THICK} over y=[0, {Y_DOME:.2f}]")


def arc(cx, cy, r, a0, a1, n):
    """Sample an arc from angle a0 to a1 (radians); n segments -> n+1 points."""
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n),
             cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def tooth_edges(i):
    """Base/tip x positions for tooth i. End teeth keep a vertical outer edge."""
    xl_base = i * PITCH
    xr_base = xl_base + TOOTH_W
    xl_tip  = xl_base if i == 0            else xl_base + TOOTH_TAPER
    xr_tip  = xr_base if i == N_TEETH - 1  else xr_base - TOOTH_TAPER
    ytip    = (xr_tip - xl_tip) / 2.0      # tip semicircle radius; tip bottoms at y=0
    return xl_base, xr_base, xl_tip, xr_tip, ytip


def build_outline():
    """Comb silhouette as an ordered list of (x, y) points (CCW)."""
    deg = math.radians
    y_dome = SLOT_DEPTH - SLOT_R
    _, _, _, _, ytip0 = tooth_edges(0)
    pts = [(0.0, ytip0)]                                   # bottom of the left edge

    for i in range(N_TEETH):
        xl_base, xr_base, xl_tip, xr_tip, ytip = tooth_edges(i)
        cx = (xl_tip + xr_tip) / 2.0
        rtip = (xr_tip - xl_tip) / 2.0
        pts += arc(cx, ytip, rtip, deg(180), deg(360), 16)[1:]    # rounded tooth tip
        if i < N_TEETH - 1:
            pts.append((xr_base, y_dome))                          # up tapered right side
            mid = i * PITCH + TOOTH_W + GAP_W / 2.0
            pts += arc(mid, y_dome, SLOT_R, deg(180), deg(0), 14)[1:]   # rounded slot top
            _, _, xl_tip_n, _, ytip_n = tooth_edges(i + 1)
            pts.append((xl_tip_n, ytip_n))                         # down next tapered side
        else:
            pts.append((W, H - TOP_CORNER_R))                      # up the right outer edge

    pts += arc(W - TOP_CORNER_R, H - TOP_CORNER_R, TOP_CORNER_R, deg(0),  deg(90),  20)[1:]
    pts.append((TOP_CORNER_R, H))                                  # top edge
    pts += arc(TOP_CORNER_R, H - TOP_CORNER_R, TOP_CORNER_R, deg(90), deg(180), 20)[1:]
    # closing edge back to (0, ytip0) is the straight left edge

    clean = []
    for p in pts:
        if not clean or abs(p[0] - clean[-1][0]) > 1e-6 or abs(p[1] - clean[-1][1]) > 1e-6:
            clean.append(p)
    if (len(clean) > 1 and abs(clean[0][0] - clean[-1][0]) < 1e-6
            and abs(clean[0][1] - clean[-1][1]) < 1e-6):
        clean.pop()
    return clean


def taper_tooth_thickness(bm):
    """Slice each tooth's free length with horizontal cuts and thin it from
    T (at the spine) down to TIP_THICK (at the tip), linearly over the whole
    length for a shallow, constant-slope gradient (rather than an eased
    S-curve that bunches the visible taper into the middle). Only the TOP
    face is lowered -- the bottom stays flat at z=0 so the part prints
    face-down with no overhang and needs no supports."""
    if TIP_THICK >= T:
        return
    for k in range(1, TAPER_CUTS):
        y_cut = Y_DOME * k / TAPER_CUTS
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0.0, y_cut, 0.0),
                                plane_no=(0.0, 1.0, 0.0),
                                clear_inner=False, clear_outer=False)
    for v in bm.verts:
        y = v.co.y
        if y < 0.0 or y > Y_DOME or v.co.z < T / 2.0:
            continue
        v.co.z = TIP_THICK + (T - TIP_THICK) * (y / Y_DOME)


def build_comb():
    pts = build_outline()
    print(f"  outline points: {len(pts)}")
    mesh = bpy.data.meshes.new("Comb")
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, 0.0)) for (x, y) in pts]
    face = bm.faces.new(verts)
    bm.normal_update()
    if face.normal.z < 0:
        face.normal_flip()
    res = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((0, 0, T)), verts=moved)
    taper_tooth_thickness(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Comb", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def soften_edges(obj):
    try:
        bpy.context.view_layer.objects.active = obj
        bev = obj.modifiers.new("EdgeRound", 'BEVEL')
        bev.width = EDGE_BEVEL
        bev.segments = BEVEL_SEGS
        bev.limit_method = 'ANGLE'
        bev.angle_limit = math.radians(30)
        bpy.ops.object.modifier_apply(modifier=bev.name)
        print("  edge bevel applied")
    except Exception as e:
        print("  edge bevel skipped:", e)


def build_star(name, cx, cy, cz, half_thick):
    """5-pointed star prism, point-up, centred at (cx, cy), spanning
    z=[cz-half_thick, cz+half_thick]."""
    pts2d = []
    for i in range(STAR_POINTS * 2):
        r = STAR_OUTER_R if i % 2 == 0 else STAR_INNER_R
        ang = math.pi / 2 + i * math.pi / STAR_POINTS
        pts2d.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, cz - half_thick)) for x, y in pts2d]
    face = bm.faces.new(verts)
    bm.normal_update()
    if face.normal.z < 0:
        face.normal_flip()
    res = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((0, 0, 2 * half_thick)), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def boolean_cut(comb, cutter):
    boo = comb.modifiers.new(cutter.name, 'BOOLEAN')
    boo.operation = 'DIFFERENCE'
    boo.solver = 'EXACT'
    boo.object = cutter
    bpy.ops.object.select_all(action='DESELECT')
    comb.select_set(True)
    bpy.context.view_layer.objects.active = comb
    bpy.ops.object.modifier_apply(modifier=boo.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def round_pixel_corners(txt, offset):
    """Softens the pixel font's sharp stair-step corners with a small vertex
    bevel -- keeps the blocky look but rounds the harshest tiny corners."""
    if offset <= 0:
        return
    bm = bmesh.new()
    bm.from_mesh(txt.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.bevel(bm, geom=list(bm.verts), offset=offset, offset_type='OFFSET',
                     segments=3, affect='VERTICES', clamp_overlap=True)
    bm.normal_update()
    bm.to_mesh(txt.data)
    bm.free()


def build_word(word, cz, mirror_x=False, size_scale=1.0):
    """Build one word, centred at x=W/2, embossed at the given z-centre.
    mirror_x flips it left-right (for a back face read via a page-turn flip).
    Returns (object, half_width)."""
    cur = bpy.data.curves.new(name="EmbossCurve", type='FONT')
    cur.body = word
    if EMBOSS_FONT and os.path.exists(EMBOSS_FONT):
        try:
            cur.font = bpy.data.fonts.load(EMBOSS_FONT)
        except Exception as e:
            print("  font load failed, using default:", e)
    cur.align_x = 'CENTER'
    cur.align_y = 'CENTER'
    cur.size = EMBOSS_SIZE * size_scale
    cur.extrude = 1.0                                  # 2 mm solid for the boolean
    txt = bpy.data.objects.new(f"EmbossText_{word}", cur)
    bpy.context.scene.collection.objects.link(txt)
    txt.location = (W / 2.0, EMBOSS_Y, cz)
    txt.scale.y = EMBOSS_HEIGHT_SCALE   # taller only -- width (and star spacing) unaffected
    if mirror_x:
        txt.scale.x = -1.0

    bpy.ops.object.select_all(action='DESELECT')
    txt.select_set(True)
    bpy.context.view_layer.objects.active = txt
    bpy.ops.object.convert(target='MESH')
    txt = bpy.context.view_layer.objects.active
    bpy.context.view_layer.update()
    round_pixel_corners(txt, EMBOSS_CORNER_ROUND)
    bpy.context.view_layer.update()
    return txt, txt.dimensions.x / 2.0


def emboss_word_on_face(comb, word, face):
    """face = 'top' or 'bottom'. The bottom word is pre-mirrored so it reads
    correctly once the comb is flipped like a page to see the back, and runs
    EMBOSS_BOTTOM_SCALE bigger since it has more spare room."""
    if face == 'top':
        cz = T + 1.0 - EMBOSS_DEPTH
        size_scale = 1.0
    else:
        cz = EMBOSS_DEPTH - 1.0   # mirror image of the top formula, anchored to z=0
        size_scale = EMBOSS_BOTTOM_SCALE
    txt, half_w = build_word(word, cz, mirror_x=(face == 'bottom'), size_scale=size_scale)
    boolean_cut(comb, txt)

    available = W / 2.0 - (STAR_EDGE_MARGIN + STAR_OUTER_R + WORD_GAP)
    print(f"  '{word}' on {face}: half-width={half_w:.2f}mm "
          f"(available {available:.2f}mm before the star holes)")
    if half_w > available:
        print(f"    WARNING: '{word}' may overlap the star holes -- reduce EMBOSS_SIZE")


def emboss_stars(comb):
    if STAR_OUTER_R <= 0:
        return
    if STAR_THROUGH:
        # full-thickness cut (+1mm buffer each side) -- a real hole, e.g. for a keyring
        star_cz, star_half_thick = T / 2.0, T / 2.0 + 1.0
    else:
        star_cz, star_half_thick = T + 1.0 - EMBOSS_DEPTH, 1.0   # shallow deboss into the top face
    for side, sign in (("L", -1.0), ("R", 1.0)):
        star_cx = STAR_EDGE_MARGIN if sign < 0 else (W - STAR_EDGE_MARGIN)
        star = build_star(f"EmbossStar{side}", star_cx, EMBOSS_Y, star_cz,
                           half_thick=star_half_thick)
        boolean_cut(comb, star)
    print(f"  stars at x={STAR_EDGE_MARGIN:.2f} and x={W - STAR_EDGE_MARGIN:.2f} "
          f"({'punched through' if STAR_THROUGH else 'embossed'}) -- shared by both faces")


def emboss_text(comb):
    if not (EMBOSS_WORD_TOP or EMBOSS_WORD_BOTTOM):
        return
    try:
        emboss_stars(comb)
        if EMBOSS_WORD_TOP:
            emboss_word_on_face(comb, EMBOSS_WORD_TOP, 'top')
        if EMBOSS_WORD_BOTTOM:
            emboss_word_on_face(comb, EMBOSS_WORD_BOTTOM, 'bottom')
    except Exception as e:
        print("  emboss skipped:", e)


def retriangulate(obj):
    """Boolean-cut faces (e.g. the big flat top/bottom around the star holes)
    can get tessellated into long, thin 'spoke' triangles by default -- flat,
    but prone to showing up as faint diagonal shading seams. Re-triangulate
    with the BEAUTY method for well-shaped triangles instead."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    # the triangulation of the very fine pixel-font geometry can leave a few
    # truly zero-area sliver faces -- harmless (no material/slicing impact)
    # but worth cleaning up at the source rather than leaving for a repair tool
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()


def center(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    obj.location = (0, 0, 0)


def export_stl(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    path = os.path.join(PRINT_DIR, f"{OUT_NAME}.stl")
    try:
        bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True,
                              global_scale=1.0, use_scene_unit=False, apply_modifiers=True)
        print("  STL ->", path)
    except Exception as e1:
        try:
            bpy.ops.export_mesh.stl(filepath=path, use_selection=True,
                                    global_scale=1.0, use_scene_unit=False)
            print("  STL (legacy) ->", path)
        except Exception as e2:
            print("  STL export FAILED:", e1, "|", e2)


def setup_render(obj):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960

    world = bpy.data.worlds.new("Backdrop")
    world.color = (0.58, 0.55, 0.50)
    scene.world = world

    sh = scene.display.shading
    sh.light = 'STUDIO'
    sh.show_shadows = True
    sh.shadow_intensity = 0.4
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.color_type = 'SINGLE'
    sh.single_color = (0.20, 0.20, 0.22)
    try:
        scene.view_settings.view_transform = 'Standard'
    except Exception:
        pass

    target = bpy.data.objects.new("Target", None)
    scene.collection.objects.link(target)
    target.location = (0, 4, 0)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 95.0
    cam = bpy.data.objects.new("Cam", cam_data)
    cam.location = (24, -66, 52)
    scene.collection.objects.link(cam)
    con = cam.constraints.new('TRACK_TO')
    con.target = target
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    scene.camera = cam

    scene.render.filepath = os.path.join(RENDER_DIR, f"{OUT_NAME}_preview.png")
    scene.render.image_settings.file_format = 'PNG'


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = build_comb()
    emboss_text(obj)
    soften_edges(obj)
    retriangulate(obj)
    center(obj)
    export_stl(obj)
    try:
        setup_render(obj)
        bpy.ops.render.render(write_still=True)
        print("  preview ->", os.path.join(RENDER_DIR, f"{OUT_NAME}_preview.png"))
    except Exception as e:
        print("  render skipped:", e)
    blend = os.path.join(OUT_DIR, f"{OUT_NAME}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    print("  blend ->", blend)
    print("=== done ===")


main()
