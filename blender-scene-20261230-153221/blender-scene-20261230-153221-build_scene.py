"""Cymatics Study No. 12 -- procedural Blender scene.

Rebuilds the whole scene from scratch on every run.
Run inside Blender with:  ns = {'MODE': 'preview'}; exec(open('/work/build_scene.py').read(), ns)
"""
import bpy, bmesh, os, math, time
import numpy as np
from mathutils import Vector, Euler

MODE = globals().get('MODE', 'preview')
WORK = '/work'
RENDERS = os.path.join(WORK, 'renders')
os.makedirs(RENDERS, exist_ok=True)
T0 = time.time()
LOG = {}

# ----------------------------------------------------------------------------
# reset
# ----------------------------------------------------------------------------
bpy.ops.wm.read_homefile(use_empty=True)
scene = bpy.context.scene
col_spec = bpy.data.collections.new('Specimen')
col_stage = bpy.data.collections.new('Stage')
scene.collection.children.link(col_spec)
scene.collection.children.link(col_stage)

# ----------------------------------------------------------------------------
# materials
# ----------------------------------------------------------------------------
def set_in(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value = value

def principled(name, base, rough, metallic=0.0, coat=0.0, coat_rough=0.03,
               transmission=0.0, ior=1.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    set_in(b, 'Base Color', (*base, 1.0))
    set_in(b, 'Roughness', rough)
    set_in(b, 'Metallic', metallic)
    set_in(b, 'Coat Weight', coat)
    set_in(b, 'Coat Roughness', coat_rough)
    set_in(b, 'Transmission Weight', transmission)
    set_in(b, 'IOR', ior)
    return m

def emission(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    set_in(em, 'Color', (*color, 1.0))
    set_in(em, 'Strength', strength)
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m

MAT_CORAL = principled('Glaze_Coral', (0.62, 0.10, 0.03), 0.28, coat=0.6, coat_rough=0.05)
MAT_BLUE = principled('Glaze_Cobalt', (0.012, 0.085, 0.42), 0.10, coat=1.0, coat_rough=0.02)
MAT_GOLD = principled('Metal_Gold', (1.0, 0.72, 0.28), 0.2, metallic=1.0)
MAT_STONE = principled('Stone_Charcoal', (0.025, 0.025, 0.03), 0.45)
MAT_FROST = principled('Acrylic_Frost', (0.72, 0.95, 0.95), 0.30, coat=0.6,
                       transmission=0.9, ior=1.49)

def gradient_emission(name, c_bottom, c_top, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])          # object Z -> ramp
    nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    ramp.color_ramp.elements[0].color = (*c_bottom, 1.0)
    ramp.color_ramp.elements[1].color = (*c_top, 1.0)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[1].position = 1.0
    set_in(em, 'Strength', strength)
    return m

MAT_BACKLIT = gradient_emission('Backlight_Teal', (0.03, 0.55, 0.62), (0.015, 0.06, 0.22), 1.6)

# ----------------------------------------------------------------------------
# mesh helpers
# ----------------------------------------------------------------------------
def new_mesh_obj(name, bm, mat, coll, smooth=False, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    coll.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob

def bm_prim(fn, **kw):
    bm = bmesh.new()
    fn(bm, **kw)
    return bm

# ----------------------------------------------------------------------------
# spherical harmonic specimen:  r = 1 + a * P_l^m(cos lat) * cos(m lon)
# (normalised so the radial modulation peaks at amplitude a)
# ----------------------------------------------------------------------------
def harmonic_radius(l, m, a):
    leg = np.polynomial.legendre.Legendre.basis(l).deriv(m).coef  # d^m/dx^m P_l
    legf = np.polynomial.legendre.Legendre(leg)
    xs = np.linspace(-1, 1, 2001)
    pmax = np.max(np.abs(np.polynomial.legendre.legval(xs, legf.coef) * (1 - xs * xs) ** (m / 2)))

    def radial(lat, lon):
        x = np.cos(lat)
        p = np.polynomial.legendre.legval(x, legf.coef) * (1 - x * x) ** (m / 2) * (-1) ** m
        return 1.0 + a * (p / pmax) * np.cos(m * lon)
    return radial

def make_chladni_solid(name, l, m, a, mat, capmat, coll, nu=192, nv=96,
                       loc=(0, 0, 0), rot_z=0.0, cut_octant=True):
    """Watertight solid.  If cut_octant, the octant x,y,z > 0 is removed and
    the three flat cut faces are capped (a quarter-disc fan on each plane)."""
    radial = harmonic_radius(l, m, a)
    lon = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    lat = np.linspace(0, np.pi, nv + 1)
    LON, LAT = np.meshgrid(lon, lat)
    R = radial(LAT, LON)
    X = R * np.sin(LAT) * np.cos(LON)
    Y = R * np.sin(LAT) * np.sin(LON)
    Z = R * np.cos(LAT)
    verts = np.stack([X, Y, Z], -1).reshape(-1, 3)
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    grid = [vs[i * nu:(i + 1) * nu] for i in range(nv + 1)]
    j0, j1 = 0, nu // 4          # lon indices for 0 .. pi/2
    i1 = nv // 2                 # lat index for pi/2
    for i in range(nv):
        for j in range(nu):
            if cut_octant and i < i1 and j0 <= j < j1:
                continue
            j2 = (j + 1) % nu
            f = bm.faces.new([grid[i][j], grid[i][j2], grid[i + 1][j2], grid[i + 1][j]])
            f.smooth = True
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    if cut_octant:
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context='VERTS')

    def build_caps(bm):
        # boundary edges of the removed octant, grouped into the three planes
        bm.edges.ensure_lookup_table()
        boundary = [e for e in bm.edges if len(e.link_faces) == 1]
        if not boundary:
            return
        origin = bm.verts.new((0, 0, 0))
        for axis, test in (('y0', lambda v: abs(v.co.y) < 1e-6 and v.co.x > 1e-6 and v.co.z >= -1e-6),
                           ('x0', lambda v: abs(v.co.x) < 1e-6 and v.co.y > 1e-6 and v.co.z >= -1e-6),
                           ('z0', lambda v: abs(v.co.z) < 1e-6 and v.co.x > 1e-6 and v.co.y >= -1e-6)):
            seq = []
            for e in boundary:
                a_, b_ = e.verts
                if test(a_) and test(b_):
                    seq.append(a_)
                    seq.append(b_)
            if not seq:
                continue
            def key(v):
                if axis == 'y0':
                    return math.atan2(v.co.z, v.co.x)
                if axis == 'x0':
                    return math.atan2(v.co.z, v.co.y)
                return math.atan2(v.co.y, v.co.x)
            ring = sorted(set(seq), key=key)
            for a_, b_ in zip(ring[:-1], ring[1:]):
                f = bm.faces.new([origin, a_, b_])
                f.smooth = False
                f.material_index = 1
        bm.verts.ensure_lookup_table()

    if cut_octant:
        build_caps(bm)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = new_mesh_obj(name, bm, mat, coll, smooth=False, loc=loc)
    ob.data.materials.append(capmat)
    ob.rotation_euler = (0, 0, rot_z)
    return ob

def make_chladni_wedge(name, l, m, a, mat, capmat, coll, nu=64, nv=32):
    """The removed octant as a solid wedge with three flat cut faces."""
    radial = harmonic_radius(l, m, a)
    lon = np.linspace(0, np.pi / 2, nu + 1)
    lat = np.linspace(0, np.pi / 2, nv + 1)
    LON, LAT = np.meshgrid(lon, lat)
    R = radial(LAT, LON)
    X = R * np.sin(LAT) * np.cos(LON)
    Y = R * np.sin(LAT) * np.sin(LON)
    Z = R * np.cos(LAT)
    verts = np.stack([X, Y, Z], -1).reshape(-1, 3)
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    grid = [vs[i * (nu + 1):(i + 1) * (nu + 1)] for i in range(nv + 1)]
    for i in range(nv):
        for j in range(nu):
            f = bm.faces.new([grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]])
            f.smooth = True
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bm.verts.ensure_lookup_table()
    origin = bm.verts.new((0, 0, 0))

    def v_at(x, y, z):
        target = Vector((x, y, z))
        return min((v for v in bm.verts if v.co.length > 0.2),
                   key=lambda v: (v.co - target).length_squared)

    # flat faces: meridian lon=0 (plane y=0), meridian lon=pi/2 (plane x=0),
    # equator lat=pi/2 (plane z=0)
    arcs = [
        [v_at(X[i, 0], Y[i, 0], Z[i, 0]) for i in range(nv + 1)],    # lon = 0
        [v_at(X[i, nu], Y[i, nu], Z[i, nu]) for i in range(nv + 1)], # lon = pi/2
        [v_at(X[nv, j], Y[nv, j], Z[nv, j]) for j in range(nu + 1)], # lat = pi/2
    ]
    for arc in arcs:
        for a_, b_ in zip(arc[:-1], arc[1:]):
            f = bm.faces.new([origin, a_, b_])
            f.smooth = False
            f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = new_mesh_obj(name, bm, mat, coll, smooth=False)
    ob.data.materials.append(capmat)
    return ob

# ----------------------------------------------------------------------------
# dodecahedron shell plates (bowl): 12 curved pentagons lifted off the sphere
# ----------------------------------------------------------------------------
def dodecahedron_faces():
    """12 faces as (unit normal, 5 unit corner directions)."""
    p = (1 + 5 ** 0.5) / 2
    q = 1 / p
    verts = [Vector((sx, sy, sz)) for sx in (1, -1) for sy in (1, -1) for sz in (1, -1)]
    for s1 in (1, -1):
        for s2 in (1, -1):
            verts += [Vector((0, s1 * q, s2 * p)), Vector((s1 * q, s2 * p, 0)),
                      Vector((s2 * p, 0, s1 * q))]
    normals = [Vector(v) for v in
               [(0, 1, p), (0, -1, p), (0, 1, -p), (0, -1, -p),
                (1, p, 0), (-1, p, 0), (1, -p, 0), (-1, -p, 0),
                (p, 0, 1), (-p, 0, 1), (p, 0, -1), (-p, 0, -1)]]
    faces = []
    for n in normals:
        n = n.normalized()
        corners = sorted(verts, key=lambda v: -v.dot(n))[:5]
        c0 = corners[0] - n * corners[0].dot(n)
        u = c0.normalized()
        w = n.cross(u)
        corners.sort(key=lambda v: math.atan2((v - n * v.dot(n)).dot(w),
                                              (v - n * v.dot(n)).dot(u)))
        faces.append((n, [c.normalized() for c in corners]))
    return faces

def make_bowl_shard(name, n, corners, R_out, thick, gap, lift, mat, coll,
                    center, seg=8, shrink=0.045):
    """Curved pentagonal plate on a sphere of radius R_out around `center`."""
    pts = []
    for i in range(5):
        a_, b_ = corners[i], corners[(i + 1) % 5]
        for k in range(seg):
            t = k / seg
            # slerp between the two pentagon corners
            ang = math.acos(max(-1.0, min(1.0, a_.dot(b_))))
            d = (math.sin((1 - t) * ang) * a_ + math.sin(t * ang) * b_) / math.sin(ang)
            d = (d.normalized() * (1 - shrink) + n * shrink).normalized()
            pts.append(d)
    bm = bmesh.new()
    top = [bm.verts.new(center + d * (R_out - gap)) for d in pts]
    bot = [bm.verts.new(center + d * (R_out - gap - thick)) for d in pts]
    apex_t = bm.verts.new(center + n * (R_out - gap))
    apex_b = bm.verts.new(center + n * (R_out - gap - thick))
    N = len(pts)
    for k in range(N):
        k2 = (k + 1) % N
        bm.faces.new([apex_t, top[k], top[k2]])
        bm.faces.new([apex_b, bot[k2], bot[k]])
        bm.faces.new([top[k], bot[k], bot[k2], top[k2]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for v in bm.verts:
        v.co += n * lift
    ob = new_mesh_obj(name, bm, mat, coll, smooth=False)
    return ob

# ----------------------------------------------------------------------------
# lathe bowl
# ----------------------------------------------------------------------------
def make_bowl(name, profile, mat, coll, seg=96, loc=(0, 0, 0)):
    """profile: list of (radius, z) from the rim, down the outside, around the
    foot and up the inside.  Closed with a rim bridge."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg),
                                    r * math.sin(2 * math.pi * k / seg), z))
                      for k in range(seg)])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new([a[k], a[k2], b[k2], b[k]])
    # close rim: last ring back to first
    a, b = rings[-1], rings[0]
    for k in range(seg):
        k2 = (k + 1) % seg
        bm.faces.new([a[k], a[k2], b[k2], b[k]])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_mesh_obj(name, bm, mat, coll, smooth=True, loc=loc)

BOWL_PROFILE = [
    (0.86, 0.235), (0.86, 0.255), (0.82, 0.27), (0.78, 0.33), (0.72, 0.41),
    (0.64, 0.49), (0.55, 0.56), (0.44, 0.61), (0.32, 0.64), (0.22, 0.655),
    (0.15, 0.662), (0.15, 0.600), (0.20, 0.575), (0.29, 0.545), (0.39, 0.50),
    (0.48, 0.44), (0.57, 0.36), (0.64, 0.28), (0.68, 0.21), (0.70, 0.16),
    (0.70, 0.142), (0.72, 0.120), (0.80, 0.120), (0.88, 0.165), (0.885, 0.19),
    (0.885, 0.215), (0.86, 0.235),
]

# ----------------------------------------------------------------------------
# Specimen A: whole Y_5^4 sphere inside an exploded dodecahedron shell bowl
# ----------------------------------------------------------------------------
L_MODE, M_MODE, AMP = 5, 4, 0.075
SPEC_A = (0.0, 1.05, 1.08)
specA = make_chladni_solid('Specimen_A', L_MODE, M_MODE, AMP, MAT_CORAL, MAT_GOLD,
                           col_spec, nu=192, nv=96, loc=SPEC_A, rot_z=0.35,
                           cut_octant=False)
LOG['specA_polys'] = len(specA.data.polygons)

dod_faces = dodecahedron_faces()
LOG['dodeca_faces'] = len(dod_faces)
for k, (n, corners) in enumerate(dod_faces):
    if n.z > -0.1:        # four lowest faces only: a clean cradle under the sphere
        continue
    make_bowl_shard('Bowl_Plate_%02d' % k, n, corners, R_out=1.19, thick=0.055,
                    gap=0.035, lift=0.035, mat=MAT_BLUE, coll=col_spec,
                    center=Vector(SPEC_A), shrink=0.025)

# ----------------------------------------------------------------------------
# Specimen B: cutaway sphere, gold caps, wedge lifted out
# ----------------------------------------------------------------------------
ROT_B = math.pi + 0.55
SPEC_B = (2.35, 0.95, 1.17)
specB = make_chladni_solid('Specimen_B', L_MODE, M_MODE, AMP, MAT_CORAL, MAT_GOLD,
                           col_spec, nu=128, nv=64, loc=SPEC_B, rot_z=ROT_B,
                           cut_octant=True)
wedge = make_chladni_wedge('Wedge', L_MODE, M_MODE, AMP, MAT_CORAL, MAT_GOLD,
                           col_spec, nu=56, nv=28)
gap_world = (Euler((0, 0, ROT_B)).to_matrix() @ Vector((0.95, 0.55, 1.35)).normalized())
wedge.location = Vector(SPEC_B) + gap_world * 0.92
wedge.rotation_euler = (0.25, -0.2, ROT_B - 0.55)
LOG['specB_polys'] = len(specB.data.polygons)
LOG['wedge_polys'] = len(wedge.data.polygons)

def make_cylinder(name, radius, depth, mat, coll, loc, vertices=96, smooth=True):
    bm = bm_prim(bmesh.ops.create_cone, cap_ends=True, cap_tris=False,
                 segments=vertices, radius1=radius, radius2=radius, depth=depth)
    return new_mesh_obj(name, bm, mat, coll, smooth=smooth, loc=loc)

# ----------------------------------------------------------------------------
# pedestals
# ----------------------------------------------------------------------------
make_cylinder('Pedestal_Grand', 1.25, 0.12, MAT_STONE, col_stage, (SPEC_A[0], SPEC_A[1], 0.06))
make_cylinder('Brass_Inlay_A', 1.15, 0.025, MAT_GOLD, col_stage, (SPEC_A[0], SPEC_A[1], 0.1325))
make_cylinder('Pedestal_B', 0.74, 0.14, MAT_STONE, col_stage, (SPEC_B[0], SPEC_B[1], 0.07))
make_cylinder('Brass_Stand_B', 0.62, 0.03, MAT_GOLD, col_stage, (SPEC_B[0], SPEC_B[1], 0.155))

# ----------------------------------------------------------------------------
# wave sheet: frosted standing-wave acrylic + backlight
# ----------------------------------------------------------------------------
def make_wave_sheet(name, w=4.4, d=2.7, t=0.05, amp=0.17, kx=1.5, ky=1.0,
                    nu=200, nv=130, loc=(0.95, 2.65, 2.32), rx=math.radians(6)):
    bm = bmesh.new()
    xs = np.linspace(-w / 2, w / 2, nu)
    ys = np.linspace(-d / 2, d / 2, nv)
    top, bot = [], []
    for y in ys:
        rt, rb = [], []
        for x in xs:
            z = amp * (math.cos(kx * math.pi * 2 * x / w) *
                       math.cos(ky * math.pi * 2 * y / d))
            rt.append(bm.verts.new((x, y, t / 2 + z)))
            rb.append(bm.verts.new((x, y, -t / 2 + z)))
        top.append(rt); bot.append(rb)
    for i in range(nv - 1):
        for j in range(nu - 1):
            bm.faces.new([top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]])
            bm.faces.new([bot[i][j], bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j]])
    # side walls
    for j in range(nu - 1):
        bm.faces.new([top[0][j], top[0][j + 1], bot[0][j + 1], bot[0][j]])
        bm.faces.new([top[nv - 1][j], bot[nv - 1][j], bot[nv - 1][j + 1], top[nv - 1][j + 1]])
    for i in range(nv - 1):
        bm.faces.new([top[i][0], bot[i][0], bot[i + 1][0], top[i + 1][0]])
        bm.faces.new([top[i][nu - 1], top[i + 1][nu - 1], bot[i + 1][nu - 1], bot[i][nu - 1]])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = new_mesh_obj(name, bm, MAT_FROST, col_stage, smooth=True, loc=loc)
    ob.rotation_euler = (rx, 0, 0)
    return ob

sheet = make_wave_sheet('Wave_Sheet')

# backlight panel: vertical glowing plane behind the sheet
bm = bmesh.new()
w2, h2 = 6.0, 3.6
vs = [bm.verts.new(p) for p in [(-w2 / 2, 0, -h2 / 2), (w2 / 2, 0, -h2 / 2),
                                (w2 / 2, 0, h2 / 2), (-w2 / 2, 0, h2 / 2)]]
bm.faces.new(vs)
back = new_mesh_obj('Backlight_Panel', bm, MAT_BACKLIT, col_stage, smooth=False,
                    loc=(0.95, 3.70, 1.75))
back.rotation_euler = (0, 0, 0)

# ----------------------------------------------------------------------------
# floor / backdrop
# ----------------------------------------------------------------------------
MAT_FLOOR = principled('Floor_Studio', (0.028, 0.03, 0.04), 0.42)
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=14.0)
floor = new_mesh_obj('Floor', bm, MAT_FLOOR, col_stage)

# ----------------------------------------------------------------------------
# lights
# ----------------------------------------------------------------------------
def area_light(name, loc, target, size, energy, color=(1, 1, 1), size_y=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.color = color
    ld.size = size
    if size_y is not None:
        ld.shape = 'RECTANGLE'
        ld.size_y = size_y
    ob = bpy.data.objects.new(name, ld)
    col_stage.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob

area_light('Key', (-4.2, -4.6, 4.4), (0.6, 0.8, 1.2), 3.2, 1100.0, (1.0, 0.96, 0.90))
area_light('Fill', (6.0, -3.6, 2.8), (1.0, 0.9, 1.2), 4.5, 180.0, (0.80, 0.90, 1.0))
area_light('Rim', (1.5, 4.4, 4.6), (0.8, 0.9, 1.3), 2.0, 500.0, (1.0, 0.86, 0.75))

# ----------------------------------------------------------------------------
# camera
# ----------------------------------------------------------------------------
cam_d = bpy.data.cameras.new('Camera')
cam_d.lens = 42
cam_d.sensor_width = 36
cam = bpy.data.objects.new('Camera', cam_d)
col_stage.objects.link(cam)
cam.location = (0.75, -9.0, 2.75)
target = Vector((0.95, 1.15, 1.22))
cam.rotation_euler = (target - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam

# ----------------------------------------------------------------------------
# world, render settings
# ----------------------------------------------------------------------------
world = bpy.data.worlds.new('World')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.035, 0.04, 0.055, 1.0)
bg.inputs['Strength'].default_value = 1.0

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 96 if MODE != 'final' else 256
scene.cycles.use_denoising = True
scene.cycles.adaptive_threshold = 0.02
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e:
    LOG['look_err'] = str(e)
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 50 if MODE != 'final' else 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.join(RENDERS, 'scene.png')

# ----------------------------------------------------------------------------
# save + render
# ----------------------------------------------------------------------------
LOG['build_seconds'] = round(time.time() - T0, 1)
LOG['objects'] = len(bpy.data.objects)
LOG['mode'] = MODE

if MODE != 'norender':
    outdir = RENDERS if MODE == 'final' else os.path.join(WORK, 'wip')
    os.makedirs(outdir, exist_ok=True)
    scene.render.filepath = os.path.join(outdir, 'scene.png')
    t = time.time()
    bpy.ops.render.render(write_still=True)
    LOG['render_seconds'] = round(time.time() - t, 1)

if MODE == 'final':
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'scene.blend'))
    bpy.ops.object.select_all(action='DESELECT')
    for ob in col_spec.objects:
        ob.select_set(True)
    bpy.ops.wm.stl_export(filepath=os.path.join(RENDERS, 'scene.stl'),
                          export_selected_objects=True, global_scale=0.04,
                          use_scene_unit=False, ascii_format=False)
    LOG['stl'] = os.path.getsize(os.path.join(RENDERS, 'scene.stl'))

result = LOG
