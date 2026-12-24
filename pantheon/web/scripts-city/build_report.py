"""Triangle, mesh and material statistics of the open scene."""

import bpy


def report():
    unique, drawn, primitives = 0, 0, 0
    for mesh in bpy.data.meshes:
        mesh.calc_loop_triangles()
        count = len(mesh.loop_triangles)
        users = sum(1 for o in bpy.data.objects if o.data is mesh)
        if not users:
            continue
        unique, drawn, primitives = unique + count, drawn + count * users, primitives + len(mesh.materials)
        print(f"  {mesh.name:28} {count:7d} x {users:4d}  {[m.name for m in mesh.materials]}")
    used = sorted({m.name for mesh in bpy.data.meshes for m in mesh.materials})
    print(f"TOTAL meshes {len(bpy.data.meshes)} primitives {primitives} unique {unique} drawn {drawn} materials {len(used)} {used}")
