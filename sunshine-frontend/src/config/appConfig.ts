/**
 * Configuración global de la aplicación - Tipos centrales
 * Define toda la configuración visual, reglas de negocio, permisos y validaciones
 */

// ============================================================
// ROLES Y PERMISOS
// ============================================================

export type UserRole = 'admin' | 'moderator' | 'user';

export interface Permission {
  id: string;
  name: string;
  description: string;
  category: 'contenedores' | 'vehiculos' | 'choferes' | 'patio' | 'reportes' | 'configuracion' | 'usuarios';
}

export const PERMISSIONS_CATALOG: Permission[] = [
  // Contenedores
  { id: 'contenedor:create', name: 'Crear contenedores', description: 'Registrar nuevos movimientos de ingreso', category: 'contenedores' },
  { id: 'contenedor:read', name: 'Ver contenedores', description: 'Listar y ver detalles de movimientos', category: 'contenedores' },
  { id: 'contenedor:update', name: 'Actualizar contenedores', description: 'Editar movimientos y registrar salidas', category: 'contenedores' },
  { id: 'contenedor:delete', name: 'Eliminar contenedores', description: 'Borrar registros operativos', category: 'contenedores' },
  { id: 'contenedor:dispatch', name: 'Despachar contenedores', description: 'Confirmar salida y cambiar a DESPACHADO', category: 'contenedores' },
  
  // Vehículos
  { id: 'vehiculo:create', name: 'Crear vehículos', description: 'Registrar ingresos de vehículos', category: 'vehiculos' },
  { id: 'vehiculo:read', name: 'Ver vehículos', description: 'Listar y ver vehículos', category: 'vehiculos' },
  { id: 'vehiculo:update', name: 'Actualizar vehículos', description: 'Editar datos de vehículos', category: 'vehiculos' },
  
  // Choferes
  { id: 'chofer:create', name: 'Crear choferes', description: 'Registrar nuevos choferes', category: 'choferes' },
  { id: 'chofer:read', name: 'Ver choferes', description: 'Listar y buscar choferes', category: 'choferes' },
  { id: 'chofer:update', name: 'Actualizar choferes', description: 'Editar datos de choferes', category: 'choferes' },
  
  // Patio
  { id: 'patio:read', name: 'Ver patio', description: 'Acceso al módulo de patio', category: 'patio' },
  { id: 'patio:update', name: 'Gestionar patio', description: 'Cambiar estados en patio', category: 'patio' },
  
  // Reportes
  { id: 'reportes:read', name: 'Ver reportes', description: 'Acceso a reportes y exportaciones', category: 'reportes' },
  { id: 'reportes:export', name: 'Exportar reportes', description: 'Descargar CSV/PDF', category: 'reportes' },
  
  // Configuración
  { id: 'config:read', name: 'Ver configuración', description: 'Acceso al panel de configuración', category: 'configuracion' },
  { id: 'config:write', name: 'Editar configuración', description: 'Modificar reglas, campos, visual', category: 'configuracion' },
  
  // Usuarios
  { id: 'usuario:create', name: 'Crear usuarios', description: 'Registrar nuevos usuarios del sistema', category: 'usuarios' },
  { id: 'usuario:read', name: 'Ver usuarios', description: 'Listar usuarios', category: 'usuarios' },
  { id: 'usuario:update', name: 'Actualizar usuarios', description: 'Editar roles y permisos', category: 'usuarios' },
  { id: 'usuario:delete', name: 'Eliminar usuarios', description: 'Desactivar/borrar usuarios', category: 'usuarios' },
];

export const ROLE_PERMISSIONS: Record<UserRole, string[]> = {
  admin: PERMISSIONS_CATALOG.map(p => p.id),
  moderator: [
    'contenedor:create', 'contenedor:read', 'contenedor:update', 'contenedor:dispatch',
    'vehiculo:create', 'vehiculo:read', 'vehiculo:update',
    'chofer:create', 'chofer:read', 'chofer:update',
    'patio:read', 'patio:update',
    'reportes:read', 'reportes:export',
    'config:read',
  ],
  user: [
    'contenedor:create', 'contenedor:read', 'contenedor:dispatch',
    'vehiculo:read',
    'chofer:read',
    'patio:read',
    'reportes:read',
  ],
};

// ============================================================
// FLUJO DE REGISTRO - STATE MACHINE
// ============================================================

export type FlowStep = 'container' | 'vehicle' | 'driver' | 'complete';

export interface FlowStepConfig {
  step: FlowStep;
  title: string;
  description: string;
  icon: string;
  requiredFields: string[];
  optionalFields: string[];
  validationRules: ValidationRule[];
  autoAdvance: boolean; // si avanza automáticamente al completar
}

export const DEFAULT_FLOW_CONFIG: FlowStepConfig[] = [
  {
    step: 'container',
    title: 'Contenedor',
    description: 'Identifica el contenedor. Si no existe, se registrará en el catálogo.',
    icon: 'package',
    requiredFields: ['codigo_contenedor', 'fecha', 'hora_ingreso', 'motivo'],
    optionalFields: [],
    validationRules: [
      { field: 'codigo_contenedor', type: 'required', message: 'El código del contenedor es obligatorio' },
      { field: 'codigo_contenedor', type: 'pattern', value: '^[A-Z0-9]{11}$', message: 'Código ISO inválido (11 alfanuméricos)' },
      { field: 'fecha', type: 'required', message: 'La fecha es obligatoria' },
      { field: 'fecha', type: 'maxToday', message: 'La fecha no puede ser futura' },
      { field: 'hora_ingreso', type: 'required', message: 'La hora de ingreso es obligatoria' },
      { field: 'motivo', type: 'enum', value: ['EXPORTACIÓN', 'TRASLADO'], message: 'Motivo debe ser EXPORTACIÓN o TRASLADO' },
    ],
    autoAdvance: true,
  },
  {
    step: 'vehicle',
    title: 'Unidad / Vehículo',
    description: 'Registra la placa del tracto, carreta y datos de la unidad de transporte.',
    icon: 'truck',
    requiredFields: ['placa_tracto'],
    optionalFields: ['placa_carreta', 'marca', 'empresa_transportista'],
    validationRules: [
      { field: 'placa_tracto', type: 'required', message: 'La placa del tracto es obligatoria' },
      { field: 'placa_tracto', type: 'pattern', value: '^[A-Z0-9\\-]{6,15}$', message: 'Formato de placa inválido' },
      { field: 'placa_carreta', type: 'pattern', value: '^[A-Z0-9\\-]{6,15}$', message: 'Formato de placa inválido' },
    ],
    autoAdvance: true,
  },
  {
    step: 'driver',
    title: 'Chofer',
    description: 'Selecciona o registra el chofer responsable. Se autocompletan sus datos y últimos vehículos.',
    icon: 'user',
    requiredFields: ['id_chofer', 'conductor', 'brevete'],
    optionalFields: [],
    validationRules: [
      { field: 'id_chofer', type: 'required', message: 'Debe seleccionar un chofer' },
      { field: 'brevete', type: 'pattern', value: '^Q[0-9]{8}$', message: 'Breveté formato inválido (Q + 8 dígitos)' },
    ],
    autoAdvance: true,
  },
];

// ============================================================
// CAMPOS DEL FORMULARIO - DEFINICIÓN DINÁMICA
// ============================================================

export type FieldType = 
  | 'text' | 'number' | 'date' | 'time' | 'select' | 'search' 
  | 'textarea' | 'radio' | 'checkbox' | 'file' | 'hidden';

export interface FieldConfig {
  key: string;
  label: string;
  type: FieldType;
  placeholder?: string;
  required: boolean;
  readonly: boolean;
  visible: boolean;
  step: FlowStep;
  section: string;
  order: number;
  validation: ValidationRule[];
  options?: { value: string; label: string }[];
  dependsOn?: { field: string; value: any }[]; // visibilidad condicional
  autocomplete?: boolean;
  autocompleteSource?: 'last_move' | 'catalog' | 'drivers';
  helpText?: string;
  defaultValue?: any;
}

export interface ValidationRule {
  field: string;
  type: 'required' | 'min' | 'max' | 'minLength' | 'maxLength' | 'pattern' | 'enum' | 'custom' | 'maxToday' | 'minToday' | 'unique';
  value?: any;
  message: string;
  asyncValidator?: string; // nombre de validador async en backend
}

// Configuración por defecto de campos
export const DEFAULT_FIELD_CONFIG: FieldConfig[] = [
  // PASO 1: CONTENEDOR
  { key: 'codigo_contenedor', label: 'Código del contenedor', type: 'search', required: true, readonly: false, visible: true, step: 'container', section: 'operacion', order: 1, validation: [], options: [], autocomplete: true, autocompleteSource: 'catalog', helpText: 'Código ISO 11 caracteres (ej. MSKU1234567)' },
  { key: 'fecha', label: 'Fecha', type: 'date', required: true, readonly: false, visible: true, step: 'container', section: 'operacion', order: 2, validation: [], helpText: 'Fecha de ingreso al patio' },
  { key: 'hora_ingreso', label: 'Hora de ingreso', type: 'time', required: true, readonly: false, visible: true, step: 'container', section: 'operacion', order: 3, validation: [], helpText: 'Hora exacta de llegada' },
  { key: 'motivo', label: 'Motivo', type: 'select', required: true, readonly: false, visible: true, step: 'container', section: 'operacion', order: 4, validation: [], options: [{ value: 'EXPORTACIÓN', label: 'EXPORTACIÓN' }, { value: 'TRASLADO', label: 'TRASLADO' }], helpText: 'Tipo de operación' },
  
  // PASO 2: VEHÍCULO
  { key: 'placa_tracto', label: 'Placa tracto', type: 'text', required: true, readonly: false, visible: true, step: 'vehicle', section: 'transporte', order: 1, validation: [], autocomplete: true, autocompleteSource: 'last_move', helpText: 'Placa del cabezal (ej. F0F-711)' },
  { key: 'placa_carreta', label: 'Placa carreta', type: 'text', required: false, readonly: false, visible: true, step: 'vehicle', section: 'transporte', order: 2, validation: [], autocomplete: true, autocompleteSource: 'last_move', helpText: 'Placa del chasis/carreta (opcional)' },
  { key: 'marca', label: 'Marca', type: 'text', required: false, readonly: false, visible: true, step: 'vehicle', section: 'transporte', order: 3, validation: [], autocomplete: true, autocompleteSource: 'last_move', helpText: 'Marca de la unidad' },
  { key: 'empresa_transportista', label: 'Empresa transportista', type: 'text', required: false, readonly: false, visible: true, step: 'vehicle', section: 'transporte', order: 4, validation: [], autocomplete: true, autocompleteSource: 'last_move', helpText: 'Empresa propietaria de la unidad' },
  
  // PASO 3: CHOFER
  { key: 'id_chofer', label: 'Chofer responsable', type: 'search', required: true, readonly: false, visible: true, step: 'driver', section: 'chofer', order: 1, validation: [], autocomplete: true, autocompleteSource: 'drivers', helpText: 'Buscar por nombre o brevete' },
  { key: 'conductor', label: 'Apellidos y nombres', type: 'text', required: true, readonly: true, visible: true, step: 'driver', section: 'chofer', order: 2, validation: [], helpText: 'Se autocompleta al seleccionar chofer' },
  { key: 'brevete', label: 'Breveté', type: 'text', required: true, readonly: true, visible: true, step: 'driver', section: 'chofer', order: 3, validation: [], helpText: 'Formato Q + 8 dígitos' },
  
  // CAMPOS ADICIONALES (solo en edición o salida con hora)
  { key: 'placa_carreta', label: 'Placa carreta', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'salida', order: 1, validation: [], helpText: 'Placa de la carreta' },
  { key: 'marca', label: 'Marca', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'salida', order: 2, validation: [], helpText: 'Marca de la unidad' },
  { key: 'empresa_transportista', label: 'Empresa transportista', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'salida', order: 3, validation: [], helpText: 'Empresa transportista' },
  { key: 'guia_transportista', label: 'Guía transportista N°', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'salida', order: 4, validation: [], helpText: 'Número de guía de remisión' },
  { key: 'guia_sunshine', label: 'Guía Sunshine N°', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'salida', order: 5, validation: [], helpText: 'Guía interna Sunshine' },
  { key: 'nave', label: 'Nave', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'salida', order: 6, validation: [], helpText: 'Nombre de la nave' },
  { key: 'precinto_sunshine', label: 'N° precinto Sunshine', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'salida', order: 7, validation: [], helpText: 'Precinto de Sunshine Export' },
  { key: 'precinto_senasa', label: 'N° precinto SENASA', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'salida', order: 8, validation: [], helpText: 'Precinto sanitario SENASA' },
  { key: 'precinto_aphis', label: 'N° precinto APHIS', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'salida', order: 9, validation: [], helpText: 'Precinto APHIS (USDA)' },
  { key: 'contenido', label: 'Contenido', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'salida', order: 10, validation: [], helpText: 'Descripción de la carga (ej. Mango fresco)' },
  { key: 'destino', label: 'Destino', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'salida', order: 11, validation: [], helpText: 'Puerto o destino final' },
  
  // CAMPOS DE ESTADO Y OBSERVACIONES
  { key: 'estado', label: 'Estado operativo', type: 'radio', required: true, readonly: false, visible: true, step: 'complete', section: 'estado', order: 1, validation: [], options: [{ value: 'PATIO', label: 'En patio' }, { value: 'DESPACHADO', label: 'Despachado' }, { value: 'RETENIDO', label: 'Retenido' }], helpText: 'Situación actual del contenedor' },
  { key: 'nota_estado', label: 'Nota / motivo del estado', type: 'text', required: false, readonly: false, visible: true, step: 'complete', section: 'estado', order: 2, validation: [], dependsOn: [{ field: 'estado', value: 'RETENIDO' }], helpText: 'Obligatorio si estado es RETENIDO' },
  { key: 'observacion', label: 'Observaciones', type: 'textarea', required: false, readonly: false, visible: true, step: 'complete', section: 'estado', order: 3, validation: [], helpText: 'Notas operativas, incidencias...' },
  
  // CAMPOS OCULTOS / SISTEMA
  { key: 'id_registro', label: '', type: 'hidden', required: false, readonly: true, visible: false, step: 'complete', section: 'system', order: 99, validation: [] },
  { key: 'id_contenedor', label: '', type: 'hidden', required: false, readonly: true, visible: false, step: 'complete', section: 'system', order: 99, validation: [] },
  { key: 'creado_en', label: '', type: 'hidden', required: false, readonly: true, visible: false, step: 'complete', section: 'system', order: 99, validation: [] },
  { key: 'actualizado_en', label: '', type: 'hidden', required: false, readonly: true, visible: false, step: 'complete', section: 'system', order: 99, validation: [] },
];

// ============================================================
// CONFIGURACIÓN VISUAL / BRANDING
// ============================================================

export interface VisualConfig {
  appName: string;
  logoUrl: string;
  faviconUrl: string;
  primaryColor: string;
  secondaryColor: string;
  accentColor: string;
  backgroundColor: string;
  fontFamily: string;
  borderRadius: 'none' | 'sm' | 'md' | 'lg' | 'full';
  compactMode: boolean;
  sidebarCollapsed: boolean;
  theme: 'light' | 'dark' | 'system';
  customCss?: string;
}

export const DEFAULT_VISUAL_CONFIG: VisualConfig = {
  appName: 'SUNSHINE CONTROL',
  logoUrl: '/images/sunshine-logo.jpg',
  faviconUrl: '/favicon.ico',
  primaryColor: '#E8751A', // sunshine-600
  secondaryColor: '#F5A623', // sunshine-500
  accentColor: '#10B981', // emerald-500
  backgroundColor: '#F9FAFB', // gray-50
  fontFamily: 'Inter, system-ui, sans-serif',
  borderRadius: 'md',
  compactMode: false,
  sidebarCollapsed: false,
  theme: 'light',
};

// ============================================================
// MENÚS Y NAVEGACIÓN
// ============================================================

export interface MenuItem {
  id: string;
  label: string;
  icon: string;
  path: string;
  roles: UserRole[];
  permissions: string[];
  order: number;
  children?: MenuItem[];
  badge?: { text: string; color: string };
  enabled: boolean;
}

export const DEFAULT_MENU_CONFIG: MenuItem[] = [
  { id: 'dashboard', label: 'Dashboard', icon: 'layout-dashboard', path: '/dashboard', roles: ['admin', 'moderator', 'user'], permissions: [], order: 1, enabled: true },
  { id: 'movimientos', label: 'Movimientos', icon: 'package', path: '/movimientos/contenedores', roles: ['admin', 'moderator', 'user'], permissions: ['contenedor:read'], order: 2, enabled: true },
  { id: 'vehiculos', label: 'Vehículos', icon: 'truck', path: '/movimientos/vehiculos', roles: ['admin', 'moderator', 'user'], permissions: ['vehiculo:read'], order: 3, enabled: true },
  { id: 'choferes', label: 'Choferes', icon: 'users', path: '/choferes', roles: ['admin', 'moderator', 'user'], permissions: ['chofer:read'], order: 4, enabled: true },
  { id: 'patio', label: 'Patio', icon: 'warehouse', path: '/patio/contenedores', roles: ['admin', 'moderator', 'user'], permissions: ['patio:read'], order: 5, enabled: true },
  { id: 'visitantes', label: 'Visitantes', icon: 'user-plus', path: '/visitantes', roles: ['admin', 'moderator', 'user'], permissions: [], order: 6, enabled: true },
  { id: 'porteria', label: 'Portería', icon: 'door-open', path: '/porteria', roles: ['admin', 'moderator', 'user'], permissions: [], order: 7, enabled: true },
  { id: 'catalogo', label: 'Catálogos', icon: 'database', path: '/catalogo', roles: ['admin', 'moderator'], permissions: ['contenedor:read', 'vehiculo:read'], order: 8, enabled: true },
  { id: 'reportes', label: 'Reportes', icon: 'file-text', path: '/reportes', roles: ['admin', 'moderator', 'user'], permissions: ['reportes:read'], order: 9, enabled: true },
  { id: 'configuracion', label: 'Configuración', icon: 'settings', path: '/configuracion', roles: ['admin', 'moderator'], permissions: ['config:read'], order: 10, enabled: true },
  { id: 'usuarios', label: 'Usuarios', icon: 'user-cog', path: '/configuracion/usuarios', roles: ['admin'], permissions: ['usuario:read'], order: 11, enabled: true },
];

// ============================================================
// CATEGORÍAS, ETIQUETAS, ARCHIVOS ADJUNTOS
// ============================================================

export interface Category {
  id: string;
  name: string;
  color: string;
  icon?: string;
  description?: string;
  entityTypes: ('contenedor' | 'vehiculo' | 'chofer' | 'movimiento')[];
  active: boolean;
}

export interface Tag {
  id: string;
  name: string;
  color: string;
  entityTypes: ('contenedor' | 'vehiculo' | 'chofer' | 'movimiento')[];
  active: boolean;
}

export interface Attachment {
  id: string;
  entityType: 'contenedor' | 'vehiculo' | 'chofer' | 'movimiento';
  entityId: number;
  fileName: string;
  fileUrl: string;
  mimeType: string;
  size: number;
  uploadedBy: number;
  uploadedAt: string;
  category: 'documento' | 'foto' | 'plano' | 'certificado' | 'otro';
  description?: string;
}

// ============================================================
// NOTIFICACIONES
// ============================================================

export type NotificationChannel = 'in_app' | 'email' | 'webhook' | 'sms';

export interface NotificationRule {
  id: string;
  name: string;
  trigger: 'movement_created' | 'movement_dispatched' | 'movement_retained' | 'driver_assigned' | 'container_overdue' | 'daily_summary';
  conditions: Record<string, any>;
  channels: NotificationChannel[];
  recipients: { type: 'role' | 'user' | 'email'; value: string }[];
  template: string;
  active: boolean;
  cooldownMinutes: number;
}

export interface Notification {
  id: string;
  userId: number;
  type: string;
  title: string;
  message: string;
  data?: Record<string, any>;
  read: boolean;
  createdAt: string;
  actionUrl?: string;
}

// ============================================================
// BÚSQUEDA Y FILTROS AVANZADOS
// ============================================================

export interface SavedFilter {
  id: string;
  name: string;
  entityType: 'contenedor' | 'vehiculo' | 'chofer' | 'movimiento';
  filters: Record<string, any>;
  columns: string[];
  sortBy: string;
  sortOrder: 'asc' | 'desc';
  isDefault: boolean;
  userId: number;
  shared: boolean;
}

// ============================================================
// REPORTES Y MÉTRICAS
// ============================================================

export interface ReportConfig {
  id: string;
  name: string;
  description: string;
  entityType: 'contenedor' | 'vehiculo' | 'chofer' | 'movimiento';
  query: string; // SQL o DSL de consulta
  parameters: { key: string; label: string; type: 'date' | 'dateRange' | 'select' | 'text' | 'number'; required: boolean; options?: { value: string; label: string }[] }[];
  columns: { key: string; label: string; format?: 'date' | 'time' | 'number' | 'currency' | 'percentage' }[];
  chartType?: 'bar' | 'line' | 'pie' | 'area' | 'table';
  chartConfig?: { xAxis: string; yAxis: string; groupBy?: string };
  schedule?: { frequency: 'daily' | 'weekly' | 'monthly'; recipients: string[]; format: 'csv' | 'pdf' | 'excel' };
  roles: UserRole[];
}

export interface DashboardMetric {
  id: string;
  label: string;
  value: number | string;
  trend?: { value: number; direction: 'up' | 'down' | 'stable'; period: string };
  icon: string;
  color: string;
  drillDownPath?: string;
}

// ============================================================
// CONFIGURACIÓN GLOBAL COMPLETA
// ============================================================

export interface AppConfig {
  version: string;
  updatedAt: string;
  updatedBy: number;
  flow: FlowStepConfig[];
  fields: FieldConfig[];
  visual: VisualConfig;
  menus: MenuItem[];
  categories: Category[];
  tags: Tag[];
  notificationRules: NotificationRule[];
  reports: ReportConfig[];
  dashboardMetrics: DashboardMetric[];
  savedFilters: SavedFilter[];
  systemSettings: {
    allowPublicRegistration: boolean;
    sessionTimeoutMinutes: number;
    maxFileSizeMB: number;
    allowedFileTypes: string[];
    autoDispatchEnabled: boolean;
    defaultMotive: 'EXPORTACIÓN' | 'TRASLADO';
    timeZone: string;
    dateFormat: string;
    timeFormat: string;
    currency: string;
    language: string;
  };
}

export const DEFAULT_APP_CONFIG: AppConfig = {
  version: '2.1.0',
  updatedAt: new Date().toISOString(),
  updatedBy: 0,
  flow: DEFAULT_FLOW_CONFIG,
  fields: DEFAULT_FIELD_CONFIG,
  visual: DEFAULT_VISUAL_CONFIG,
  menus: DEFAULT_MENU_CONFIG,
  categories: [],
  tags: [],
  notificationRules: [],
  reports: [],
  dashboardMetrics: [
    { id: 'total_movements', label: 'Total Movimientos', value: 0, icon: 'package', color: 'blue', drillDownPath: '/movimientos/contenedores' },
    { id: 'in_yard', label: 'En Patio', value: 0, icon: 'warehouse', color: 'sky', drillDownPath: '/patio/contenedores' },
    { id: 'dispatched', label: 'Despachados', value: 0, icon: 'check-circle', color: 'emerald', drillDownPath: '/movimientos/contenedores?estado=DESPACHADO' },
    { id: 'retained', label: 'Retenidos', value: 0, icon: 'alert-triangle', color: 'amber', drillDownPath: '/movimientos/contenedores?estado=RETENIDO' },
    { id: 'active_drivers', label: 'Choferes Activos', value: 0, icon: 'users', color: 'violet' },
    { id: 'vehicles_today', label: 'Vehículos Hoy', value: 0, icon: 'truck', color: 'orange' },
  ],
  savedFilters: [],
  systemSettings: {
    allowPublicRegistration: false,
    sessionTimeoutMinutes: 480,
    maxFileSizeMB: 10,
    allowedFileTypes: ['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'xls', 'xlsx'],
    autoDispatchEnabled: false,
    defaultMotive: 'EXPORTACIÓN',
    timeZone: 'America/Lima',
    dateFormat: 'DD/MM/YYYY',
    timeFormat: 'HH:mm',
    currency: 'PEN',
    language: 'es-PE',
  },
};
