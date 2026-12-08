"use client"

import * as React from "react"
import { cn } from "@/lib/utils"

const Tabs = React.forwardRef<
  React.ElementRef<"div">,
  React.ComponentPropsWithoutRef<"div"> & {
    defaultValue?: string
    value?: string
    onValueChange?: (value: string) => void
    orientation?: "horizontal" | "vertical"
    activationMode?: "automatic" | "manual"
  }
>(({ className, defaultValue, value, onValueChange, orientation = "horizontal", activationMode = "automatic", ...props }, ref) => {
  return (
    <TabsPrimitive.Root
      ref={ref}
      defaultValue={defaultValue}
      value={value}
      onValueChange={onValueChange}
      orientation={orientation}
      activationMode={activationMode}
      className={cn("flex", className)}
      {...props}
    />
  )
})
Tabs.displayName = TabsPrimitive.Root.displayName

const TabsList = React.forwardRef<
  React.ElementRef<"div">,
  React.ComponentPropsWithoutRef<"div"> & { loop?: boolean }
>(({ className, loop = true, ...props }, ref) => {
  return (
    <TabsPrimitive.List
      ref={ref}
      loop={loop}
      className={cn(
        "inline-flex h-10 items-center justify-center rounded-md bg-gray-100 p-1 text-gray-700",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sunshine-500 focus-visible:ring-offset-2",
        className
      )}
      {...props}
    />
  )
})
TabsList.displayName = TabsPrimitive.List.displayName

const TabsTrigger = React.forwardRef<
  React.ElementRef<"button">,
  React.ComponentPropsWithoutRef<"button"> & { value: string; disabled?: boolean }
>(({ className, value, disabled, ...props }, ref) => {
  return (
    <TabsPrimitive.Trigger
      ref={ref}
      value={value}
      disabled={disabled}
      className={cn(
        "inline-flex items-center justify-center whitespace-nowrap rounded-sm px-3 py-1.5 text-sm font-medium transition-all",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sunshine-500 focus-visible:ring-offset-2",
        "disabled:pointer-events-none disabled:opacity-50",
        "data-[state=active]:bg-white data-[state=active]:text-gray-900 data-[state=active]:shadow-sm",
        "hover:bg-gray-100 hover:text-gray-900",
        "px-4 py-2",
        className
      )}
      {...props}
    />
  )
})
TabsTrigger.displayName = TabsPrimitive.Trigger.displayName

const TabsContent = React.forwardRef<
  React.ElementRef<"div">,
  React.ComponentPropsWithoutRef<"div"> & { value: string; forceMount?: boolean }
>(({ className, value, forceMount, ...props }, ref) => {
  return (
    <TabsPrimitive.Content
      ref={ref}
      value={value}
      forceMount={forceMount}
      className={cn(
        "mt-2 ring-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sunshine-500 focus-visible:ring-offset-2",
        "animate-in fade-in-0 duration-200",
        className
      )}
      {...props}
    />
  )
})
TabsContent.displayName = TabsPrimitive.Content.displayName

// Primitive components (simplified implementation)
const TabsPrimitive = {
  Root: React.forwardRef<HTMLDivElement, React.ComponentPropsWithoutRef<"div"> & { defaultValue?: string; value?: string; onValueChange?: (v: string) => void; orientation?: "horizontal" | "vertical"; activationMode?: "automatic" | "manual" }>(
    ({ children, defaultValue, value, onValueChange, orientation = "horizontal", activationMode = "automatic", ...props }, ref) => {
      const [activeValue, setActiveValue] = React.useState(value || defaultValue || "")
      
      const contextValue = React.useMemo(() => ({
        activeValue,
        setActiveValue: (v: string) => { setActiveValue(v); onValueChange?.(v) },
        orientation,
        activationMode,
      }), [activeValue, onValueChange, orientation, activationMode])
      
      return (
        <TabsContext.Provider value={contextValue}>
          <div ref={ref} {...props}>{children}</div>
        </TabsContext.Provider>
      )
    }
  ),
  List: React.forwardRef<HTMLDivElement, { children: React.ReactNode; loop?: boolean; className?: string }>(
    ({ children, loop = true, className, ...props }, ref) => (
      <div ref={ref} role="tablist" aria-orientation="horizontal" className={className} {...props}>
        {children}
      </div>
    )
  ),
  Trigger: React.forwardRef<HTMLButtonElement, { value: string; disabled?: boolean; children: React.ReactNode; className?: string }>(
    ({ value, disabled, children, className, ...props }, ref) => {
      const context = React.useContext(TabsContext)
      const isActive = context?.activeValue === value
      const setActiveValue = context?.setActiveValue
      
      return (
        <button
          ref={ref}
          role="tab"
          aria-selected={isActive}
          aria-controls={`tabs-content-${value}`}
          id={`tabs-trigger-${value}`}
          disabled={disabled}
          onClick={() => !disabled && setActiveValue?.(value)}
          className={className}
          {...props}
        >
          {children}
        </button>
      )
    }
  ),
  Content: React.forwardRef<HTMLDivElement, { value: string; forceMount?: boolean; children: React.ReactNode; className?: string }>(
    ({ value, forceMount, children, className, ...props }, ref) => {
      const context = React.useContext(TabsContext)
      const isActive = context?.activeValue === value
      
      if (!forceMount && !isActive) return null
      
      return (
        <div
          ref={ref}
          role="tabpanel"
          id={`tabs-content-${value}`}
          aria-labelledby={`tabs-trigger-${value}`}
          hidden={!isActive}
          className={className}
          {...props}
        >
          {children}
        </div>
      )
    }
  ),
}

const TabsContext = React.createContext<{
  activeValue: string
  setActiveValue: (v: string) => void
  orientation: "horizontal" | "vertical"
  activationMode: "automatic" | "manual"
} | null>(null)

export { Tabs, TabsList, TabsTrigger, TabsContent }
