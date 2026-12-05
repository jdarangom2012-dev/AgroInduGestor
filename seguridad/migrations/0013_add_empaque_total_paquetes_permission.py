from django.db import migrations


def agregar_permiso_total_paquetes(apps, schema_editor):
    PermisoCampo = apps.get_model('seguridad', 'PermisoCampo')

    permisos_referencia = PermisoCampo.objects.filter(
        modelo='Empaque',
        campo='cant_empacada',
    )
    for permiso in permisos_referencia.iterator():
        PermisoCampo.objects.get_or_create(
            rol_id=permiso.rol_id,
            modelo='Empaque',
            campo='total_paquetes',
            defaults={
                'puede_ver': permiso.puede_ver,
                'puede_editar': permiso.puede_editar,
            },
        )


def eliminar_permiso_total_paquetes(apps, schema_editor):
    PermisoCampo = apps.get_model('seguridad', 'PermisoCampo')
    roles_empaque = PermisoCampo.objects.filter(
        modelo='Empaque',
        campo='cant_empacada',
    ).values_list('rol_id', flat=True)
    PermisoCampo.objects.filter(
        rol_id__in=roles_empaque,
        modelo='Empaque',
        campo='total_paquetes',
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('seguridad', '0012_add_asistente_ia_permission'),
    ]

    operations = [
        migrations.RunPython(
            agregar_permiso_total_paquetes,
            eliminar_permiso_total_paquetes,
        ),
    ]
