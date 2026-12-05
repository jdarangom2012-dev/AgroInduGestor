from django.db import migrations


MODELO = 'OrdenSeleccionVerde'

CAMPOS_FORMULARIO = (
    'orden',
    'cliente',
    'estado_tareas',
    'zaranda',
    'IdZarandaGrupo1',
    'peso_grupo1',
    'IdZarandaGrupo2',
    'peso_grupo2',
    'IdZarandaGrupo3',
    'peso_grupo3',
    'IdZarandaGrupo4',
    'peso_grupo4',
    'IdZarandaGrupo5',
    'peso_grupo5',
    'peso_grupo_ripio',
    'catadora',
    'catacion_ripio',
    'peso_cat_ripio',
    'catacion_balsos',
    'peso_cat_balsos',
    'catacion_grupo1',
    'peso_cat_grupo1',
    'catacion_grupo2',
    'peso_cat_grupo2',
    'peso_aceptado',
    'medir_humedad',
    'humedad',
    'medir_densidad',
    'densidad',
    'notas',
)


def completar_permisos(apps, schema_editor):
    PermisoCampo = apps.get_model('seguridad', 'PermisoCampo')
    roles = list(
        PermisoCampo.objects.filter(modelo=MODELO)
        .values_list('rol_id', flat=True)
        .distinct()
    )

    for rol_id in roles:
        for campo in CAMPOS_FORMULARIO:
            # Los campos que antes no tenían configuración eran editables. Se
            # conserva ese comportamiento hasta que se cambie desde Jazzmin.
            puede_editar = campo != 'cliente'
            PermisoCampo.objects.get_or_create(
                rol_id=rol_id,
                modelo=MODELO,
                campo=campo,
                defaults={
                    'puede_ver': True,
                    'puede_editar': puede_editar,
                },
            )


def eliminar_permisos_agregados(apps, schema_editor):
    # No se eliminan registros al revertir para evitar borrar ajustes hechos
    # posteriormente por un administrador desde Jazzmin.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('seguridad', '0013_add_empaque_total_paquetes_permission'),
    ]

    operations = [
        migrations.RunPython(completar_permisos, eliminar_permisos_agregados),
    ]
