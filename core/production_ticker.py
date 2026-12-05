from __future__ import annotations

from dataclasses import dataclass

from empaques.models import Empaque
from ordenes.models import Orden
from ordenes_seleccion_verde.models import OrdenSeleccionVerde
from ordenes_trilla.models import OrdenTrilla
from seguridad.helpers import tiene_permiso_grupo
from seleccion_tueste.models import SeleccionTueste
from tueste.models import Tueste


ESTADOS_CERRADOS = ('completada', 'completado', 'cancelada', 'cancelado', 'anulada', 'anulado')


@dataclass(frozen=True)
class EtapaTicker:
    nombre: str
    icono: str
    permiso: str
    url: str
    modelo: type
    estado_lookup: str
    estado_value: str


ETAPAS = (
    EtapaTicker('Producción', '📋', 'ordenes.view_orden', '/ordenes-produccion/listar/', Orden, 'estado_orden__estado_orden', 'estado_orden__estado_orden'),
    EtapaTicker('Trilla', '🌾', 'ordenes_trilla.view_ordentrilla', '/ordenes-trilla/listar/', OrdenTrilla, 'estado_tareas__estado_tareas', 'estado_tareas__estado_tareas'),
    EtapaTicker('Tueste', '🔥', 'tueste.view_tueste', '/ordenes-tueste/listar/', Tueste, 'estado_tareas__estado_tareas', 'estado_tareas__estado_tareas'),
    EtapaTicker('Selección de tueste', '🔎', 'seleccion_tueste.view_selecciontueste', '/ordenes-seleccion-tueste/listar/', SeleccionTueste, 'estado_tareas__estado_tareas', 'estado_tareas__estado_tareas'),
    EtapaTicker('Selección verde', '🫘', 'ordenes_seleccion_verde.view_ordenseleccionverde', '/ordenes-seleccion-verde/listar/', OrdenSeleccionVerde, 'estado_tareas__estado_tareas', 'estado_tareas__estado_tareas'),
    EtapaTicker('Empaque', '📦', 'empaques.view_empaque', '/empaque/listar/', Empaque, 'estado_tareas__estado_tareas', 'estado_tareas__estado_tareas'),
)


def _nombre_cliente(nombre, apellidos) -> str:
    nombre_completo = ' '.join(part for part in (nombre, apellidos) if part).strip()
    return nombre_completo or 'Sin cliente'


def _orden_visible(valor, pk) -> str:
    return str(valor or pk or '—')


def _consultar_produccion(etapa: EtapaTicker):
    qs = etapa.modelo.objects.select_related('cliente', 'estado_orden')
    for estado in ESTADOS_CERRADOS:
        qs = qs.exclude(estado_orden__estado_orden__iexact=estado)

    filas = qs.order_by('-fecha_ingreso', '-id').values(
        'id', 'orden', 'fecha_ingreso', 'cliente__nombre', 'cliente__apellidos', etapa.estado_value,
    )[:20]
    return [
        {
            'etapa': etapa.nombre,
            'icono': etapa.icono,
            'orden': _orden_visible(fila['orden'], fila['id']),
            'cliente': _nombre_cliente(fila['cliente__nombre'], fila['cliente__apellidos']),
            'estado': fila[etapa.estado_value] or 'Sin estado',
            'url': etapa.url,
        }
        for fila in filas
    ]


def _consultar_etapa(etapa: EtapaTicker):
    qs = etapa.modelo.objects.select_related('orden__cliente')
    for estado in ESTADOS_CERRADOS:
        qs = qs.exclude(**{f'{etapa.estado_lookup}__iexact': estado})

    campos = [
        'id', 'orden__orden', 'orden__cliente__nombre', 'orden__cliente__apellidos',
        'fecha_ingreso', etapa.estado_value,
    ]
    if etapa.modelo is OrdenTrilla:
        qs = qs.select_related('cliente')
        campos.extend(('cliente__nombre', 'cliente__apellidos'))

    filas = qs.order_by('-fecha_ingreso', '-id').values(*campos)[:20]
    items = []
    for fila in filas:
        cliente_nombre = fila.get('cliente__nombre') or fila['orden__cliente__nombre']
        cliente_apellidos = fila.get('cliente__apellidos') or fila['orden__cliente__apellidos']
        items.append({
            'etapa': etapa.nombre,
            'icono': etapa.icono,
            'orden': _orden_visible(fila['orden__orden'], fila['id']),
            'cliente': _nombre_cliente(cliente_nombre, cliente_apellidos),
            'estado': fila[etapa.estado_value] or 'Sin estado',
            'url': etapa.url,
        })
    return items


def obtener_actividad_produccion(user, limite=30):
    items_por_etapa = []
    for etapa in ETAPAS:
        if not tiene_permiso_grupo(user, etapa.permiso):
            continue
        if etapa.modelo is Orden:
            items_por_etapa.append(_consultar_produccion(etapa))
        else:
            items_por_etapa.append(_consultar_etapa(etapa))

    # Intercala las etapas para que una tabla con muchos registros recientes
    # no oculte Trilla, Tueste, Selecciones o Empaque en la marquesina.
    items = []
    posicion = 0
    while len(items) < limite:
        agregados = 0
        for etapa_items in items_por_etapa:
            if posicion < len(etapa_items):
                items.append(etapa_items[posicion])
                agregados += 1
                if len(items) == limite:
                    break
        if agregados == 0:
            break
        posicion += 1
    return items
