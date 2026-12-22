"""
Endpoints de Visitantes - Optimizados para Portería (Vigilancia) y Administración
"""
from typing import Optional, List
from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, Query, status, HTTPException, File, UploadFile, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, text
from sqlalchemy.orm import selectinload, joinedload

from database import get_async_session
from models.visitantes import Visitante, Visita, AutorizacionVisita, TipoVisitante, EstadoVisitaVisitante
from models.personas_vehiculos import Chofer, Vehiculo
from schemas.visitantes import (
    VisitanteCreate, VisitanteRead, VisitanteUpdate, VisitanteReadSimple,
    VisitaCreate, VisitaCreateRapida, VisitaIngresoRapido, VisitaSalidaRapida,
    VisitaUpdate, VisitaRead, VisitaReadSimple,
    AutorizacionVisitaCreate, AutorizacionVisitaUpdate, AutorizacionVisitaRead,
    PorteriaDashboard, AlertaPorteria, BusquedaVisitanteRapida,
    DocumentoOCRResponse,
)
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, ConflictException, BusinessRuleException
from core.audit_utils import get_audit_logger
from core.logging_config import get_logger
from api.v1.services.ocr_service import (
    process_document_image,
    validate_dni,
    validate_carnet_extranjeria,
    validate_licencia,
    validate_pasaporte,
)

router = APIRouter()
logger = get_logger(__name__)


# ============================================================
# HELPERS
# ============================================================

async def get_visitante_by_documento(
    session: AsyncSession,
    tipo_documento: str,
    numero_documento: str
) -> Optional[Visitante]:
    """Busca visitante por documento"""
    stmt = select(Visitante).where(
        Visitante.tipo_documento == tipo_documento.upper(),
        Visitante.numero_documento == numero_documento.strip()
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_autorizacion_vigente(
    session: AsyncSession,
    id_visitante: int,
    fecha: date
) -> Optional[AutorizacionVisita]:
    """Obtiene autorización vigente para un visitante en una fecha"""
    stmt = select(AutorizacionVisita).where(
        AutorizacionVisita.id_visitante == id_visitante,
        AutorizacionVisita.activa == True,
        AutorizacionVisita.fecha_desde <= fecha,
        AutorizacionVisita.fecha_hasta >= fecha
    ).order_by(AutorizacionVisita.fecha_desde.desc())
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_visita_en_curso(
    session: AsyncSession,
    id_visitante: int
) -> Optional[Visita]:
    """Obtiene visita en estado EN_PLANTAS para un visitante"""
    stmt = select(Visita).where(
        Visita.id_visitante == id_visitante,
        Visita.estado == EstadoVisitaVisitante.EN_PLANTAS
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_visita_programada_hoy(
    session: AsyncSession,
    id_visitante: int,
    fecha: date
) -> Optional[Visita]:
    """Obtiene visita programada para hoy"""
    stmt = select(Visita).where(
        Visita.id_visitante == id_visitante,
        Visita.fecha_programada == fecha,
        Visita.estado.in_([EstadoVisitaVisitante.PROGRAMADA, EstadoVisitaVisitante.EN_PLANTAS])
    ).order_by(Visita.hora_ingreso_programada.asc().nullslast())
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


def build_visita_read_simple(visita: Visita) -> VisitaReadSimple:
    """Construye VisitaReadSimple desde modelo"""
    return VisitaReadSimple(
        id_visita=visita.id_visita,
        fecha_programada=visita.fecha_programada,
        hora_ingreso_programada=visita.hora_ingreso_programada,
        estado=visita.estado,
        proposito=visita.proposito,
        area_destino=visita.area_destino,
        contacto_interno=visita.contacto_interno,
        visitante_nombre=visita.visitante.nombre_completo if visita.visitante else "N/A",
        visitante_documento=f"{visita.visitante.tipo_documento} {visita.visitante.numero_documento}" if visita.visitante else "N/A",
        visitante_tipo=visita.visitante.tipo_visitante if visita.visitante else TipoVisitante.VISITA_GENERAL,
        visitante_empresa=visita.visitante.empresa if visita.visitante else None,
        badge_numero=visita.badge_numero,
        badge_entregado=visita.badge_entregado,
    )


def build_autorizacion_read(autorizacion: AutorizacionVisita) -> AutorizacionVisitaRead:
    """Adapta la autorización almacenada en JSON al contrato público de la API."""
    import json

    areas = autorizacion.areas_permitidas or []
    if isinstance(areas, str):
        try:
            areas = json.loads(areas)
        except json.JSONDecodeError:
            areas = [area.strip() for area in areas.split(",") if area.strip()]

    hoy = date.today()
    data = {
        "id_autorizacion": autorizacion.id_autorizacion,
        "id_visitante": autorizacion.id_visitante,
        "autorizado_por_id": autorizacion.autorizado_por_id,
        "fecha_desde": autorizacion.fecha_desde,
        "fecha_hasta": autorizacion.fecha_hasta,
        "areas_permitidas": areas,
        "requiere_acompanante": autorizacion.requiere_acompanante,
        "max_visitas_dia": autorizacion.max_visitas_dia,
        "id_vehiculo": autorizacion.id_vehiculo,
        "motivo": autorizacion.motivo,
        "activa": autorizacion.activa,
        "creado_en": autorizacion.creado_en,
        "actualizado_en": autorizacion.actualizado_en,
        "visitante": autorizacion.visitante,
        "autorizado_por_nombre": autorizacion.autorizado_por.nombre_completo if autorizacion.autorizado_por else None,
        "vehiculo_placa": autorizacion.vehiculo.placa if autorizacion.vehiculo else None,
        "vigente": autorizacion.activa and autorizacion.fecha_desde <= hoy <= autorizacion.fecha_hasta,
    }
    return AutorizacionVisitaRead.model_validate(data)


# ============================================================
# PORTERÍA - ENDPOINTS OPERATIVOS (Vigilancia)
# ============================================================

@router.get(
    "/porteria/dashboard",
    response_model=PorteriaDashboard,
    summary="Dashboard de portería - Vista principal vigilancia",
    description="Resumen rápido para la pantalla de portería: programadas, en planta, alertas",
    dependencies=[Depends(require_permissions("visita:read"))]
)
async def get_porteria_dashboard(
    session: AsyncSession = Depends(get_async_session)
):
    hoy = date.today()
    
    # Programadas hoy
    stmt = select(func.count(Visita.id_visita)).where(
        Visita.fecha_programada == hoy,
        Visita.estado.in_([EstadoVisitaVisitante.PROGRAMADA, EstadoVisitaVisitante.EN_PLANTAS])
    )
    result = await session.execute(stmt)
    programadas_hoy = result.scalar() or 0
    
    # En planta ahora
    stmt = select(func.count(Visita.id_visita)).where(
        Visita.estado == EstadoVisitaVisitante.EN_PLANTAS
    )
    result = await session.execute(stmt)
    en_planta = result.scalar() or 0
    
    # Pendientes de salida (entraron hoy, no han salido)
    stmt = select(func.count(Visita.id_visita)).where(
        Visita.ingresado_en >= datetime.combine(hoy, datetime.min.time()),
        Visita.salido_en.is_(None)
    )
    result = await session.execute(stmt)
    pendientes_salida = result.scalar() or 0
    
    # Alertas
    alertas = []
    
    # Visitantes en planta sin autorización vigente
    stmt = select(Visita).options(selectinload(Visita.visitante)).where(
        Visita.estado == EstadoVisitaVisitante.EN_PLANTAS
    )
    result = await session.execute(stmt)
    visitas_en_planta = result.scalars().all()
    
    for v in visitas_en_planta:
        auth = await get_autorizacion_vigente(session, v.id_visitante, hoy)
        if not auth:
            alertas.append(AlertaPorteria(
                tipo="SIN_AUTORIZACION",
                mensaje=f"Visitante {v.visitante.nombre_completo} en planta sin autorización vigente",
                nivel="warning",
                recurso_tipo="visita",
                recurso_id=v.id_visita
            ))
    
    # Visitas programadas hoy sin autorización
    stmt = select(Visita).options(selectinload(Visita.visitante)).where(
        Visita.fecha_programada == hoy,
        Visita.estado == EstadoVisitaVisitante.PROGRAMADA
    )
    result = await session.execute(stmt)
    visitas_prog = result.scalars().all()
    
    for v in visitas_prog:
        auth = await get_autorizacion_vigente(session, v.id_visitante, hoy)
        if not auth:
            alertas.append(AlertaPorteria(
                tipo="SIN_AUTORIZACION",
                mensaje=f"Visita programada hoy: {v.visitante.nombre_completo} sin autorización",
                nivel="danger",
                recurso_tipo="visita",
                recurso_id=v.id_visita
            ))
    
    return PorteriaDashboard(
        visitas_programadas_hoy=programadas_hoy,
        visitas_en_planta=en_planta,
        visitas_pendientes_salida=pendientes_salida,
        alertas=alertas
    )


@router.get(
    "/porteria/buscar/{tipo_documento}/{numero_documento}",
    response_model=BusquedaVisitanteRapida,
    summary="Búsqueda rápida por documento - Para escáner/lector en portería",
    description="Busca visitante, autorización, visita programada y visita en curso con un solo llamado",
    dependencies=[Depends(require_permissions("visita:read"))]
)
async def buscar_visitante_porteria(
    tipo_documento: str,
    numero_documento: str,
    session: AsyncSession = Depends(get_async_session)
):
    """Endpoint único para portería: escanea DNI → toda la info necesaria"""
    hoy = date.today()
    
    visitante = await get_visitante_by_documento(session, tipo_documento, numero_documento)
    
    if not visitante:
        return BusquedaVisitanteRapida(
            alertas=["Visitante no registrado en el sistema"]
        )
    
    if not visitante.activo:
        return BusquedaVisitanteRapida(
            visitante=VisitanteReadSimple.model_validate(visitante),
            alertas=["Visitante marcado como INACTIVO"]
        )
    
    # Autorización vigente
    autorizacion = await get_autorizacion_vigente(session, visitante.id_visitante, hoy)
    
    # Visita programada hoy
    visita_prog = await get_visita_programada_hoy(session, visitante.id_visitante, hoy)
    
    # Visita en curso
    visita_en_curso = await get_visita_en_curso(session, visitante.id_visitante)
    
    alertas = []
    if not autorizacion:
        alertas.append("Sin autorización vigente para hoy")
    if visita_en_curso and visita_en_curso.estado == EstadoVisitaVisitante.EN_PLANTAS:
        alertas.append("YA ESTÁ EN PLANTA")
    
    return BusquedaVisitanteRapida(
        visitante=VisitanteReadSimple.model_validate(visitante) if visitante else None,
        autorizacion_vigente=build_autorizacion_read(autorizacion) if autorizacion else None,
        visita_programada_hoy=build_visita_read_simple(visita_prog) if visita_prog else None,
        visita_en_curso=build_visita_read_simple(visita_en_curso) if visita_en_curso else None,
        alertas=alertas
    )


@router.post(
    "/porteria/ingreso-rapido",
    response_model=VisitaRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar INGRESO rápido en portería",
    description="""
    Flujo optimizado para vigilancia:
    1. Escanea DNI del visitante
    2. Sistema valida: ¿existe? ¿activo? ¿autorización vigente? ¿ya está dentro?
    3. Si no hay visita programada, la crea automáticamente
    4. Registra ingreso con timestamp actual
    5. Genera badge número
    """,
    dependencies=[Depends(require_permissions("visita:create"))]
)
async def ingreso_rapido_porteria(
    data: VisitaIngresoRapido,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    audit = get_audit_logger(session, current_user, None)
    hoy = date.today()
    ahora = datetime.now()
    
    # Buscar/crear visitante
    visitante = await get_visitante_by_documento(session, data.tipo_documento, data.numero_documento)
    nombres_ocr = (data.nombres or "").strip()
    apellidos_ocr = (data.apellidos or "").strip()

    if not visitante:
        # Crear visitante mínimo para ingreso rápido
        visitante = Visitante(
            tipo_documento=data.tipo_documento.upper(),
            numero_documento=data.numero_documento.strip(),
            nombres=nombres_ocr.title() if nombres_ocr else "PENDIENTE",
            apellidos=apellidos_ocr.title() if apellidos_ocr else "REGISTRO",
            tipo_visitante=TipoVisitante.VISITA_GENERAL,
            activo=True,
            observaciones=(
                None
                if (nombres_ocr or apellidos_ocr)
                else "Creado automáticamente en portería - completar datos"
            ),
        )
        session.add(visitante)
        await session.flush()
        
        await audit.log_create("visitante", visitante.id_visitante, {
            "tipo_documento": visitante.tipo_documento,
            "numero_documento": visitante.numero_documento,
            "auto_creado": True,
            "datos_ocr": bool(nombres_ocr or apellidos_ocr)
        })
    elif (nombres_ocr or apellidos_ocr) and visitante.nombres.upper() == "PENDIENTE":
        # Completar un visitante que se creó automáticamente sin datos
        anteriores = {
            "nombres": visitante.nombres,
            "apellidos": visitante.apellidos,
            "observaciones": visitante.observaciones,
        }
        if nombres_ocr:
            visitante.nombres = nombres_ocr.title()
        if apellidos_ocr:
            visitante.apellidos = apellidos_ocr.title()
        if visitante.observaciones and "Creado automáticamente" in visitante.observaciones:
            visitante.observaciones = None
        await session.flush()
        await audit.log_update(
            "visitante",
            visitante.id_visitante,
            anteriores,
            {
                "nombres": visitante.nombres,
                "apellidos": visitante.apellidos,
                "observaciones": visitante.observaciones,
            },
            descripcion="Datos del visitante completados con OCR en portería",
        )
    
    if not visitante.activo:
        raise BusinessRuleException("Visitante inactivo - contactar a administración")
    
    # Verificar si ya está en planta
    visita_en_curso = await get_visita_en_curso(session, visitante.id_visitante)
    if visita_en_curso:
        raise ConflictException(f"El visitante {visitante.nombre_completo} YA ESTÁ EN PLANTA (visita #{visita_en_curso.id_visita})")
    
    # Verificar autorización
    autorizacion = await get_autorizacion_vigente(session, visitante.id_visitante, hoy)
    
    # Buscar visita programada hoy sin ingreso
    visita = await get_visita_programada_hoy(session, visitante.id_visitante, hoy)
    
    if not visita:
        # Crear visita automática
        visita = Visita(
            id_visitante=visitante.id_visitante,
            id_autorizacion=autorizacion.id_autorizacion if autorizacion else None,
            fecha_programada=hoy,
            proposito=data.proposito or data.observacion or "Ingreso por portería sin visita previa",
            area_destino=data.area_destino or "PENDIENTE",
            contacto_interno=data.contacto_interno or current_user.nombre_completo,
            estado=EstadoVisitaVisitante.PROGRAMADA,
        )
        session.add(visita)
        await session.flush()
    
    # Registrar ingreso
    visita.ingresado_en = ahora
    visita.ingresado_por_id = current_user.id_chofer
    visita.estado = EstadoVisitaVisitante.EN_PLANTAS
    
    if data.id_chofer_acompanante:
        # Verificar chofer existe y activo
        stmt = select(Chofer).where(Chofer.id_chofer == data.id_chofer_acompanante, Chofer.activo == True)
        result = await session.execute(stmt)
        chofer = result.scalar_one_or_none()
        if not chofer:
            raise NotFoundException("Chofer acompañante", data.id_chofer_acompanante)
        visita.id_chofer_acompanante = data.id_chofer_acompanante
    
    # Generar badge
    import uuid
    visita.badge_numero = f"V-{uuid.uuid4().hex[:8].upper()}"
    visita.badge_entregado = True
    
    if data.observacion:
        visita.observacion_ingreso = data.observacion
    
    await session.commit()
    # Recargar con la relación cargada: tras el commit las columnas quedan
    # expiradas y acceder a ellas fuera del greenlet rompe la serialización.
    stmt = (
        select(Visita)
        .options(selectinload(Visita.visitante), selectinload(Visita.chofer_acompanante))
        .where(Visita.id_visita == visita.id_visita)
        .execution_options(populate_existing=True)
    )
    visita = (await session.execute(stmt)).scalar_one()

    await audit.log_create("visita", visita.id_visita, {
        "visitante_id": visitante.id_visitante,
        "visitante_nombre": visitante.nombre_completo,
        "tipo": "ingreso_rapido",
        "badge": visita.badge_numero,
        "autorizacion_vigente": autorizacion is not None,
    })
    
    logger.info(
        "Ingreso rápido portería",
        extra={
            "visita_id": visita.id_visita,
            "visitante": visitante.nombre_completo,
            "badge": visita.badge_numero,
            "porteria": current_user.brevete,
        }
    )
    
    return visita


@router.post(
    "/porteria/salida-rapida",
    response_model=VisitaRead,
    summary="Registrar SALIDA rápida en portería",
    description="""
    Flujo optimizado:
    1. Escanea badge O DNI
    2. Busca visita EN_PLANTAS
    3. Registra salida con timestamp
    4. Marca badge como devuelto
    """,
    dependencies=[Depends(require_permissions("visita:update"))]
)
async def salida_rapida_porteria(
    data: VisitaSalidaRapida,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    audit = get_audit_logger(session, current_user, None)
    ahora = datetime.now()
    
    # Buscar visita en curso
    visita = None
    
    if data.badge_numero:
        stmt = select(Visita).options(selectinload(Visita.visitante)).where(
            Visita.badge_numero == data.badge_numero,
            Visita.estado == EstadoVisitaVisitante.EN_PLANTAS
        )
        result = await session.execute(stmt)
        visita = result.scalar_one_or_none()
    
    if not visita:
        # Buscar por documento
        if not data.numero_documento:
            raise BusinessRuleException(
                "Indica el número de badge o el documento del visitante"
            )
        visitante = await get_visitante_by_documento(session, data.tipo_documento, data.numero_documento)
        if not visitante:
            raise NotFoundException("Visitante", f"{data.tipo_documento} {data.numero_documento}")
        
        visita = await get_visita_en_curso(session, visitante.id_visitante)
    
    if not visita:
        raise BusinessRuleException("No hay visita en curso para este visitante")
    
    # Registrar salida
    visita.salido_en = ahora
    visita.salido_por_id = current_user.id_chofer
    visita.estado = EstadoVisitaVisitante.FINALIZADA
    visita.badge_devuelto = True
    
    if data.observacion:
        visita.observacion_salida = data.observacion
    
    await session.commit()
    # Recargar con la relación cargada (ver nota en ingreso-rapido)
    stmt = (
        select(Visita)
        .options(selectinload(Visita.visitante), selectinload(Visita.chofer_acompanante))
        .where(Visita.id_visita == visita.id_visita)
        .execution_options(populate_existing=True)
    )
    visita = (await session.execute(stmt)).scalar_one()

    await audit.log_update("visita", visita.id_visita, 
        {"estado": "EN_PLANTAS", "salido_en": None},
        {"estado": "FINALIZADA", "salido_en": ahora.isoformat()},
        descripcion="Salida rápida registrada en portería"
    )
    
    logger.info(
        "Salida rápida portería",
        extra={
            "visita_id": visita.id_visita,
            "visitante": visita.visitante.nombre_completo if visita.visitante else "N/A",
            "duracion_min": visita.duracion_minutos,
            "porteria": current_user.brevete,
        }
    )
    
    return visita


@router.get(
    "/porteria/en-planta",
    response_model=List[VisitaReadSimple],
    summary="Listar visitantes actualmente EN PLANTA",
    description="Lista en tiempo real para control de portería",
    dependencies=[Depends(require_permissions("visita:read"))]
)
async def listar_en_planta(
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Visita).options(
        selectinload(Visita.visitante)
    ).where(
        Visita.estado == EstadoVisitaVisitante.EN_PLANTAS
    ).order_by(Visita.ingresado_en.asc())
    
    result = await session.execute(stmt)
    visitas = result.scalars().all()
    
    return [build_visita_read_simple(v) for v in visitas]


@router.get(
    "/porteria/programadas-hoy",
    response_model=List[VisitaReadSimple],
    summary="Listar visitas programadas para hoy",
    dependencies=[Depends(require_permissions("visita:read"))]
)
async def listar_programadas_hoy(
    session: AsyncSession = Depends(get_async_session)
):
    hoy = date.today()
    stmt = select(Visita).options(
        selectinload(Visita.visitante)
    ).where(
        Visita.fecha_programada == hoy,
        Visita.estado.in_([EstadoVisitaVisitante.PROGRAMADA, EstadoVisitaVisitante.EN_PLANTAS])
    ).order_by(Visita.hora_ingreso_programada.asc().nullslast())
    
    result = await session.execute(stmt)
    visitas = result.scalars().all()
    
    return [build_visita_read_simple(v) for v in visitas]


# ============================================================
# PORTERÍA - OCR para registro automático de visitantes
# ============================================================

@router.post(
    "/porteria/ocr-documento",
    response_model=DocumentoOCRResponse,
    summary="Extraer datos de DNI, Carné de Extranjería, Licencia o Pasaporte via OCR",
    description="""
    Sube una imagen de DNI, Carné de Extranjería, Licencia de conducir (brevete) o Pasaporte
    para extraer automáticamente los datos.
    
    Proceso:
    1. Sube imagen (JPG, PNG, WEBP, max 10MB)
    2. OCR extrae texto (RapidOCR/ONNX, con respaldo EasyOCR)
    3. Parser detecta tipo (DNI/CE/LICENCIA/PASAPORTE) y extrae campos
    4. Retorna datos estructurados listos para registro
    
    Campos extraídos:
    - Tipo documento (DNI/CE/LICENCIA/PASAPORTE/DESCONOCIDO)
    - Número de documento
    - Nombres y apellidos
    - Fecha de nacimiento
    - Sexo (M/F)
    - Fechas de emisión/vencimiento
    - Domicilio
    - Categoría / restricciones (licencia o CE)
    - Confianza del OCR (0-1)
    """,
    dependencies=[Depends(require_permissions("visitante:create"))]
)
async def ocr_documento_visitante(
    file: UploadFile = File(..., description="Imagen del DNI, Carné de Extranjería, Licencia o Pasaporte"),
    current_user: Chofer = Depends(get_current_active_user),
):
    # Validar archivo
    if not file.content_type or not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="El archivo debe ser una imagen (JPG, PNG)")
    
    # Leer archivo
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:  # 10MB max
        raise HTTPException(status_code=400, detail="Archivo muy grande (máx 10MB)")
    
    # Procesar con OCR (CPU intensivo: fuera del event loop)
    try:
        from starlette.concurrency import run_in_threadpool
        from api.v1.services.ocr_service import OcrUnavailableError

        result = await run_in_threadpool(process_document_image, content)
    except OcrUnavailableError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.exception("Error OCR")
        raise HTTPException(status_code=500, detail=f"Error procesando imagen: {str(e)}")
    
    # Validar número de documento según tipo
    if result.tipo_documento == "DNI" and not validate_dni(result.numero_documento):
        result.numero_documento = ""  # Invalidar si no pasa validación
    elif result.tipo_documento == "CE" and not validate_carnet_extranjeria(result.numero_documento):
        result.numero_documento = ""
    elif result.tipo_documento == "LICENCIA" and not validate_licencia(result.numero_documento):
        result.numero_documento = ""
    elif result.tipo_documento == "PASAPORTE" and not validate_pasaporte(result.numero_documento):
        result.numero_documento = ""
    
    # Verificar si ya existe en BD
    visitante_existente = None
    if result.numero_documento:
        from api.v1.endpoints.visitantes import get_visitante_by_documento
        from database import get_async_session_factory

        session_factory = get_async_session_factory()
        async with session_factory() as session:
            visitante_existente = await get_visitante_by_documento(
                session, result.tipo_documento, result.numero_documento
            )
    
    return DocumentoOCRResponse(
        tipo_documento=result.tipo_documento,
        numero_documento=result.numero_documento,
        nombres=result.nombres,
        apellidos=result.apellidos,
        fecha_nacimiento=result.fecha_nacimiento,
        sexo=result.sexo,
        fecha_emision=result.fecha_emision,
        fecha_vencimiento=result.fecha_vencimiento,
        domicilio=result.domicilio,
        restrictivo=result.restrictivo,
        nacionalidad=getattr(result, 'nacionalidad', None),
        categoria=getattr(result, 'categoria', None),
        confianza=round(result.confidence, 2),
        visitante_existente=visitante_existente is not None,
        raw_text=result.raw_text[:500] if result.raw_text else None,
    )


# ============================================================
# ADMINISTRACIÓN - Visitantes (Maestro)
# ============================================================

@router.get(
    "/visitantes",
    response_model=List[VisitanteRead],
    summary="Listar visitantes (Admin)",
    dependencies=[Depends(require_permissions("visitante:read"))]
)
async def list_visitantes(
    q: Optional[str] = Query(None, description="Buscar por documento, nombre, empresa"),
    tipo: Optional[TipoVisitante] = Query(None),
    activo: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Visitante).order_by(Visitante.apellidos, Visitante.nombres)
    
    if q:
        search = f"%{q}%"
        stmt = stmt.where(
            or_(
                Visitante.numero_documento.ilike(search),
                Visitante.nombres.ilike(search),
                Visitante.apellidos.ilike(search),
                Visitante.empresa.ilike(search)
            )
        )
    if tipo:
        stmt = stmt.where(Visitante.tipo_visitante == tipo)
    if activo is not None:
        stmt = stmt.where(Visitante.activo == activo)
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post(
    "/visitantes",
    response_model=VisitanteRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear visitante (Admin)",
    dependencies=[Depends(require_permissions("visitante:create"))]
)
async def create_visitante(
    data: VisitanteCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar documento único
    existing = await get_visitante_by_documento(session, data.tipo_documento, data.numero_documento)
    if existing:
        raise ConflictException(f"Ya existe visitante con {data.tipo_documento} {data.numero_documento}")
    
    visitante = Visitante(**data.model_dump())
    session.add(visitante)
    await session.flush()
    await session.commit()
    
    audit = get_audit_logger(session, current_user, None)
    await audit.log_create("visitante", visitante.id_visitante, data.model_dump())
    
    return visitante


@router.get(
    "/visitantes/{visitante_id}",
    response_model=VisitanteRead,
    summary="Obtener visitante (Admin)",
    dependencies=[Depends(require_permissions("visitante:read"))]
)
async def get_visitante(
    visitante_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Visitante).where(Visitante.id_visitante == visitante_id)
    result = await session.execute(stmt)
    visitante = result.scalar_one_or_none()
    
    if not visitante:
        raise NotFoundException("Visitante", visitante_id)
    
    return visitante


@router.put(
    "/visitantes/{visitante_id}",
    response_model=VisitanteRead,
    summary="Actualizar visitante (Admin)",
    dependencies=[Depends(require_permissions("visitante:update"))]
)
async def update_visitante(
    visitante_id: int,
    data: VisitanteUpdate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Visitante).where(Visitante.id_visitante == visitante_id)
    result = await session.execute(stmt)
    visitante = result.scalar_one_or_none()
    
    if not visitante:
        raise NotFoundException("Visitante", visitante_id)
    
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(visitante, field, value)
    
    await session.commit()
    
    audit = get_audit_logger(session, current_user, None)
    await audit.log_update("visitante", visitante_id, {}, update_data)
    
    return visitante


@router.delete(
    "/visitantes/{visitante_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar visitante (Admin)",
    dependencies=[Depends(require_permissions("visitante:delete"))]
)
async def delete_visitante(
    visitante_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Visitante).where(Visitante.id_visitante == visitante_id)
    result = await session.execute(stmt)
    visitante = result.scalar_one_or_none()
    
    if not visitante:
        raise NotFoundException("Visitante", visitante_id)
    
    # Soft delete - solo desactivar
    visitante.activo = False
    await session.commit()
    
    audit = get_audit_logger(session, current_user, None)
    await audit.log_update("visitante", visitante_id, {"activo": True}, {"activo": False})


# ============================================================
# ADMINISTRACIÓN - Visitas Programadas
# ============================================================

@router.get(
    "/visitas",
    response_model=List[VisitaRead],
    summary="Listar visitas (Admin/Recepción)",
    dependencies=[Depends(require_permissions("visita:read"))]
)
async def list_visitas(
    fecha_desde: Optional[date] = Query(None),
    fecha_hasta: Optional[date] = Query(None),
    estado: Optional[EstadoVisitaVisitante] = Query(None),
    visitante_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Visita).options(
        selectinload(Visita.visitante),
        selectinload(Visita.autorizacion),
        selectinload(Visita.chofer_acompanante),
        selectinload(Visita.vehiculo)
    ).order_by(Visita.fecha_programada.desc(), Visita.hora_ingreso_programada.asc().nullslast())
    
    if fecha_desde:
        stmt = stmt.where(Visita.fecha_programada >= fecha_desde)
    if fecha_hasta:
        stmt = stmt.where(Visita.fecha_programada <= fecha_hasta)
    if estado:
        stmt = stmt.where(Visita.estado == estado)
    if visitante_id:
        stmt = stmt.where(Visita.id_visitante == visitante_id)
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post(
    "/visitas",
    response_model=VisitaRead,
    status_code=status.HTTP_201_CREATED,
    summary="Programar visita (Admin/Recepción)",
    dependencies=[Depends(require_permissions("visita:create"))]
)
async def create_visita(
    data: VisitaCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar visitante
    stmt = select(Visitante).where(Visitante.id_visitante == data.id_visitante)
    result = await session.execute(stmt)
    visitante = result.scalar_one_or_none()
    if not visitante:
        raise NotFoundException("Visitante", data.id_visitante)
    
    # Verificar autorización si se proporciona
    if data.id_autorizacion:
        stmt = select(AutorizacionVisita).where(
            AutorizacionVisita.id_autorizacion == data.id_autorizacion,
            AutorizacionVisita.activa == True
        )
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise NotFoundException("Autorización", data.id_autorizacion)
    
    visita = Visita(**data.model_dump())
    session.add(visita)
    await session.flush()
    await session.commit()
    
    audit = get_audit_logger(session, current_user, None)
    await audit.log_create("visita", visita.id_visita, data.model_dump())
    
    await session.refresh(visita, ["visitante", "autorizacion"])
    return visita


@router.get(
    "/visitas/{visita_id}",
    response_model=VisitaRead,
    summary="Obtener visita",
    dependencies=[Depends(require_permissions("visita:read"))]
)
async def get_visita(
    visita_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Visita).options(
        selectinload(Visita.visitante),
        selectinload(Visita.autorizacion),
        selectinload(Visita.chofer_acompanante),
        selectinload(Visita.vehiculo),
        selectinload(Visita.ingresado_por),
        selectinload(Visita.salido_por),
    ).where(Visita.id_visita == visita_id)
    
    result = await session.execute(stmt)
    visita = result.scalar_one_or_none()
    
    if not visita:
        raise NotFoundException("Visita", visita_id)
    
    return visita


@router.put(
    "/visitas/{visita_id}",
    response_model=VisitaRead,
    summary="Actualizar visita programada",
    dependencies=[Depends(require_permissions("visita:update"))]
)
async def update_visita(
    visita_id: int,
    data: VisitaUpdate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Visita).where(Visita.id_visita == visita_id)
    result = await session.execute(stmt)
    visita = result.scalar_one_or_none()
    
    if not visita:
        raise NotFoundException("Visita", visita_id)
    
    if visita.estado != EstadoVisitaVisitante.PROGRAMADA:
        raise BusinessRuleException("Solo se pueden modificar visitas en estado PROGRAMADA")
    
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(visita, field, value)
    
    await session.commit()
    
    audit = get_audit_logger(session, current_user, None)
    await audit.log_update("visita", visita_id, {}, update_data)
    
    await session.refresh(visita, ["visitante", "autorizacion"])
    return visita


@router.delete(
    "/visitas/{visita_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancelar visita programada",
    dependencies=[Depends(require_permissions("visita:delete"))]
)
async def cancel_visita(
    visita_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Visita).where(Visita.id_visita == visita_id)
    result = await session.execute(stmt)
    visita = result.scalar_one_or_none()
    
    if not visita:
        raise NotFoundException("Visita", visita_id)
    
    if visita.estado != EstadoVisitaVisitante.PROGRAMADA:
        raise BusinessRuleException("Solo se pueden cancelar visitas en estado PROGRAMADA")
    
    visita.estado = EstadoVisitaVisitante.CANCELADA
    await session.commit()
    
    audit = get_audit_logger(session, current_user, None)
    await audit.log_update("visita", visita_id, {"estado": "PROGRAMADA"}, {"estado": "CANCELADA"})


# ============================================================
# ADMINISTRACIÓN - Autorizaciones
# ============================================================

@router.get(
    "/autorizaciones",
    response_model=List[AutorizacionVisitaRead],
    summary="Listar autorizaciones (Admin)",
    dependencies=[Depends(require_permissions("autorizacion:read"))]
)
async def list_autorizaciones(
    visitante_id: Optional[int] = Query(None),
    activa: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(AutorizacionVisita).options(
        selectinload(AutorizacionVisita.visitante),
        selectinload(AutorizacionVisita.autorizado_por),
        selectinload(AutorizacionVisita.vehiculo)
    ).order_by(AutorizacionVisita.fecha_desde.desc())
    
    if visitante_id:
        stmt = stmt.where(AutorizacionVisita.id_visitante == visitante_id)
    if activa is not None:
        stmt = stmt.where(AutorizacionVisita.activa == activa)
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    autorizaciones = result.scalars().all()
    
    return [build_autorizacion_read(auth) for auth in autorizaciones]


@router.post(
    "/autorizaciones",
    response_model=AutorizacionVisitaRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear autorización (Admin)",
    dependencies=[Depends(require_permissions("autorizacion:create"))]
)
async def create_autorizacion(
    data: AutorizacionVisitaCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar visitante
    stmt = select(Visitante).where(Visitante.id_visitante == data.id_visitante)
    result = await session.execute(stmt)
    if not result.scalar_one_or_none():
        raise NotFoundException("Visitante", data.id_visitante)
    
    # Verificar chofer autorizador
    stmt = select(Chofer).where(Chofer.id_chofer == data.autorizado_por_id, Chofer.activo == True)
    result = await session.execute(stmt)
    if not result.scalar_one_or_none():
        raise NotFoundException("Chofer autorizador", data.autorizado_por_id)
    
    # Verificar vehículo si se proporciona
    if data.id_vehiculo:
        stmt = select(Vehiculo).where(Vehiculo.id_vehiculo == data.id_vehiculo)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise NotFoundException("Vehículo", data.id_vehiculo)
    
    # Convertir areas_permitidas a JSON string
    import json
    autorizacion = AutorizacionVisita(
        id_visitante=data.id_visitante,
        # La autorización corresponde al empleado interno seleccionado y validado
        # arriba. La cuenta que ejecuta la operación queda registrada en auditoría.
        autorizado_por_id=data.autorizado_por_id,
        fecha_desde=data.fecha_desde,
        fecha_hasta=data.fecha_hasta,
        areas_permitidas=json.dumps(data.areas_permitidas, ensure_ascii=False),
        requiere_acompanante=data.requiere_acompanante,
        max_visitas_dia=data.max_visitas_dia,
        id_vehiculo=data.id_vehiculo,
        motivo=data.motivo,
        activa=True,
    )
    
    session.add(autorizacion)
    await session.flush()
    await session.commit()
    
    audit = get_audit_logger(session, current_user, None)
    await audit.log_create("autorizacion_visita", autorizacion.id_autorizacion, data.model_dump())
    
    await session.refresh(autorizacion, ["visitante", "autorizado_por", "vehiculo"])
    
    return build_autorizacion_read(autorizacion)


@router.get(
    "/autorizaciones/{autorizacion_id}",
    response_model=AutorizacionVisitaRead,
    summary="Obtener autorización",
    dependencies=[Depends(require_permissions("autorizacion:read"))]
)
async def get_autorizacion(
    autorizacion_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(AutorizacionVisita).options(
        selectinload(AutorizacionVisita.visitante),
        selectinload(AutorizacionVisita.autorizado_por),
        selectinload(AutorizacionVisita.vehiculo)
    ).where(AutorizacionVisita.id_autorizacion == autorizacion_id)
    
    result = await session.execute(stmt)
    autorizacion = result.scalar_one_or_none()
    
    if not autorizacion:
        raise NotFoundException("Autorización", autorizacion_id)
    
    return build_autorizacion_read(autorizacion)


@router.put(
    "/autorizaciones/{autorizacion_id}",
    response_model=AutorizacionVisitaRead,
    summary="Actualizar autorización (Admin)",
    dependencies=[Depends(require_permissions("autorizacion:update"))]
)
async def update_autorizacion(
    autorizacion_id: int,
    data: AutorizacionVisitaUpdate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(AutorizacionVisita).where(AutorizacionVisita.id_autorizacion == autorizacion_id)
    result = await session.execute(stmt)
    autorizacion = result.scalar_one_or_none()
    
    if not autorizacion:
        raise NotFoundException("Autorización", autorizacion_id)
    
    import json
    update_data = data.model_dump(exclude_unset=True)
    
    if "areas_permitidas" in update_data:
        update_data["areas_permitidas"] = json.dumps(update_data["areas_permitidas"], ensure_ascii=False)
    
    for field, value in update_data.items():
        setattr(autorizacion, field, value)
    
    await session.commit()
    
    audit = get_audit_logger(session, current_user, None)
    await audit.log_update("autorizacion_visita", autorizacion_id, {}, update_data)
    
    await session.refresh(autorizacion, ["visitante", "autorizado_por", "vehiculo"])
    
    return build_autorizacion_read(autorizacion)


@router.delete(
    "/autorizaciones/{autorizacion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar autorización (Admin)",
    dependencies=[Depends(require_permissions("autorizacion:delete"))]
)
async def delete_autorizacion(
    autorizacion_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(AutorizacionVisita).where(AutorizacionVisita.id_autorizacion == autorizacion_id)
    result = await session.execute(stmt)
    autorizacion = result.scalar_one_or_none()
    
    if not autorizacion:
        raise NotFoundException("Autorización", autorizacion_id)
    
    autorizacion.activa = False
    await session.commit()
    
    audit = get_audit_logger(session, current_user, None)
    await audit.log_update("autorizacion_visita", autorizacion_id, {"activa": True}, {"activa": False})
