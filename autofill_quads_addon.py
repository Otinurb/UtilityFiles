bl_info = {
    "name": "Auto Fill Quads (Wireframe to Surface)",
    "author": "Bruno Villagra / Claude",
    "version": (1, 0, 0),
    "blender": (3, 0, 0),
    "location": "Edit Mode > Mesh > Face > Auto Fill Quads  (o F3 y buscar 'Auto Fill Quads')",
    "description": (
        "Crea automaticamente caras en todos los loops cerrados de aristas "
        "(quads y n-gons) de un wireframe, dejando todo como un solo objeto "
        "continuo en vez de superficies independientes."
    ),
    "category": "Mesh",
}

import bpy
import bmesh


class MESH_OT_autofill_quads(bpy.types.Operator):
    """Rellena con caras todos los loops cerrados de aristas del wireframe seleccionado (o de todo el mesh si nada esta seleccionado)"""
    bl_idname = "mesh.autofill_quads"
    bl_label = "Auto Fill Quads"
    bl_options = {'REGISTER', 'UNDO'}

    only_selected: bpy.props.BoolProperty(
        name="Solo aristas seleccionadas",
        description="Si esta activo, solo se consideran las aristas seleccionadas. Si esta desactivado, se procesan TODAS las aristas del mesh que aun no tengan cara",
        default=False,
    )

    @classmethod
    def poll(cls, context):
        return (
            context.active_object is not None
            and context.active_object.type == 'MESH'
            and context.active_object.mode == 'EDIT'
        )

    def execute(self, context):
        obj = context.active_object
        me = obj.data
        bm = bmesh.from_edit_mesh(me)
        bm.edges.ensure_lookup_table()

        if self.only_selected:
            candidate_edges = [e for e in bm.edges if e.select and not e.link_faces]
        else:
            candidate_edges = [e for e in bm.edges if not e.link_faces]

        if not candidate_edges:
            self.report({'INFO'}, "No se encontraron aristas sin superficie para rellenar")
            return {'CANCELLED'}

        faces_before = len(bm.faces)

        try:
            bmesh.ops.edgenet_fill(
                bm,
                edges=candidate_edges,
                mat_nr=0,
                use_smooth=False,
                sides=4,
            )
        except Exception as e:
            self.report({'ERROR'}, f"No se pudo rellenar: {e}")
            return {'CANCELLED'}

        # Limpieza: unificar normales para que todo quede como una superficie coherente
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        bmesh.update_edit_mesh(me)

        faces_created = len(bm.faces) - faces_before
        if faces_created == 0:
            self.report(
                {'WARNING'},
                "No se crearon caras nuevas. Puede que haya loops abiertos "
                "(bordes sueltos) que necesiten un Bridge Edge Loops manual."
            )
        else:
            self.report({'INFO'}, f"{faces_created} superficie(s) creadas correctamente")

        return {'FINISHED'}


def menu_func(self, context):
    self.layout.operator(MESH_OT_autofill_quads.bl_idname, icon='MOD_TRIANGULATE')


class VIEW3D_PT_autofill_quads_panel(bpy.types.Panel):
    """Panel en la barra lateral (N) con acceso directo al operador"""
    bl_label = "Wireframe to Surface"
    bl_idname = "VIEW3D_PT_autofill_quads_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Fill Quads"  # nombre de la pestaña en la barra N

    @classmethod
    def poll(cls, context):
        return (
            context.active_object is not None
            and context.active_object.type == 'MESH'
        )

    def draw(self, context):
        layout = self.layout
        obj = context.active_object

        if obj is None or obj.mode != 'EDIT':
            layout.label(text="Entra en Edit Mode", icon='INFO')
            layout.label(text="para usar esta funcion")
            return

        col = layout.column(align=True)
        col.scale_y = 1.5
        op = col.operator(
            MESH_OT_autofill_quads.bl_idname,
            text="Rellenar todos los quads",
            icon='MOD_TRIANGULATE',
        )
        op.only_selected = False

        col2 = layout.column(align=True)
        col2.scale_y = 1.5
        op2 = col2.operator(
            MESH_OT_autofill_quads.bl_idname,
            text="Rellenar solo seleccion",
            icon='RESTRICT_SELECT_OFF',
        )
        op2.only_selected = True


classes = (
    MESH_OT_autofill_quads,
    VIEW3D_PT_autofill_quads_panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.VIEW3D_MT_edit_mesh_faces.append(menu_func)


def unregister():
    bpy.types.VIEW3D_MT_edit_mesh_faces.remove(menu_func)
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
