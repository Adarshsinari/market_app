import type { StoreFont } from '@/api/theme'

/** The fonts a store can choose. Only fonts already on the shopper's device, so nothing is downloaded. */
export const FONTS: { value: StoreFont; label: string; stack: string | undefined }[] = [
  { value: '', label: 'Built-in (clean sans-serif)', stack: undefined },
  { value: 'SERIF', label: 'Classic serif', stack: 'Georgia, "Times New Roman", Times, serif' },
  { value: 'HUMANIST', label: 'Friendly sans-serif', stack: '"Trebuchet MS", Verdana, Geneva, sans-serif' },
  { value: 'ROUNDED', label: 'Soft and rounded', stack: 'ui-rounded, "Hiragino Maru Gothic ProN", Quicksand, Nunito, "Segoe UI", sans-serif' },
  { value: 'MONO', label: 'Typewriter', stack: 'ui-monospace, "SFMono-Regular", Menlo, Consolas, "Courier New", monospace' },
]

export const fontStack = (font: StoreFont | undefined) => FONTS.find((item) => item.value === (font ?? ''))?.stack
