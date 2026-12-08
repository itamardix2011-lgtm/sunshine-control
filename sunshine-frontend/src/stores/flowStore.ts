/**
 * Flujo de registro - Máquina de estados estricta
 * Container → Vehicle → Driver → Complete
 * No permite saltos, valida cada paso antes de avanzar
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { FlowStep, FlowStepConfig, FieldConfig, ValidationRule, FormData } from '@/config/appConfig';
import { DEFAULT_FLOW_CONFIG, DEFAULT_FIELD_CONFIG } from '@/config/appConfig';

// ============================================================
// TIPOS
// ============================================================

export interface FlowState {
  currentStep: FlowStep;
  completedSteps: FlowStep[];
  formData: FormData;
  errors: Record<string, string>;
  touched: Record<string, boolean>;
  isSubmitting: boolean;
  canGoBack: boolean;
  stepConfigs: FlowStepConfig[];
  fieldConfigs: FieldConfig[];
}

export interface FlowActions {
  // Navegación
  goToStep: (step: FlowStep) => boolean; // retorna false si no puede ir
  nextStep: () => boolean;
  prevStep: () => boolean;
  completeFlow: () => boolean;
  
  // Datos
  setFieldValue: (field: string, value: any) => void;
  setFieldError: (field: string, error: string | null) => void;
  clearFieldError: (field: string) => void;
  touchField: (field: string) => void;
  resetForm: () => void;
  loadDraft: (data: Partial<FormData>) => void;
  
  // Validación
  validateStep: (step: FlowStep) => boolean;
  validateField: (field: string, value: any) => string | null;
  validateAll: () => boolean;
  
  // Configuración dinámica
  updateStepConfig: (step: FlowStep, config: Partial<FlowStepConfig>) => void;
  updateFieldConfig: (field: string, config: Partial<FieldConfig>) => void;
  reloadConfig: () => void;
  
  // Estado
  setSubmitting: (submitting: boolean) => void;
}

// ============================================================
// VALIDADORES
// ============================================================

const validators: Record<string, (value: any, rule: ValidationRule) => string | null> = {
  required: (value) => {
    if (value === null || value === undefined || value === '') return 'Campo obligatorio';
    if (typeof value === 'string' && value.trim() === '') return 'Campo obligatorio';
    return null;
  },
  minLength: (value, rule) => {
    if (!value) return null;
    if (String(value).length < (rule.value || 0)) return `Mínimo ${rule.value} caracteres`;
    return null;
  },
  maxLength: (value, rule) => {
    if (!value) return null;
    if (String(value).length > (rule.value || 0)) return `Máximo ${rule.value} caracteres`;
    return null;
  },
  pattern: (value, rule) => {
    if (!value) return null;
    const regex = new RegExp(rule.value);
    if (!regex.test(String(value))) return rule.message || 'Formato inválido';
    return null;
  },
  enum: (value, rule) => {
    if (!value) return null;
    const allowed = rule.value as string[];
    if (!allowed.includes(String(value))) return rule.message || 'Valor no permitido';
    return null;
  },
  maxToday: (value, rule) => {
    if (!value) return null;
    const today = new Date().toISOString().split('T')[0];
    if (String(value) > today) return rule.message || 'La fecha no puede ser futura';
    return null;
  },
  minToday: (value, rule) => {
    if (!value) return null;
    const today = new Date().toISOString().split('T')[0];
    if (String(value) < today) return rule.message || 'La fecha no puede ser pasada';
    return null;
  },
  custom: (value, rule) => {
    // Validadores personalizados se ejecutan en backend
    return null;
  },
};

function validateFieldValue(field: string, value: any, rules: ValidationRule[]): string | null {
  for (const rule of rules) {
    const validator = validators[rule.type];
    if (validator) {
      const error = validator(value, rule);
      if (error) return error;
    }
  }
  return null;
}

// ============================================================
// STORE ZUSTAND
// ============================================================

const initialFormData: FormData = {};

const initialState: Omit<FlowState, 'stepConfigs' | 'fieldConfigs'> = {
  currentStep: 'container',
  completedSteps: [],
  formData: initialFormData,
  errors: {},
  touched: {},
  isSubmitting: false,
  canGoBack: false,
};

export const useFlowStore = create<FlowState & FlowActions>()(
  persist(
    (set, get) => ({
      ...initialState,
      stepConfigs: DEFAULT_FLOW_CONFIG,
      fieldConfigs: DEFAULT_FIELD_CONFIG,

      // ========================================================
      // NAVEGACIÓN ESTRICTA
      // ========================================================
      
      goToStep: (targetStep: FlowStep) => {
        const { currentStep, completedSteps, validateStep } = get();
        const stepOrder: FlowStep[] = ['container', 'vehicle', 'driver', 'complete'];
        const currentIndex = stepOrder.indexOf(currentStep);
        const targetIndex = stepOrder.indexOf(targetStep);

        // No permitir saltos hacia adelante sin completar pasos previos
        if (targetIndex > currentIndex) {
          // Verificar que todos los pasos intermedios estén completados
          for (let i = currentIndex; i < targetIndex; i++) {
            const step = stepOrder[i];
            if (!completedSteps.includes(step) && !validateStep(step)) {
              return false; // No puede saltar
            }
          }
        }

        // Permitir ir hacia atrás libremente
        set({ 
          currentStep: targetStep,
          canGoBack: targetIndex > 0,
        });
        return true;
      },

      nextStep: () => {
        const { currentStep, validateStep, completedSteps, stepConfigs } = get();
        const stepOrder: FlowStep[] = ['container', 'vehicle', 'driver', 'complete'];
        const currentIndex = stepOrder.indexOf(currentStep);
        
        if (currentIndex >= stepOrder.length - 1) return false;

        // Validar paso actual antes de avanzar
        if (!validateStep(currentStep)) return false;

        const nextStep = stepOrder[currentIndex + 1];
        const newCompleted = [...completedSteps];
        if (!newCompleted.includes(currentStep)) {
          newCompleted.push(currentStep);
        }

        set({ 
          currentStep: nextStep,
          completedSteps: newCompleted,
          canGoBack: true,
        });
        return true;
      },

      prevStep: () => {
        const { currentStep } = get();
        const stepOrder: FlowStep[] = ['container', 'vehicle', 'driver', 'complete'];
        const currentIndex = stepOrder.indexOf(currentStep);
        
        if (currentIndex <= 0) return false;

        const prevStep = stepOrder[currentIndex - 1];
        set({ 
          currentStep: prevStep,
          canGoBack: currentIndex > 1,
        });
        return true;
      },

      completeFlow: () => {
        const { validateAll } = get();
        if (!validateAll()) return false;
        set({ currentStep: 'complete' });
        return true;
      },

      // ========================================================
      // MANEJO DE DATOS
      // ========================================================

      setFieldValue: (field: string, value: any) => {
        set((state) => ({
          formData: { ...state.formData, [field]: value },
          // Limpiar error al escribir
          errors: { ...state.errors, [field]: null },
        }));
      },

      setFieldError: (field: string, error: string | null) => {
        set((state) => ({
          errors: { ...state.errors, [field]: error },
        }));
      },

      clearFieldError: (field: string) => {
        set((state) => ({
          errors: { ...state.errors, [field]: null },
        }));
      },

      touchField: (field: string) => {
        set((state) => ({
          touched: { ...state.touched, [field]: true },
        }));
      },

      resetForm: () => {
        set({ 
          ...initialState,
          stepConfigs: get().stepConfigs,
          fieldConfigs: get().fieldConfigs,
        });
      },

      loadDraft: (data: Partial<FormData>) => {
        set((state) => ({
          formData: { ...state.formData, ...data },
        }));
      },

      // ========================================================
      // VALIDACIÓN
      // ========================================================

      validateStep: (step: FlowStep) => {
        const { formData, fieldConfigs, stepConfigs } = get();
        const stepConfig = stepConfigs.find(s => s.step === step);
        if (!stepConfig) return true;

        let valid = true;
        const fieldsForStep = fieldConfigs.filter(f => f.step === step);
        
        for (const fieldConfig of fieldsForStep) {
          if (!fieldConfig.visible) continue;
          if (fieldConfig.readonly && !formData[fieldConfig.key]) continue;
          
          const value = formData[fieldConfig.key];
          const error = validateFieldValue(fieldConfig.key, value, fieldConfig.validation);
          
          if (error) {
            get().setFieldError(fieldConfig.key, error);
            valid = false;
          } else {
            get().clearFieldError(fieldConfig.key);
          }
        }
        
        return valid;
      },

      validateField: (field: string, value: any) => {
        const { fieldConfigs } = get();
        const fieldConfig = fieldConfigs.find(f => f.key === field);
        if (!fieldConfig) return null;
        return validateFieldValue(field, value, fieldConfig.validation);
      },

      validateAll: () => {
        const { stepConfigs } = get();
        let allValid = true;
        for (const stepConfig of stepConfigs) {
          if (!get().validateStep(stepConfig.step)) {
            allValid = false;
          }
        }
        return allValid;
      },

      // ========================================================
      // CONFIGURACIÓN DINÁMICA
      // ========================================================

      updateStepConfig: (step: FlowStep, config: Partial<FlowStepConfig>) => {
        set((state) => ({
          stepConfigs: state.stepConfigs.map(s => 
            s.step === step ? { ...s, ...config } : s
          ),
        }));
      },

      updateFieldConfig: (field: string, config: Partial<FieldConfig>) => {
        set((state) => ({
          fieldConfigs: state.fieldConfigs.map(f => 
            f.key === field ? { ...f, ...config } : f
          ),
        }));
      },

      reloadConfig: () => {
        // Recargar desde localStorage o API
        const saved = localStorage.getItem('app-config');
        if (saved) {
          try {
            const config = JSON.parse(saved);
            set({
              stepConfigs: config.flow || DEFAULT_FLOW_CONFIG,
              fieldConfigs: config.fields || DEFAULT_FIELD_CONFIG,
            });
          } catch {
            // Ignorar errores de parseo
          }
        }
      },

      // ========================================================
      // ESTADO
      // ========================================================

      setSubmitting: (submitting: boolean) => {
        set({ isSubmitting: submitting });
      },
    }),
    {
      name: 'registration-flow',
      partialize: (state) => ({
        currentStep: state.currentStep,
        completedSteps: state.completedSteps,
        formData: state.formData,
        errors: state.errors,
        touched: state.touched,
        canGoBack: state.canGoBack,
      }),
    }
  )
);

// ============================================================
// HOOKS DE CONVENIENCIA
// ============================================================

export function useCurrentStep() {
  return useFlowStore((state) => state.currentStep);
}

export function useStepConfig(step: FlowStep) {
  return useFlowStore((state) => state.stepConfigs.find(s => s.step === step));
}

export function useFieldsForStep(step: FlowStep) {
  return useFlowStore((state) => 
    state.fieldConfigs
      .filter(f => f.step === step && f.visible)
      .sort((a, b) => a.order - b.order)
  );
}

export function useFieldValue(field: string) {
  return useFlowStore((state) => state.formData[field]);
}

export function useFieldError(field: string) {
  return useFlowStore((state) => state.errors[field]);
}

export function useCanAdvance() {
  const { currentStep, validateStep } = useFlowStore();
  return validateStep(currentStep);
}

export function useFlowProgress() {
  const { currentStep, completedSteps } = useFlowStore();
  const steps: FlowStep[] = ['container', 'vehicle', 'driver', 'complete'];
  const currentIndex = steps.indexOf(currentStep);
  const completedCount = completedSteps.length;
  const totalSteps = steps.length - 1; // excluir 'complete'
  const progress = (completedCount / totalSteps) * 100;
  
  return {
    currentStep,
    completedSteps,
    progress,
    isComplete: currentStep === 'complete',
    steps,
  };
}
