from __future__ import annotations

import unicodedata

from django.contrib.auth.models import AnonymousUser

from .models import PerfilUsuario, PermisoCampo, Rol, RolModulo, RolPermiso


def tiene_permiso(user, codigo: str) -> bool:
    """Retorna True si el usuario tiene el permiso indicado por código según RolPermiso."""
    if not user or isinstance(user, AnonymousUser) or not getattr(user, 'is_authenticated', False):
        return False

    if getattr(user, 'is_superuser', False):
        return True

    try:
        rol = _get_rol_usuario(user)
    except (PerfilUsuario.DoesNotExist, AttributeError, TypeError, ValueError):
        if codigo in {'crear_orden_produccion', 'ver_orden_produccion'}:
            print(f"[PERMISOS DEBUG] user={getattr(user, 'username', None)} codigo={codigo} sin rol/perfil")
        return False

    permisos_usuario = list(
        RolPermiso.objects.filter(rol=rol)
        .select_related('permiso')
        .values_list('permiso__codigo', flat=True)
    )

    if codigo in {'crear_orden_produccion', 'ver_orden_produccion'}:
        print(
            f"[PERMISOS DEBUG] user={getattr(user, 'username', None)} rol={getattr(rol, 'nombre', None)} "
            f"codigo={codigo} permisos={sorted(permisos_usuario)}"
        )

    return codigo in permisos_usuario


def tiene_rol(user, nombre_rol: str) -> bool:
    if getattr(user, 'is_superuser', False):
        return True

    if not _usuario_autenticado(user):
        return False

    try:
        rol = _get_rol_usuario(user)
    except (PerfilUsuario.DoesNotExist, AttributeError, TypeError, ValueError):
        return False

    return normalizar(getattr(rol, 'nombre', '')) == normalizar(nombre_rol)


def es_programador(user) -> bool:
    if getattr(user, 'is_superuser', False):
        return False

    return tiene_rol(user, 'Programador')


def tiene_permiso_accion(user, django_perm: str | None = None, codigo: str | None = None) -> bool:
    """Valida acciones CRUD desde los permisos estándar configurados en Jazzmin.

    El permiso personalizado se conserva solamente para funciones que todavía
    no tienen un permiso Django asociado (por ejemplo, el Asistente IA).
    """
    if getattr(user, 'is_superuser', False):
        return True

    if not _usuario_autenticado(user):
        return False

    if django_perm:
        return user.has_perm(django_perm)

    if codigo:
        return tiene_permiso(user, codigo)

    return False


def tiene_permiso_grupo(user, django_perm: str) -> bool:
    """Valida exclusivamente los permisos asignados a los grupos Django del usuario."""
    if getattr(user, 'is_superuser', False):
        return True

    if not _usuario_autenticado(user) or not django_perm or '.' not in django_perm:
        return False

    app_label, codename = django_perm.split('.', 1)
    return user.groups.filter(
        permissions__content_type__app_label=app_label,
        permissions__codename=codename,
    ).exists()


def tiene_modulo(user, nombre_modulo: str) -> bool:
    if getattr(user, 'is_superuser', False):
        return True

    if not _usuario_autenticado(user):
        return False

    try:
        rol = _get_rol_usuario(user)
    except (PerfilUsuario.DoesNotExist, AttributeError, TypeError, ValueError):
        return False

    nombre_modulo = normalizar(nombre_modulo)
    if not nombre_modulo:
        return False

    nombres_modulos = RolModulo.objects.filter(rol=rol).select_related('modulo').values_list('modulo__nombre', flat=True)
    return any(normalizar(nombre_bd) == nombre_modulo for nombre_bd in nombres_modulos)


def puede_ver_campo(user, modelo: str, campo: str) -> bool:
    if getattr(user, 'is_superuser', False):
        return True

    if not _usuario_autenticado(user):
        return False

    roles = _get_roles_usuario(user)
    if not roles:
        return False

    return PermisoCampo.objects.filter(
        rol__in=roles,
        modelo=modelo,
        campo=campo,
        puede_ver=True,
    ).exists()


def puede_editar_campo(user, modelo: str, campo: str) -> bool:
    if getattr(user, 'is_superuser', False):
        return True

    if not _usuario_autenticado(user):
        return False

    roles = _get_roles_usuario(user)
    if not roles:
        return False

    return PermisoCampo.objects.filter(
        rol__in=roles,
        modelo=modelo,
        campo=campo,
        puede_editar=True,
    ).exists()


def permisos_campos_usuario(user, modelo: str) -> dict[str, dict[str, bool]]:
    """Permisos explícitos por campo de los grupos configurados en Jazzmin.

    Los campos sin registro no aparecen en el resultado y conservan el
    comportamiento funcional definido por su formulario.
    """
    if getattr(user, 'is_superuser', False) or not _usuario_autenticado(user):
        return {}

    roles = _get_roles_usuario(user)
    if not roles:
        return {}

    resultado = {}
    permisos = PermisoCampo.objects.filter(rol__in=roles, modelo=modelo).values(
        'campo', 'puede_ver', 'puede_editar'
    )
    for permiso in permisos:
        campo = permiso['campo']
        acumulado = resultado.setdefault(campo, {'puede_ver': False, 'puede_editar': False})
        acumulado['puede_ver'] = acumulado['puede_ver'] or bool(permiso['puede_ver'])
        acumulado['puede_editar'] = acumulado['puede_editar'] or bool(permiso['puede_editar'])
    return resultado


def _usuario_autenticado(user) -> bool:
    return bool(user) and not isinstance(user, AnonymousUser) and bool(getattr(user, 'is_authenticated', False))


def normalizar(texto) -> str:
    texto = str(texto or '').strip().lower()
    if not texto:
        return ''

    texto_normalizado = unicodedata.normalize('NFKD', texto)
    return ''.join(caracter for caracter in texto_normalizado if not unicodedata.combining(caracter))


def _get_rol_usuario(user):
    """Obtiene el rol asociado al usuario.

    Soporta distintos nombres de relación (por ejemplo `user.profile` en este proyecto)
    y cae a consulta por si el related object no está cacheado.
    """
    perfil = getattr(user, 'perfilusuario', None) or getattr(user, 'profile', None)
    rol = getattr(perfil, 'rol', None)
    if rol is not None:
        return rol

    perfil_db = PerfilUsuario.objects.select_related('rol').get(user=user)
    if not perfil_db.rol_id:
        raise AttributeError('Usuario sin rol')
    return perfil_db.rol


def _get_roles_usuario(user):
    """Retorna los roles equivalentes a los grupos Django/Jazzmin del usuario.

    Django combina permisos de todos los grupos del usuario. Los permisos por
    campo siguen la misma regla y no dependen del perfil interno, que puede
    estar ausente o desactualizado.
    """
    nombres_grupos = {
        normalizar(nombre)
        for nombre in user.groups.values_list('name', flat=True)
        if normalizar(nombre)
    }
    if not nombres_grupos:
        return []

    return [
        rol
        for rol in Rol.objects.all()
        if normalizar(rol.nombre) in nombres_grupos
    ]
