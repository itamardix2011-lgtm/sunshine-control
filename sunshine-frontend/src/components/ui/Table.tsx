import { forwardRef, HTMLAttributes } from 'react'
import { cn } from '@/lib/utils'

export const Table = forwardRef<HTMLTableElement, HTMLAttributes<HTMLTableElement>>(({ className, ...props }, ref) => (
  <div className="relative w-full overflow-x-auto">
    <table ref={ref} className={cn('w-full caption-bottom border-collapse text-sm', '[&_thead]:bg-gray-50/90 [&_thead_tr]:border-b [&_thead_tr]:border-gray-200', '[&_th]:h-11 [&_th]:whitespace-nowrap [&_th]:px-4 [&_th]:text-left [&_th]:text-[10px] [&_th]:font-semibold [&_th]:uppercase [&_th]:tracking-[0.1em] [&_th]:text-gray-500', '[&_tbody_tr]:border-b [&_tbody_tr]:border-gray-100 [&_tbody_tr]:transition-colors [&_tbody_tr:hover]:bg-sunshine-50/60', '[&_td]:px-4 [&_td]:py-3.5 [&_td]:align-middle [&_td]:text-sm [&_td]:text-gray-700', className)} {...props} />
  </div>
))

export const TableHeader = forwardRef<HTMLTableSectionElement, HTMLAttributes<HTMLTableSectionElement>>(({ className, ...props }, ref) => (
  <thead ref={ref} className={cn('[&_tr]:border-b', className)} {...props} />
))

export const TableBody = forwardRef<HTMLTableSectionElement, HTMLAttributes<HTMLTableSectionElement>>(({ className, ...props }, ref) => (
  <tbody ref={ref} className={cn('[&_tr:last-child]:border-0', className)} {...props} />
))

export const TableFooter = forwardRef<HTMLTableSectionElement, HTMLAttributes<HTMLTableSectionElement>>(({ className, ...props }, ref) => (
  <tfoot ref={ref} className={cn('border-t bg-gray-50 font-medium', className)} {...props} />
))

export const TableRow = forwardRef<HTMLTableRowElement, HTMLAttributes<HTMLTableRowElement>>(({ className, ...props }, ref) => (
  <tr ref={ref} className={cn('border-b border-gray-100 transition-colors hover:bg-sunshine-50/60', className)} {...props} />
))

export const TableHead = forwardRef<HTMLTableCellElement, HTMLAttributes<HTMLTableCellElement>>(({ className, ...props }, ref) => (
  <th ref={ref} className={cn('h-11 whitespace-nowrap px-4 text-left align-middle text-[10px] font-semibold uppercase tracking-[0.1em] text-gray-500', className)} {...props} />
))

export const TableCell = forwardRef<HTMLTableCellElement, HTMLAttributes<HTMLTableCellElement>>(({ className, ...props }, ref) => (
  <td ref={ref} className={cn('px-4 py-3.5 align-middle text-sm text-gray-700', className)} {...props} />
))

export const TableCaption = forwardRef<HTMLTableCaptionElement, HTMLAttributes<HTMLTableCaptionElement>>(({ className, ...props }, ref) => (
  <caption ref={ref} className={cn('mt-4 text-sm text-gray-500', className)} {...props} />
))
