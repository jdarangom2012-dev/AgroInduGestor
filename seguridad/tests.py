from unittest.mock import Mock, patch

from django.contrib.auth.models import Group, User
from django.test import SimpleTestCase, TestCase

from .helpers import permisos_campos_usuario, tiene_permiso_accion, tiene_permiso_grupo
from .models import PerfilUsuario, PermisoCampo, Rol


class PermisoAccionTests(SimpleTestCase):
    def test_programador_respeta_permiso_django_asignado_en_jazzmin(self):
        user = Mock(is_authenticated=True, is_superuser=False)
        user.has_perm.return_value = True

        permitido = tiene_permiso_accion(
            user,
            django_perm='ordenes_seleccion_verde.change_ordenseleccionverde',
            codigo='editar_orden_seleccion_verde',
        )

        self.assertTrue(permitido)
        user.has_perm.assert_called_once_with(
            'ordenes_seleccion_verde.change_ordenseleccionverde'
        )

    @patch('seguridad.helpers.tiene_permiso', return_value=True)
    def test_permiso_django_es_la_fuente_para_acciones_crud(self, permiso_personalizado):
        user = Mock(is_authenticated=True, is_superuser=False)
        user.has_perm.return_value = False

        permitido = tiene_permiso_accion(
            user,
            django_perm='ordenes_seleccion_verde.change_ordenseleccionverde',
            codigo='editar_orden_seleccion_verde',
        )

        self.assertFalse(permitido)
        permiso_personalizado.assert_not_called()

    @patch('seguridad.helpers.tiene_permiso', return_value=True)
    def test_funcion_sin_permiso_django_conserva_permiso_especial(self, permiso_personalizado):
        user = Mock(is_authenticated=True, is_superuser=False)

        permitido = tiene_permiso_accion(user, codigo='ver_asistente_ia')

        self.assertTrue(permitido)
        permiso_personalizado.assert_called_once_with(user, 'ver_asistente_ia')


class PermisoGrupoTests(SimpleTestCase):
    def test_acepta_permiso_asignado_al_grupo(self):
        user = Mock(is_authenticated=True, is_superuser=False)
        user.groups.filter.return_value.exists.return_value = True

        self.assertTrue(tiene_permiso_grupo(
            user,
            'ordenes_seleccion_verde.change_ordenseleccionverde',
        ))
        user.groups.filter.assert_called_once_with(
            permissions__content_type__app_label='ordenes_seleccion_verde',
            permissions__codename='change_ordenseleccionverde',
        )

    def test_ignora_permiso_directo_si_el_grupo_no_lo_tiene(self):
        user = Mock(is_authenticated=True, is_superuser=False)
        user.has_perm.return_value = True
        user.groups.filter.return_value.exists.return_value = False

        self.assertFalse(tiene_permiso_grupo(
            user,
            'ordenes_seleccion_verde.delete_ordenseleccionverde',
        ))
        user.has_perm.assert_not_called()


class PermisoCampoJazzminTests(TestCase):
    def setUp(self):
        self.rol_empacador = Rol.objects.create(nombre='Empacador')
        self.rol_trillador = Rol.objects.create(nombre='Trillador')
        self.grupo_empacador = Group.objects.create(name='Empacador')
        PermisoCampo.objects.create(
            rol=self.rol_empacador,
            modelo='Empaque',
            campo='notas',
            puede_ver=True,
            puede_editar=True,
        )

    def test_usa_grupo_jazzmin_aunque_no_exista_perfil_interno(self):
        user = User.objects.create_user(username='empacador_sin_perfil')
        user.groups.add(self.grupo_empacador)

        permisos = permisos_campos_usuario(user, 'Empaque')

        self.assertTrue(permisos['notas']['puede_editar'])

    def test_perfil_interno_no_otorga_permisos_sin_grupo_jazzmin(self):
        user = User.objects.create_user(username='perfil_sin_grupo')
        PerfilUsuario.objects.create(user=user, rol=self.rol_empacador)

        self.assertEqual(permisos_campos_usuario(user, 'Empaque'), {})

    def test_grupo_jazzmin_prevalece_sobre_perfil_interno_distinto(self):
        user = User.objects.create_user(username='grupo_con_perfil_distinto')
        user.groups.add(self.grupo_empacador)
        PerfilUsuario.objects.create(user=user, rol=self.rol_trillador)

        permisos = permisos_campos_usuario(user, 'Empaque')

        self.assertTrue(permisos['notas']['puede_editar'])
