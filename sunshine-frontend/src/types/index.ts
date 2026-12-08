export interface PaginatedResponse<T> {
  data: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface ApiError {
  error: string
  message: string
  code: string
}

export interface Chofer {
  id_chofer: number
  brevete: string
  nombres: string
  apellidos: string
  nombre_completo: string
  password_hash?: string
  activo: boolean
  creado_en: string
  actualizado_en: string
}

export interface ChoferCreate {
  brevete: string
  nombres: string
  apellidos: string
  password: string
}

export interface ChoferUpdate {
  nombres?: string
  apellidos?: string
  password?: string
  activo?: boolean
}

export interface TipoVehiculo {
  id_tipo_vehiculo: number
  nombre: 'CAMIONETA' | 'CAMION'
  creado_en: string
  actualizado_en: string
}

export interface CategoriaVehiculo {
  id_categoria: number
  nombre: 'PLANTA' | 'INTERNO' | 'EXTERNO'
  creado_en: string
  actualizado_en: string
}

export interface Vehiculo {
  id_vehiculo: number
  id_tipo_vehiculo: number
  id_categoria: number
  placa: string
  marca: string
  modelo: string
  tipo_vehiculo?: TipoVehiculo
  categoria?: CategoriaVehiculo
  estado_actual?: 'DENTRO' | 'FUERA'
  creado_en: string
  actualizado_en: string
}

export interface VehiculoCreate {
  id_tipo_vehiculo: number
  id_categoria: number
  placa: string
  marca: string
  modelo: string
}

export interface VehiculoUpdate {
  id_tipo_vehiculo?: number
  id_categoria?: number
  placa?: string
  marca?: string
  modelo?: string
}

export interface IngresoVehiculo {
  id_ingreso: number
  id_vehiculo: number
  id_chofer: number
  ingresado_en: string
  procedencia: string
  observacion_condicion?: string
  estado: 'DENTRO' | 'SALIO'
  vehiculo?: Vehiculo
  chofer?: Chofer
  salida?: SalidaVehiculo
  fotos?: FotoIngresoVehiculo[]
  creado_en: string
  actualizado_en: string
}

export interface IngresoVehiculoCreate {
  id_vehiculo: number
  id_chofer: number
  ingresado_en: string
  procedencia: string
  observacion_condicion?: string
}

export interface SalidaVehiculo {
  id_salida: number
  id_ingreso: number
  id_chofer: number
  salido_en: string
  destino: string
  observacion?: string
  ingreso?: IngresoVehiculo
  chofer?: Chofer
  creado_en: string
  actualizado_en: string
}

export interface SalidaVehiculoCreate {
  id_ingreso: number
  id_chofer: number
  salido_en: string
  destino: string
  observacion?: string
}

export interface FotoIngresoVehiculo {
  id_foto: number
  id_ingreso: number
  ruta_archivo: string
  tipo_mime: string
  tamano_bytes: number
  hash_sha256: string
  tomada_en: string
  registrada_por?: string
  creado_en: string
  actualizado_en: string
}

export interface Contenedor {
  id_contenedor: number
  placa_tracto: string
  placa_carreta: string
  marca_contenedor: string
  creado_en: string
  actualizado_en: string
  estado_actual?: 'DENTRO' | 'FUERA'
}

export interface ContenedorCreate {
  placa_tracto: string
  placa_carreta: string
  marca_contenedor: string
}

export interface IngresoContenedor {
  id_ingreso: number
  id_contenedor: number
  id_chofer: number
  ingresado_en: string
  observacion?: string
  estado: 'DENTRO' | 'SALIO'
  contenedor?: Contenedor
  chofer?: Chofer
  salida?: SalidaContenedor
  creado_en: string
  actualizado_en: string
}

export interface IngresoContenedorCreate {
  id_contenedor: number
  id_chofer: number
  ingresado_en: string
  observacion?: string
}

export interface SalidaContenedor {
  id_salida: number
  id_ingreso: number
  salido_en: string
  tipo_producto: string
  destino: string
  observacion?: string
  id_naviera?: number
  id_tipo_nave?: number
  ingreso?: IngresoContenedor
  naviera?: Naviera
  tipo_nave?: TipoNave
  precintos?: Precinto[]
  guias_remision?: GuiaRemision[]
  creado_en: string
  actualizado_en: string
}

export interface SalidaContenedorCreate {
  id_ingreso: number
  salido_en: string
  tipo_producto: string
  destino: string
  observacion?: string
  id_naviera?: number
  id_tipo_nave?: number
}

export interface Naviera {
  id_naviera: number
  nombre: string
  creado_en: string
  actualizado_en: string
}

export interface NavieraCreate {
  nombre: string
}

export interface TipoNave {
  id_tipo_nave: number
  nombre: string
  creado_en: string
  actualizado_en: string
}

export interface TipoNaveCreate {
  nombre: string
}

export interface Precinto {
  id_precinto: number
  id_salida: number
  tipo: 'SUNSHINE' | 'APHIS' | 'SENASA'
  codigo: string
  creado_en: string
  actualizado_en: string
}

export interface PrecintoCreate {
  id_salida: number
  tipo: 'SUNSHINE' | 'APHIS' | 'SENASA'
  codigo: string
}

export interface GuiaRemision {
  id_guia: number
  id_salida: number
  numero: string
  creado_en: string
  actualizado_en: string
}

export interface GuiaRemisionCreate {
  id_salida: number
  numero: string
}

export interface Visitante {
  id_visitante: number
  tipo_documento: string
  numero_documento: string
  nombres: string
  apellidos: string
  telefono?: string
  email?: string
  empresa?: string
  cargo?: string
  tipo_visitante: string
  activo: boolean
  observaciones?: string
  creado_en: string
  actualizado_en: string
}

export interface VisitanteCreate {
  tipo_documento: string
  numero_documento: string
  nombres: string
  apellidos: string
  telefono?: string
  email?: string
  empresa?: string
  cargo?: string
  tipo_visitante: string
  observaciones?: string
}

export interface Visita {
  id_visita: number
  id_visitante: number
  id_autorizacion?: number
  id_chofer_acompanante?: number
  id_vehiculo?: number
  fecha_programada: string
  hora_ingreso_programada?: string
  hora_salida_programada?: string
  ingresado_en?: string
  salido_en?: string
  ingresado_por_id?: number
  salido_por_id?: number
  estado: 'PROGRAMADA' | 'EN_PLANTAS' | 'FINALIZADA' | 'CANCELADA' | 'EXPIRADA'
  proposito: string
  area_destino: string
  contacto_interno: string
  observacion_ingreso?: string
  observacion_salida?: string
  badge_numero?: string
  badge_entregado: boolean
  badge_devuelto: boolean
  visitante?: Visitante
  chofer_acompanante?: Chofer
  vehiculo?: Vehiculo
  autorizacion?: AutorizacionVisita
  creado_en: string
  actualizado_en: string
}

export interface VisitaCreate {
  id_visitante: number
  fecha_programada: string
  hora_ingreso_programada?: string
  hora_salida_programada?: string
  proposito: string
  area_destino: string
  contacto_interno: string
  id_autorizacion?: number
  id_chofer_acompanante?: number
  id_vehiculo?: number
}

export interface VisitaIngresoRapido {
  tipo_documento: string
  numero_documento: string
  proposito: string
  area_destino: string
  contacto_interno: string
  id_chofer_acompanante?: number
  id_vehiculo?: number
  observacion_ingreso?: string
}

export interface VisitaSalidaRapida {
  tipo_documento: string
  numero_documento: string
  badge_numero?: string
  observacion?: string
}

export interface AutorizacionVisita {
  id_autorizacion: number
  id_visitante: number
  autorizado_por_id: number
  fecha_desde: string
  fecha_hasta: string
  areas_permitidas: string
  requiere_acompanante: boolean
  max_visitas_dia: number
  id_vehiculo?: number
  activa: boolean
  motivo: string
  visitante?: Visitante
  autorizado_por?: Chofer
  vehiculo?: Vehiculo
  creado_en: string
  actualizado_en: string
}

export interface AutorizacionVisitaCreate {
  id_visitante: number
  fecha_desde: string
  fecha_hasta: string
  areas_permitidas: string[]
  requiere_acompanante: boolean
  max_visitas_dia: number
  id_vehiculo?: number
  motivo: string
}

export interface EstadoPatio {
  value: 'EN_PATIO' | 'EN_OBSERVACION' | 'RETENIDO' | 'EN_CARGA' | 'DESPACHADO' | 'EN_TRANSITO'
  label: string
  color: string
  icon: string
  descripcion: string
}

export interface EstadoPatioVehiculo {
  id_estado: number
  id_ingreso: number
  estado: string
  zona?: string
  posicion?: string
  motivo_retencion?: string
  detalle_retencion?: string
  registrado_por_id?: number
  fecha_estado_actual: string
  fecha_ingreso_patio: string
  fecha_despacho?: string
  fecha_salida_patio?: string
  observaciones?: string
  ingreso?: IngresoVehiculo
  registrado_por?: Chofer
  historial?: HistorialPatioVehiculo[]
}

export interface HistorialPatioVehiculo {
  id_historial: number
  id_estado_patio: number
  tipo_movimiento: string
  estado_anterior?: string
  estado_nuevo: string
  realizado_por_id?: number
  realizado_en: string
  motivo?: string
  observaciones?: string
  zona?: string
  posicion?: string
  metadata_json?: string
  estado_patio?: EstadoPatioVehiculo
  realizado_por?: Chofer
}

export interface EstadoPatioContenedor {
  id_estado: number
  id_ingreso: number
  estado: string
  zona?: string
  posicion?: string
  motivo_retencion?: string
  detalle_retencion?: string
  precintos_verificados: boolean
  precintos_intactos?: boolean
  temperatura_registro?: number
  temperatura_actual?: number
  registrado_por_id?: number
  fecha_estado_actual: string
  fecha_ingreso_patio: string
  fecha_despacho?: string
  fecha_salida_patio?: string
  observaciones?: string
  ingreso?: IngresoContenedor
  registrado_por?: Chofer
  historial?: HistorialPatioContenedor[]
}

export interface HistorialPatioContenedor {
  id_historial: number
  id_estado_patio: number
  tipo_movimiento: string
  estado_anterior?: string
  estado_nuevo: string
  realizado_por_id?: number
  realizado_en: string
  motivo?: string
  observaciones?: string
  zona?: string
  posicion?: string
  metadata_json?: string
  estado_patio?: EstadoPatioContenedor
  realizado_por?: Chofer
}

export interface DashboardStats {
  total_vehiculos: number
  total_contenedores: number
  total_choferes: number
  vehiculos_dentro: number
  contenedores_dentro: number
  ingresos_hoy: number
  salidas_hoy: number
}

export interface PorteriaDashboard {
  visitas_programadas_hoy: number
  visitas_en_planta: number
  visitas_pendientes_salida: number
  alertas: AlertaPorteria[]
}

export interface AlertaPorteria {
  tipo: 'SIN_AUTORIZACION' | 'EXPIRADA' | 'CHOFIER_SIN_BREVETE' | 'VEHICULO_NO_AUTORIZADO'
  mensaje: string
  nivel: 'info' | 'warning' | 'danger'
  recurso_tipo: string
  recurso_id: number
}

export interface BusquedaVisitanteRapida {
  visitante: Visitante | null
  autorizacion_vigente: boolean
  visita_programada_hoy: Visita | null
  visita_en_curso: Visita | null
  alertas: string[]
}

export type EstadoVisita = 'PROGRAMADA' | 'EN_PLANTAS' | 'FINALIZADA' | 'CANCELADA' | 'EXPIRADA'
export type EstadoVisitaVehiculo = 'DENTRO' | 'FUERA'
export type EstadoVisitaContenedor = 'DENTRO' | 'FUERA'
export type EstadoPatioValue = 'EN_PATIO' | 'EN_OBSERVACION' | 'RETENIDO' | 'EN_CARGA' | 'DESPACHADO' | 'EN_TRANSITO'
export type TipoVisitante = 'PROVEEDOR' | 'CLIENTE' | 'AUDITOR' | 'CONTRATISTA' | 'TRANSPORTISTA' | 'VISITA_GENERAL'
export type TipoPrecinto = 'SUNSHINE' | 'APHIS' | 'SENASA'
export type EstadoPatioValuePatio = 'EN_PATIO' | 'EN_OBSERVACION' | 'RETENIDO' | 'EN_CARGA' | 'DESPACHADO' | 'EN_TRANSITO'