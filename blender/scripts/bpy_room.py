# The room shell per blender-brief.md: ~7 x 6.8 x 3.2 m, sky-blue walls with white
# board-and-batten wainscot to 1m, black/white checkerboard floor, a storefront window
# front-left, and the back-wall "Made to order" chalkboard menu board.
#
# Coordinate convention (matches room.ts / the brief's fixture table):
# the brief gives fixture positions as (x, y, z) in glTF/three.js Y-up metres, where
# y=0 is the floor anchor and z is depth into the room (negative = toward the back wall).
# Building here in Blender's Z-up space: Blender-X = brief-x, Blender-Z = brief-y (height),
# Blender-Y = brief-z (depth). So the back wall (brief z about -3.4) sits at Blender Y=-3.4,
# and the storefront (brief z about +3.4) sits at Blender Y=+3.4. Mapping z to +Y alone would
# mirror the room, so x is negated too: Blender-X = -brief-x. A half turn about Z at export then
# lands everything exactly on the brief's coordinates.
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import bmesh
import bpy_kit as k

ROOM_W, ROOM_D, ROOM_H = 7.0, 6.8, 3.2
WAINSCOT_H = 1.0
WALL_T = 0.12
X0, X1 = -ROOM_W / 2, ROOM_W / 2
Y0, Y1 = -ROOM_D / 2, ROOM_D / 2  # Y0 = back wall, Y1 = front/storefront wall


def _box(name, w, d, h, loc, mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (w, d, h)
    obj.location = loc
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        k.assign_material(obj, mat)
    return obj


def _wall_with_wainscot(name, origin, length, mat_upper, mat_lower, axis="x", battens=True):
    ox, oy, oz = origin
    parts = []
    upper_h = ROOM_H - WAINSCOT_H
    if axis == "x":
        d = WALL_T
        parts.append(_box(f"wall_{name}_upper", length, d, upper_h,
                           (ox, oy, WAINSCOT_H + upper_h / 2), mat_upper))
        parts.append(_box(f"wall_{name}_base", length, d, WAINSCOT_H,
                           (ox, oy, WAINSCOT_H / 2), mat_lower))
        if battens:
            n = max(2, int(length / 0.5))
            step = length / n
            x0 = ox - length / 2 + step / 2
            for i in range(n):
                bx = x0 + i * step
                parts.append(_box(f"wall_{name}_batten_{i}", 0.04, d + 0.02, WAINSCOT_H - 0.04,
                                   (bx, oy, WAINSCOT_H / 2), mat_lower))
    else:
        w = WALL_T
        parts.append(_box(f"wall_{name}_upper", w, length, upper_h,
                           (ox, oy, WAINSCOT_H + upper_h / 2), mat_upper))
        parts.append(_box(f"wall_{name}_base", w, length, WAINSCOT_H,
                           (ox, oy, WAINSCOT_H / 2), mat_lower))
        if battens:
            n = max(2, int(length / 0.5))
            step = length / n
            y0 = oy - length / 2 + step / 2
            for i in range(n):
                by = y0 + i * step
                parts.append(_box(f"wall_{name}_batten_{i}", w + 0.02, 0.04, WAINSCOT_H - 0.04,
                                   (ox, by, WAINSCOT_H / 2), mat_lower))
    return parts


def _front_wall_with_window(mat_upper, mat_lower, mat_glass):
    parts = []
    oy = Y1
    win_x0, win_x1 = 0.6, X1 - 0.1
    win_z0, win_z1 = 0.15, 2.6
    win_cx = (win_x0 + win_x1) / 2
    win_w = win_x1 - win_x0

    parts.append(_box("wall_front_sill", win_w, WALL_T, win_z0,
                       (win_cx, oy, win_z0 / 2), mat_lower))
    parts.append(_box("wall_front_header", win_w, WALL_T, ROOM_H - win_z1,
                       (win_cx, oy, win_z1 + (ROOM_H - win_z1) / 2), mat_upper))
    parts.append(_box("wall_front_glass", win_w - 0.06, 0.02, win_z1 - win_z0,
                       (win_cx, oy, (win_z0 + win_z1) / 2), mat_glass))
    fw = 0.06
    parts.append(_box("wall_front_frame_l", fw, WALL_T, win_z1 - win_z0,
                       (win_x0 + fw / 2, oy, (win_z0 + win_z1) / 2), mat_lower))
    parts.append(_box("wall_front_frame_r", fw, WALL_T, win_z1 - win_z0,
                       (win_x1 - fw / 2, oy, (win_z0 + win_z1) / 2), mat_lower))

    for i in range(1, 4):
        parts.append(_box(f"wall_front_mullion_{i}", 0.05, 0.07, win_z1 - win_z0,
                           (win_x0 + win_w * i / 4, oy, (win_z0 + win_z1) / 2), mat_lower))
    parts.append(_box("wall_front_transom", win_w, 0.07, 0.05, (win_cx, oy, 2.05), mat_lower))

    right_len = win_x0 - X0
    right_cx = X0 + right_len / 2
    upper_h = ROOM_H - WAINSCOT_H
    parts.append(_box("wall_front_right_upper", right_len, WALL_T, upper_h,
                       (right_cx, oy, WAINSCOT_H + upper_h / 2), mat_upper))
    parts.append(_box("wall_front_right_base", right_len, WALL_T, WAINSCOT_H,
                       (right_cx, oy, WAINSCOT_H / 2), mat_lower))
    return parts


def _image_plane(name, w, h, loc, axis, mat, flip=False):
    """A single flat quad with explicit 0-1 UVs (primitive_cube_add's default 6-face UV atlas
    crops a baked image to a sliver, so printed/painted elements use a real quad instead)."""
    ox, oy, oz = loc
    hw, hh = w / 2, h / 2
    bm = bmesh.new()
    # A flat quad's "reads correctly, not mirrored" UV orientation depends on which side it's
    # viewed from - the XZ and YZ planes have opposite handedness under a shared +Z "up", so
    # the swap-u condition is inverted between the two axes (derived by cross product, then
    # checked against a render): axis x needs a U swap exactly when NOT flipped; axis y needs
    # it exactly when flipped.
    if axis == "x":  # quad in the XZ plane; default (flip=False) normal faces +Y
        v00 = bm.verts.new((ox - hw, oy, oz - hh))
        v10 = bm.verts.new((ox + hw, oy, oz - hh))
        v11 = bm.verts.new((ox + hw, oy, oz + hh))
        v01 = bm.verts.new((ox - hw, oy, oz + hh))
        face = bm.faces.new((v00, v01, v11, v10))
        swap_u = not flip
    else:  # axis == "y": quad in the YZ plane; default (flip=False) normal faces +X
        v00 = bm.verts.new((ox, oy - hw, oz - hh))
        v10 = bm.verts.new((ox, oy + hw, oz - hh))
        v11 = bm.verts.new((ox, oy + hw, oz + hh))
        v01 = bm.verts.new((ox, oy - hw, oz + hh))
        face = bm.faces.new((v00, v10, v11, v01))
        swap_u = flip
    if flip:
        bmesh.ops.reverse_faces(bm, faces=[face])
    uv_layer = bm.loops.layers.uv.new()
    if swap_u:
        uv_of = {v10: (0, 0), v00: (1, 0), v01: (1, 1), v11: (0, 1)}
    else:
        uv_of = {v00: (0, 0), v10: (1, 0), v11: (1, 1), v01: (0, 1)}
    for loop in face.loops:
        loop[uv_layer].uv = uv_of[loop.vert]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = k.new_object(me, name)
    k.assign_material(obj, mat)
    return obj


def _framed_panel(name, size, origin, wall_axis, img_path, mat_frame, frame_w=0.04, thickness=0.04):
    """A solid backing slab (no hole - it's a mat/border, not a hollow ring) with the printed
    panel mounted proud of its front face, so the panel is never buried inside the backing."""
    ox, oy, oz = origin
    w, h = size
    parts = []
    mat_panel = k.mat_image(f"{name}_tex", img_path, roughness=0.75)
    if wall_axis == "x":
        sign = -1 if oy < 0 else 1
        frame = _box(f"{name}_frame", w + frame_w * 2, thickness, h + frame_w * 2,
                     (ox, oy - sign * thickness / 2, oz), mat_frame)
        panel_y = oy - sign * (thickness + 0.004)
        panel = _image_plane(f"{name}_panel", w, h, (ox, panel_y, oz), "x", mat_panel,
                              flip=(sign > 0))
        parts += [frame, panel]
    else:
        sign = -1 if ox < 0 else 1
        frame = _box(f"{name}_frame", thickness, w + frame_w * 2, h + frame_w * 2,
                     (ox - sign * thickness / 2, oy, oz), mat_frame)
        panel_x = ox - sign * (thickness + 0.004)
        panel = _image_plane(f"{name}_panel", w, h, (panel_x, oy, oz), "y", mat_panel,
                              flip=(sign > 0))
        parts += [frame, panel]
    return parts


def build_room(menu_board_img=None, order_sign_img=None):
    parts = []
    mat_sky = k.mat_paint("WallSkyBlue", "#A8D2E2", roughness=0.6)
    mat_white = k.mat_paint("WallWhite", "#f0ede4", roughness=0.42)
    mat_ceiling = k.mat_paint("Ceiling", "#efece3", roughness=0.85)
    mat_floor = k.mat_checker_floor("FloorChecker", tile_size=0.3)
    mat_frame = k.mat_simple("WoodFrame", "#6b4a30", roughness=0.45)
    mat_glass_window = k.mat_glass("StorefrontGlass")

    floor = _box("room_floor", ROOM_W, ROOM_D, 0.04, (0, 0, -0.02), mat_floor)
    parts.append(floor)
    ceiling = _box("room_ceiling", ROOM_W, ROOM_D, 0.04, (0, 0, ROOM_H + 0.02), mat_ceiling)
    parts.append(ceiling)

    parts += _wall_with_wainscot("back", (0, Y0, 0), ROOM_W, mat_sky, mat_white, axis="x")
    parts += _wall_with_wainscot("left", (X0, 0, 0), ROOM_D, mat_sky, mat_white, axis="y")
    parts += _wall_with_wainscot("right", (X1, 0, 0), ROOM_D, mat_sky, mat_white, axis="y")
    parts += _front_wall_with_window(mat_sky, mat_white, mat_glass_window)

    back_wall_face = Y0 + WALL_T / 2  # inner (room-facing) surface, not the wall's centerline
    if menu_board_img:
        parts += _framed_panel("menu_board", (1.25, 0.83), (-0.3, back_wall_face, 2.05), "x",
                                menu_board_img, mat_frame)
    if order_sign_img:
        parts += _framed_panel("order_sign", (0.5, 0.25), (-2.3, back_wall_face, 1.7), "x",
                                order_sign_img, mat_frame, frame_w=0.02)

    return parts
