/**
 * Wizard de registro estricto: Container → Vehicle → Driver
 * Cada paso valida antes de avanzar, no permite saltos
 */

import { useEffect, useCallback } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { 
  ChevronLeft, ChevronRight, CheckCircle2, Loader2, AlertCircle, 
  Package, Truck, User, ArrowRight, X, Save, ArrowLeft 
} from 'lucide-react';
import { toast } from 'sonner';
import { api } from '@/lib/api';
import { useAuth } from '@/providers/AuthProvider';
import { 
  useFlowStore, 
  useCurrentStep, 
  useFieldsForStep, 
  useFieldValue, 
  useFieldError,
  useCanAdvance,
  useFlowProgress,
  useStepConfig,
} from '@/stores/flowStore';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { ChoferSearchable } from '@/components/contenedores/ChoferSearchable';
import { RecordImage } from '@/components/ui/RecordImage';
import type { FlowStep } from '@/config/appConfig';

const inputClass = 'h-10 w-full rounded-lg border border-gray-200 bg-white px-3 text-sm text-gray-900 outline-none transition placeholder:text-gray-400 focus:border-sunshine-500 focus:ring-2 focus:ring-sunshine-100';
const textareaClass = 'min-h-24 w-full resize-y rounded-lg border border-gray-200 bg-white px-3 py-2.5 text-sm text-gray-900 outline-none transition placeholder:text-gray-400 focus:border-sunshine-500 focus:ring-2 focus:ring-sunshine-100';

const STEP_ICONS: Record<string, any> = {
  container: Package,
  vehicle: Truck,
  driver: User,
  complete: CheckCircle2,
};

const STEP_LABELS: Record<string, string> = {
  container: 'Contenedor',
  vehicle: 'Unidad',
  driver: 'Chofer',
  complete: 'Completado',
};

interface Chofer {
  id_chofer: number;
  brevete: string;
  nombre_completo: string;
  activo: boolean;
}
interface ContenedorCarga { id_contenedor_carga: number; codigo: string }

interface StepIndicatorProps {
  currentStep: FlowStep;
  completedSteps: FlowStep[];
  steps: FlowStep[];
  onStepClick: (step: FlowStep) => void;
}

function StepIndicator({ currentStep, completedSteps, steps, onStepClick }: StepIndicatorProps) {
  return (
    <div className="flex items-center justify-between mb-8">
      {steps.map((step, index) => {
        const isCompleted = completedSteps.includes(step);
        const isCurrent = currentStep === step;
        const isFuture = !isCompleted && !isCurrent;
        const showConnector = index < steps.length - 1;
        
        const stepIcon = STEP_ICONS[step];
        const stepLabel = STEP_LABELS[step];
        
        return (
          <div key={step} className="flex flex-col items-center flex-1 relative">
            {showConnector && (
              <div className="absolute top-5 left-1/2 w-full h-1.5 -z-10 bg-gray-200" />
            )}
            <button
              type="button"
              onClick={() => onStepClick(step)}
              disabled={isFuture}
              className={`relative flex flex-col items-center transition-all duration-300 ${isFuture ? 'opacity-50 cursor-not-allowed' : ''}`}
            >
              <div className={`relative flex h-10 w-10 items-center justify-center rounded-full border-2 transition-all duration-300 ${
                isCompleted ? 'bg-emerald-600 border-emerald-600 text-white' :
                isCurrent ? 'bg-sunshine-600 border-sunshine-600 text-white ring-4 ring-sunshine-200' :
                'bg-white border-gray-300 text-gray-400'
              }`}>
                {isCompleted ? (
                  <CheckCircle2 className="h-5 w-5" />
                ) : (
                  <stepIcon className="h-5 w-5" />
                )}
              </div>
              <span className={`mt-2 text-xs font-medium text-center w-24 ${
                isCurrent ? 'text-sunshine-700' : isCompleted ? 'text-emerald-700' : 'text-gray-500'
              }`}>
                {stepLabel}
              </span>
            </button>
          </div>
        );
      })}
    </div>
  );
}

function FieldRenderer({ field, value, error, onChange, onBlur, disabled, drivers, containers }: {
  field: any;
  value: any;
  error: string | null;
  onChange: (field: string, value: any) => void;
  onBlur: (field: string) => void;
  disabled: boolean;
  drivers: Chofer[];
  containers: ContenedorCarga[];
}) {
  const { key, type, label, placeholder, required, readonly, validation, options, autocompleteSource } = field;
  const isRequired = required && !readonly;
  const fieldValue = value ?? '';
  const hasError = !!error;

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    const newValue = type === 'select' ? e.target.value : e.target.value.toUpperCase();
    onChange(key, newValue);
  };

  const renderSelect = () => (
    <select
      value={fieldValue}
      onChange={handleChange}
      onBlur={() => onBlur(key)}
      disabled={disabled || readonly}
      required={isRequired}
      className={inputClass + (hasError ? ' border-red-500 focus:border-red-500' : '')}
    >
      <option value="">Seleccionar...</option>
      {options?.map((opt: any) => (
        <option key={opt.value} value={opt.value}>{opt.label}</option>
      ))}
    </select>
  );

  const renderTextarea = () => (
    <textarea
      value={fieldValue}
      onChange={handleChange}
      onBlur={() => onBlur(key)}
      disabled={disabled || readonly}
      required={isRequired}
      placeholder={placeholder}
      className={textareaClass + (hasError ? ' border-red-500 focus:border-red-500' : '')}
      rows={3}
    />
  );

  const renderInput = () => {
    const inputType = type === 'date' ? 'date' : type === 'time' ? 'time' : 'text';
    const autoComplete = autocompleteSource ? 'on' : 'off';
    
    return (
      <Input
        type={inputType}
        value={fieldValue}
        onChange={handleChange}
        onBlur={() => onBlur(key)}
        disabled={disabled || readonly}
        required={isRequired}
        placeholder={placeholder}
        className={inputClass + (hasError ? ' border-red-500 focus:border-red-500' : '') + (readonly ? ' bg-gray-50' : '')}
        autoComplete={autoComplete}
        list={autocompleteSource === 'catalog' ? 'contenedores-carga-list' : autocompleteSource === 'last_move' ? undefined : undefined}
      />
    );
  };

  if (type === 'select') return renderSelect();
  if (type === 'textarea') return renderTextarea();
  if (type === 'radio') return null; // Se maneja en sección especial
  if (type === 'hidden') return null;
  
  return (
    <label className="block space-y-1.5 text-xs font-semibold text-gray-600">
      <span className="flex items-center gap-1">
        {label}
        {isRequired && <span className="text-red-600">*</span>}
        {readonly && <span className="text-xs text-gray-400 bg-gray-100 px-1.5 py-0.5 rounded">Auto</span>}
      </span>
      {type === 'search' && autocompleteSource === 'drivers' ? (
        <ChoferSearchable
          value={fieldValue}
          onChange={(id) => onChange(key, id)}
          onCreate={() => {}} // Se maneja externamente
          disabled={disabled}
          drivers={drivers}
        />
      ) : type === 'search' && autocompleteSource === 'catalog' ? (
        <div className="flex gap-2">
          {renderInput()}
          <datalist id="contenedores-carga-list">
            {containers.map((item: any) => <option key={item.id_contenedor_carga} value={item.codigo} />)}
          </datalist>
        </div>
      ) : (
        renderInput()
      )}
      {error && <p className="text-xs text-red-600 flex items-center gap-1"><AlertCircle className="h-3 w-3" />{error}</p>}
      {field.helpText && !error && <p className="text-xs text-gray-400">{field.helpText}</p>}
    </label>
  );
}

function Section({ title, subtitle, number, children }: { 
  title: string; 
  subtitle: string; 
  number: string; 
  children: React.ReactNode; 
}) {
  return (
    <section className="rounded-xl border border-gray-200 bg-white p-4 sm:p-5 animate-fade-in">
      <div className="mb-4 flex items-start gap-3">
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-sunshine-50 text-xs font-bold text-sunshine-800">{number}</span>
        <div>
          <h3 className="text-sm font-semibold text-gray-900">{title}</h3>
          <p className="mt-0.5 text-xs text-gray-500">{subtitle}</p>
        </div>
      </div>
      {children}
    </section>
  );
}

export function RegistrationWizard({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }) {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const { currentStep, completedSteps, goToStep, nextStep, prevStep, completeFlow, validateStep, setSubmitting } = useFlowStore();
  const { steps, progress } = useFlowProgress();
  const stepConfig = useStepConfig(currentStep);
  const fields = useFieldsForStep(currentStep);
  const canAdvance = useCanAdvance();
  const isSubmitting = useFlowStore((state) => state.isSubmitting);

  const { data: drivers = [] } = useQuery({
    queryKey: ['choferes', 'wizard'],
    queryFn: () => api.get<Chofer[]>('/choferes', { searchParams: { page_size: '200' } }),
  });
  const { data: containers = [] } = useQuery({
    queryKey: ['contenedores-carga', 'wizard'],
    queryFn: () => api.get<ContenedorCarga[]>('/contenedores-carga', { searchParams: { page_size: '500' } }),
  });

  const save = useMutation({
    mutationFn: async (formData: any) => {
      const payload = {
        ...formData,
        id_chofer: formData.id_chofer ? Number(formData.id_chofer) : null,
        hora_ingreso: formData.hora_ingreso || null,
        hora_salida: formData.hora_salida || null,
        estado: 'PATIO',
      };
      return api.post('/registros-contenedores', payload);
    },
    onSuccess: () => {
      toast.success('Movimiento registrado correctamente');
      queryClient.invalidateQueries({ queryKey: ['registros-contenedores'] });
      queryClient.invalidateQueries({ queryKey: ['contenedores'] });
      onSaved();
      onClose();
    },
    onError: (error) => toast.error(error instanceof Error ? error.message : 'No se pudo guardar'),
  });

  const createContainer = useMutation({
    mutationFn: (codigo: string) => api.post('/contenedores-carga', { codigo }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['contenedores-carga'] }),
  });

  const handleFieldChange = useCallback((field: string, value: any) => {
    useFlowStore.getState().setFieldValue(field, value);
  }, []);

  const handleFieldBlur = useCallback((field: string) => {
    useFlowStore.getState().touchField(field);
    const value = useFlowStore.getState().formData[field];
    const error = useFlowStore.getState().validateField(field, value);
    if (error) useFlowStore.getState().setFieldError(field, error);
    else useFlowStore.getState().clearFieldError(field);
  }, []);

  const handleNext = useCallback(() => {
    if (nextStep()) {
      // Scroll to top
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      toast.error('Completa los campos obligatorios antes de continuar');
    }
  }, [nextStep]);

  const handleBack = useCallback(() => {
    prevStep();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }, [prevStep]);

  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateStep(currentStep)) {
      toast.error('Hay errores en el formulario');
      return;
    }
    if (currentStep === 'driver') {
      if (completeFlow()) {
        setSubmitting(true);
        const formData = useFlowStore.getState().formData;
        await save.mutateAsync(formData);
        setSubmitting(false);
      }
    } else {
      handleNext();
    }
  }, [currentStep, validateStep, completeFlow, nextStep, save, setSubmitting]);

  const handleStepClick = useCallback((step: string) => {
    goToStep(step as any);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }, [goToStep]);

  const stepNumber = { container: '01', vehicle: '02', driver: '03', complete: '04' }[currentStep];
  const stepTitle = stepConfig?.title || STEP_LABELS[currentStep];
  const stepSubtitle = stepConfig?.description || '';

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center bg-gray-950/45 p-3 sm:p-6" role="presentation" onMouseDown={(e) => { if (e.target === e.currentTarget && !isSubmitting) onClose() }}>
      <section role="dialog" aria-modal="true" aria-labelledby="wizard-title" className="flex max-h-[94vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl bg-gray-50 shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-gray-200 bg-white px-5 py-4 sm:px-7">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-sunshine-700">Nuevo movimiento</p>
            <h2 id="wizard-title" className="mt-1 text-xl font-semibold text-gray-950">{stepTitle}</h2>
            <p className="mt-1 text-sm text-gray-500">{stepSubtitle}</p>
          </div>
          <div className="flex items-center gap-2">
            <div className="hidden sm:block w-48 h-2 bg-gray-200 rounded-full overflow-hidden">
              <div 
                className="h-full bg-sunshine-600 transition-all duration-500" 
                style={{ width: `${progress}%` }} 
              />
            </div>
            <Button type="button" variant="ghost" onClick={onClose} disabled={isSubmitting}><X className="h-4 w-4" /></Button>
          </div>
        </div>

        {/* Step Indicator */}
        <div className="bg-white px-5 py-4 border-b border-gray-100">
          <StepIndicator 
            currentStep={currentStep} 
            completedSteps={completedSteps} 
            steps={steps.filter(s => s !== 'complete')}
            onStepClick={handleStepClick}
          />
        </div>

        {/* Form */}
        {isSubmitting ? (
          <div className="flex justify-center py-16"><LoadingSpinner size="lg" /></div>
        ) : (
          <form onSubmit={handleSubmit} className="flex min-h-0 flex-1 flex-col">
            <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
              {fields.length > 0 ? (
                <>
                  {fields.filter(f => f.section === 'operacion' || f.section === 'transporte' || f.section === 'chofer').map((field) => (
                    <FieldRenderer
                      key={field.key}
                      field={field}
                      value={useFieldValue(field.key)}
                      error={useFieldError(field.key)}
                      onChange={handleFieldChange}
                      onBlur={handleFieldBlur}
                      disabled={isSubmitting}
                      drivers={drivers}
                      containers={containers}
                    />
                  ))}
                  
                  {/* Sección especial para estado (radios) */}
                  {currentStep === 'complete' && fields.some(f => f.type === 'radio').map((field) => (
                    <Section key={field.key} title="Estado operativo" subtitle="Situación actual del movimiento" number={stepNumber[currentStep]}>
                      <div className="grid gap-3 md:grid-cols-3">
                        {field.options?.map((opt: any) => (
                          <label key={opt.value} className={`flex gap-3 rounded-xl border p-4 transition cursor-pointer ${opt.value === 'DESPACHADO' && !useFieldValue('hora_salida') ? 'cursor-not-allowed opacity-60' : ''} ${useFieldValue(field.key) === opt.value ? 'border-sunshine-500 bg-sunshine-50 ring-1 ring-sunshine-300' : 'border-gray-200 bg-white hover:border-gray-300'}`}>
                            <input
                              type="radio"
                              name="estado"
                              value={opt.value}
                              checked={useFieldValue(field.key) === opt.value}
                              disabled={opt.value === 'DESPACHADO' && !useFieldValue('hora_salida')}
                              onChange={() => handleFieldChange(field.key, opt.value)}
                              className="mt-1 accent-sunshine-600 disabled:cursor-not-allowed"
                            />
                            <span>
                              <span className="block text-sm font-semibold text-gray-900">{opt.label}</span>
                              <span className="mt-1 block text-xs leading-5 text-gray-500">
                                {opt.value === 'PATIO' ? 'Contenedor ingresado, aún sin salida.' :
                                 opt.value === 'DESPACHADO' ? 'Contenedor con salida registrada.' :
                                 'Contenedor retenido por una incidencia.'}
                              </span>
                            </span>
                          </label>
                        ))}
                      </div>
                    </Section>
                  ))}
                </>
              ) : (
                <div className="flex flex-col items-center justify-center py-16 text-gray-500">
                  <CheckCircle2 className="h-12 w-12 text-emerald-500 mb-4" />
                  <p className="text-lg font-medium">¡Registro completado!</p>
                  <p className="text-sm mt-1">El movimiento ha sido guardado correctamente.</p>
                </div>
              )}
            </div>

            {/* Footer Actions */}
            <div className="flex justify-end gap-2 border-t border-gray-200 bg-white px-5 py-4 sm:px-7">
              {currentStep !== 'container' && (
                <Button type="button" variant="outline" onClick={handleBack} disabled={isSubmitting}>
                  <ArrowLeft className="mr-2 h-4 w-4" />Volver
                </Button>
              )}
              {currentStep !== 'complete' && (
                <Button type="submit" disabled={isSubmitting || !canAdvance}>
                  {isSubmitting ? (
                    <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Guardando…</>
                  ) : currentStep === 'driver' ? (
                    <><Save className="mr-2 h-4 w-4" />Registrar ingreso</>
                  ) : (
                    <><ArrowRight className="mr-2 h-4 w-4" />Continuar</>
                  )}
                </Button>
              )}
              {currentStep === 'complete' && (
                <Button type="button" onClick={onClose} variant="outline">Cerrar</Button>
              )}
            </div>
          </form>
        )}
      </section>
    </div>
  );
}

// Helper hook para usar en FieldRenderer
function useFieldValue(key: string) {
  return useFlowStore((state) => state.formData[key]);
}

function useFieldError(key: string) {
  return useFlowStore((state) => state.errors[key]);
}
