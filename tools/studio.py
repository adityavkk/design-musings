"""The photo studio. It runs inside Blender and takes one raw picture; picture.py starts it and develops the result.

    blender -b --factory-startup --python studio.py -- job.json raw.npy

One Blender unit is one millimetre. The floor itself is left out of the raw picture: we only keep what the
object does to it. picture.py can then lay the object on paper of any colour, without a trace of an edge.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Matrix, Vector

LOOKS = {
    "day": {
        "floor": 0.80,  # white paper throws a lot of light back up at the object
        "absorb": (0.75, 0.70, 0.64), "density": 1.0, "flame": 0,
        "sky": (0.93, 0.97, 1.0), "zenith": 0.75, "horizon": 0.30,
        "key": ((-0.50, -0.35, 1.0), 2.6, 30, (1.0, 0.97, 0.93)), "rims": [], "kelvin": 0,
        "ink": 0.006, "rough": 0.5, "shine": 0.28,
    },
    "lit": {
        "floor": 0.10,
        "absorb": (0.64, 0.49, 0.33), "density": 1.8, "flame": 300,
        "sky": (0.70, 1.0, 0.95), "zenith": 0.012, "horizon": 0.012,
        "key": None, "rims": [((-0.8, 0.35, 0.45), 4, 15, (0.70, 0.86, 1.0)), ((0.6, -0.1, 0.5), 1, 50, (0.70, 0.86, 1.0)), ((-0.5, -0.6, 0.6), 0.4, 80, (0.70, 0.86, 1.0))], "kelvin": 2800,
    },
}


def node(tree, kind, inputs=None, **settings):
    """Add a shader node. An input is either a value or the output of another node."""
    n = tree.nodes.new("ShaderNode" + kind)
    for name, value in settings.items():
        setattr(n, name, value)
    for name, value in (inputs or {}).items():
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, n.inputs[name])
        else:
            n.inputs[name].default_value = value
    return n


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree


def white_pla(look):
    """A thin wall that light passes through. What the wall swallows grows with its thickness, so ribs and
    seams stay darker than the paper-like skin between them, just as in a real print."""
    m, t = material("white")
    skin = node(t, "BsdfDiffuse", {"Color": (0.87, 0.855, 0.82, 1)})
    through = node(t, "BsdfTranslucent", {"Color": (0.985, 0.955, 0.90, 1)})
    wall = node(t, "MixShader", {0: look.get("through", 0.6), 1: skin.outputs[0], 2: through.outputs[0]})
    gloss = node(t, "BsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": 0.42})
    facing = node(t, "Fresnel", {"IOR": 1.45})
    sheen = node(t, "Math", {0: facing.outputs[0], 1: 0.55}, operation="MULTIPLY")
    outside = node(t, "MixShader", {0: sheen.outputs[0], 1: wall.outputs[0], 2: gloss.outputs[0]})
    inside = node(t, "VolumeAbsorption", {"Color": (*look["absorb"], 1), "Density": look["density"]})
    node(t, "OutputMaterial", {"Surface": outside.outputs[0], "Volume": inside.outputs[0]})
    return m


def plain(name, colour, roughness, shine=0.5):
    m, t = material(name)
    b = node(t, "BsdfPrincipled", {"Base Color": (*colour, 1), "Roughness": roughness, "Specular IOR Level": shine})
    node(t, "OutputMaterial", {"Surface": b.outputs[0]})
    return m


def glowing(name, kelvin, strength):
    m, t = material(name)
    warm = node(t, "Blackbody", {0: kelvin})
    e = node(t, "Emission", {"Color": warm.outputs[0], "Strength": strength})
    node(t, "OutputMaterial", {"Surface": e.outputs[0]})
    return m


def put(ob, matrix, look):
    ob.matrix_world = matrix
    ob.data.materials.clear()
    ob.data.materials.append(look)


def smooth(ob):
    """Round shapes look round, corners over 30 degrees stay sharp."""
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30))


def tea_light(flame, stem, cup, glow):
    """An LED tea light. `flame` is the middle of its glowing tip, 24.4 mm from its own foot, and `stem` the way from there."""
    at = Matrix.Translation(flame) @ Vector(stem).to_track_quat("Z", "Y").to_matrix().to_4x4()
    bpy.ops.mesh.primitive_cylinder_add(radius=18.6, depth=17, vertices=96)
    body = bpy.context.object
    edge = body.modifiers.new("edge", "BEVEL")
    edge.width, edge.segments = 1.2, 3
    smooth(body)
    put(body, at @ Matrix.Translation((0, 0, -15.9)), cup)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=4.4, segments=32, ring_count=20)
    tip = bpy.context.object
    smooth(tip)
    put(tip, at @ Matrix.Diagonal((1, 1, 2, 1)), glow)


def sun(towards, strength, width, colour, only=None):
    """Light from far away falls on the whole floor alike, so the bare floor has one brightness everywhere.
    `width` is how large the light looks from below, in degrees: wide means soft shadows. `only` names the
    collection it shines on; everything else stays in the dark."""
    bpy.ops.object.light_add(type="SUN")
    ob = bpy.context.object
    ob.data.energy, ob.data.angle, ob.data.color = strength, math.radians(width), colour
    ob.rotation_euler = Vector(towards).to_track_quat("Z", "Y").to_euler()
    if only:
        ob.light_linking.receiver_collection = only


def sky(scene, colour, zenith, horizon):
    """Dim at the horizon and brighter above: the sides of a white object then stand out from white paper."""
    scene.world = bpy.data.worlds.new("sky")
    scene.world.use_nodes = True
    t = scene.world.node_tree
    t.nodes.clear()
    way = node(t, "TexCoord")
    height = node(t, "SeparateXYZ", {0: way.outputs["Generated"]})
    level = node(t, "MapRange", {"Value": height.outputs["Z"], "To Min": horizon, "To Max": zenith})
    light = node(t, "Background", {"Color": (*colour, 1), "Strength": level.outputs[0]})
    node(t, "OutputWorld", {"Surface": light.outputs[0]})


def camera(scene, c):
    pitch = math.radians(c["pitch"])
    target = Vector(c["target"])
    bpy.ops.object.camera_add(location=target + c["distance"] * Vector((0, -math.cos(pitch), math.sin(pitch))))
    ob = scene.camera = bpy.context.object
    ob.rotation_euler = (math.pi / 2 - pitch, 0, 0)
    ob.data.lens, ob.data.clip_end = c["lens"], 1e6


def use_gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.kernel_optimization_level = os.environ.get("KOPT", "INTERSECT")
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"


def passes(path):
    """{pass: picture} from a many-layered EXR file, whether its passes share one part or have one each."""
    out, file, part = {}, oiio.ImageInput.open(path), 0
    while file.seek_subimage(part, 0):
        spec = file.spec()
        data = np.asarray(file.read_image(part, 0, 0, spec.nchannels, "float")).reshape(spec.height, spec.width, -1)
        for i, channel in enumerate(spec.channelnames):
            out.setdefault(channel.split(".")[1], []).append(data[..., i])
        part += 1
    return {name: np.stack(channels, -1) for name, channels in out.items()}


def main(job_file, raw_file):
    with open(job_file) as f:
        job = json.load(f)
    look = {**LOOKS[job["mode"]], **job.get("look", {})}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, layer = bpy.context.scene, bpy.context.view_layer
    scene.render.engine = "CYCLES"
    use_gpu()
    c = scene.cycles
    c.device, c.samples, c.adaptive_threshold = "GPU", job["samples"], 0.01
    c.denoising_use_gpu = False  # it has hung on pictures more than 2000 pixels wide
    c.max_bounces, c.diffuse_bounces, c.transmission_bounces = 16, 10, 12
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 12

    paints = {"white": white_pla(look), "black": plain("black", (look.get("ink", 0.016),) * 3, look.get("rough", 0.46), look.get("shine", 0.5))}
    meshes, black = {}, bpy.data.collections.new("black")
    for part in job["parts"]:
        if part["stl"] not in meshes:
            bpy.ops.wm.stl_import(filepath=part["stl"])
            ob = bpy.context.selected_objects[0]
            smooth(ob)
            meshes[part["stl"]] = ob.data
        else:
            ob = bpy.data.objects.new("copy", meshes[part["stl"]])
            scene.collection.objects.link(ob)
        put(ob, Matrix(part["matrix"]), paints[part["colour"]])
        if part["colour"] == "black":
            black.objects.link(ob)
    cup = plain("cup", (0.82, 0.81, 0.78), 0.35)
    tip = glowing("tip", look["kelvin"], look["flame"]) if look["flame"] else plain("tip", (0.90, 0.80, 0.60), 0.4)
    for flame, stem in job["lights"]:
        tea_light(flame, stem, cup, tip)

    bpy.ops.mesh.primitive_plane_add(size=2e5)
    floor = bpy.context.object
    floor.data.materials.append(plain("floor", (look["floor"],) * 3, 0.9))
    floor.is_shadow_catcher = True
    sky(scene, look["sky"], look["zenith"], look["horizon"])
    if look["key"]:
        sun(*look["key"])
    for rim in look["rims"]:
        sun(*rim, only=black)
    camera(scene, job["camera"])

    scene.render.resolution_x, scene.render.resolution_y = job["size"]
    scene.render.film_transparent = True
    layer.cycles.use_pass_shadow_catcher = True
    layer.update_render_passes()
    exr = raw_file + ".exr"
    file = scene.render.image_settings
    if hasattr(file, "media_type"):  # Blender 5
        file.media_type = "MULTI_LAYER_IMAGE"
    file.file_format, file.color_depth = "OPEN_EXR_MULTILAYER", "32"
    scene.render.filepath = exr
    bpy.ops.render.render(write_still=True)
    p = passes(exr)
    os.remove(exr)
    np.save(raw_file, np.concatenate([p["Combined"], p["Shadow Catcher"], p["Noisy Shadow Catcher"]], -1).astype("f4"))


main(*sys.argv[sys.argv.index("--") + 1:])
