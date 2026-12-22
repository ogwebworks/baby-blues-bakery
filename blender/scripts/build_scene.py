"""Master scene assembly: every fixture at its brief-specified position, plus lighting
and the 6 named reference cameras. Importable (build_full_scene()) for the export step,
and runnable directly for lighting/composition test renders.

Coordinate convention: brief gives fixture (x,y,z) in glTF/three.js Y-up (y=height,
z=depth, negative=toward back wall). Building here in Blender Z-up:
  Blender-X = -brief-x (without the sign flip the room comes out mirrored), Blender-Y = brief-z (depth), Blender-Z = brief-y (height).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import bpy_kit as k
import bpy_room as room
import bpy_fridge as fridge
import bpy_cabinet as cabinet
import bpy_products as products
from bpy_catalog import CAKE_CATALOG
import bpy_props as props
import bpy_props2 as props2
import bpy_food as food

ROOT = os.path.join(os.path.dirname(__file__), "..")
TEX_DIR = os.path.join(ROOT, "assets", "textures")
POLYHAVEN = os.path.join(ROOT, "assets", "polyhaven")


def _group(name, parts, loc=(0.0, 0.0, 0.0), rot_z=0.0):
    empty = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(empty)
    empty.location = loc
    empty.rotation_euler = (0, 0, rot_z)
    for o in parts:
        if o.parent is None:
            o.parent = empty
    return empty


def _pendant_lamp(name, loc):
    x, y, z = loc
    mat_white = k.mat_simple(f"{name}_mat", "#f5f2ea", roughness=0.4)
    mat_dark = k.mat_simple(f"{name}_dark", "#2a2a2a", roughness=0.5)
    # open-bottomed shade: a capped cone sealed the light inside itself
    shade = k.lathe(f"{name}_shade", [(0.14, -0.10), (0.136, -0.094), (0.03, 0.06), (0, 0.062)], n=64)
    shade.location = loc
    solid = shade.modifiers.new("Solidify", "SOLIDIFY")
    solid.thickness = 0.003
    k.assign_material(shade, mat_white)

    bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=3.2 - z - 0.05, location=(x, y, (3.2 + z + 0.05) / 2))
    k.assign_material(bpy.context.active_object, mat_dark)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.028, location=(x, y, z - 0.055))
    bulb = bpy.context.active_object
    bulb.name = f"{name}_bulb"
    bpy.ops.object.shade_smooth()
    k.assign_material(bulb, k.mat_emissive(f"{name}_bulbmat", "#ffd9a6", strength=12.0))
    bulb.visible_shadow = False

    light_data = bpy.data.lights.new(f"{name}_light", "POINT")
    light_data.energy = 45
    light_data.color = (1.0, 0.76, 0.52)
    light_data.shadow_soft_size = 0.028
    light_obj = bpy.data.objects.new(f"{name}_light", light_data)
    light_obj.location = (x, y, z - 0.055)
    light_obj.visible_camera = False
    # skips the harsh direct sparkle only; turning visible_diffuse off would switch the lamp off
    light_obj.visible_glossy = False
    bpy.context.collection.objects.link(light_obj)


def setup_world_and_sun():
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    env_tex = nt.nodes.new("ShaderNodeTexEnvironment")
    env_tex.image = bpy.data.images.load(
        os.path.join(POLYHAVEN, "overcast_soil_puresky", "overcast_soil_puresky_2k.hdr"))
    nt.links.new(env_tex.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 2.0
    bpy.context.scene.world = world

    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = 24.0
    sun_data.angle = math.radians(1.5)
    sun_data.color = (1.0, 0.90, 0.76)
    sun = bpy.data.objects.new("Sun", sun_data)
    # travels in through the storefront window (+X, +Y) toward the back wall
    sun.rotation_euler = (math.radians(71), 0, math.radians(155))
    bpy.context.collection.objects.link(sun)

    # the window's sky glow, sampled directly so interiors come out clean
    data = bpy.data.lights.new("WindowPortal", "AREA")
    data.shape, data.size, data.size_y = "RECTANGLE", 2.7, 2.4
    data.cycles.is_portal = True
    portal = bpy.data.objects.new("WindowPortal", data)
    portal.location = (2.0, room.Y1 - 0.02, 1.38)
    portal.rotation_euler = (math.radians(-90), 0, 0)
    bpy.context.collection.objects.link(portal)


def build_pendant_lamps():
    for name, loc in [("pendant_1", (2.05, -2.0, 2.55)), ("pendant_2", (-0.3, -1.75, 2.55)),
                      ("pendant_3", (-2.55, -1.95, 2.55)), ("pendant_4", (1.3, -1.0, 2.55))]:
        _pendant_lamp(name, loc)


def soften_edges():
    """Real edges are never razor sharp: a 1.5 mm bevel on every plain box catches a highlight."""
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.modifiers and len(o.data.vertices) == 8 and len(o.data.polygons) == 6:
            k.add_bevel(o, width=min(0.0015, min(o.dimensions) * 0.2), segments=2)


def build_full_scene(cakes=True):
    food.reset()
    k._variants.clear()
    menu_img = os.path.join(TEX_DIR, "menu_board.png")
    order_img = os.path.join(TEX_DIR, "order_sign.png")
    room.build_room(menu_board_img=menu_img, order_sign_img=order_img)

    fridge.build_fridge(origin=(2.05, -2.85, 0))
    fridge.build_and_place_stock(origin=(2.05, -2.85, 0))

    cab_origin = (-0.3, -2.75, 0)
    cabinet.build_cabinet(origin=cab_origin)
    if cakes:
        cabinet.place_catalog(products.build_catalog(CAKE_CATALOG), origin=cab_origin)
    cabinet.build_cabinet_top_items(origin=cab_origin)

    counter_parts = props2.build_counter()
    _group("counter_grp", counter_parts, loc=(-2.55, -2.6, 0))
    # stand-in on the turntable for stills; the website swaps in the visitor's own design
    cake = props2._import_polyhaven("strawberry_chocolate_cake", "strawberry_chocolate_cake_2k.gltf", "design_standin")
    _group("design_standin_grp", cake, loc=(-2.55, -2.6, 0.988), rot_z=3.9)

    shelf_parts = props2.build_wall_shelving()
    _group("shelving_grp", shelf_parts, loc=(-3.25, -1.2, 0), rot_z=math.radians(-90))

    stand_parts = props2.build_cupcake_stand()
    _group("stand_grp", stand_parts, loc=(1.3, -1.55, 0))

    back_wall_face = room.Y0 + room.WALL_T / 2
    left_wall_face = room.X1 - room.WALL_T / 2  # the viewer's left

    clock_parts = props.build_clock()
    _group("clock_grp", clock_parts, loc=(2.05, back_wall_face, 2.3))

    mat_frame = k.mat_simple("PaintingFrame", "#5c4632", roughness=0.5)
    p1 = props.build_painting("painting_1", 0.5, 0.64, "#7fb0c0", "#e8a988", mat_frame, wall_axis="x")
    _group("painting1_grp", p1, loc=(0.95, back_wall_face, 1.9))
    p2 = props.build_painting("painting_2", 0.4, 0.4, "#b58bb8", "#a9cfae", mat_frame, wall_axis="x")
    _group("painting2_grp", p2, loc=(-1.5, back_wall_face, 1.9))
    p3 = props.build_painting("painting_3", 0.4, 0.54, "#d9a066", "#9fc3d6", mat_frame, wall_axis="y")
    _group("painting3_grp", p3, loc=(left_wall_face, -1.2, 1.8), rot_z=math.pi)

    plant = props2._import_polyhaven("potted_plant_02", "potted_plant_02_2k.gltf", "plant", scale=0.75)
    _group("plant_grp", plant, loc=(3.1, -2.95, 0))

    build_pendant_lamps()
    setup_world_and_sun()
    soften_edges()


# name, position, look-at, focal length, point kept in focus (the products, not the wall behind)
CAMERAS = [
    ("CAM_0_room", (-0.5, 2.9, 1.62), (-0.1, -2.6, 1.0), 26, (-0.3, -2.4, 1.0)),
    ("CAM_1_fridge_top", (1.95, -1.1, 1.55), (2.05, -2.85, 1.4), 35, (2.05, -2.68, 1.4)),
    ("CAM_2_fridge_low", (2.0, -1.7, 0.98), (2.05, -2.85, 0.66), 33, (2.05, -2.68, 0.7)),
    ("CAM_3_cakewall", (-0.3, -0.55, 1.05), (-0.3, -2.75, 0.78), 25, (-0.3, -2.6, 0.78)),
    ("CAM_4_menu", (0.45, -1.6, 1.47), (0.45, -2.9, 1.32), 42, (0.45, -2.54, 1.4)),
    ("CAM_5_design", (-2.59, -1.62, 1.43), (-2.61, -2.6, 1.11), 39, (-2.55, -2.5, 1.03)),
]


def make_camera(name, pos, look_at_pt, focal_mm, focus):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = focal_mm
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = 35
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 4.0
    cam_data.dof.focus_distance = math.dist(pos, focus)
    cam_data.clip_start = 0.02
    cam = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = pos
    k.look_at(cam, look_at_pt)
    return cam


def build_all_cameras():
    return {c[0]: make_camera(*c) for c in CAMERAS}
