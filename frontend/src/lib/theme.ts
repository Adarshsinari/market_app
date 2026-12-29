import type { CSSProperties } from 'react'

import type { GradientDirection, StoreTheme, StoreWidth } from '@/api/theme'

const DIRECTIONS: Record<GradientDirection, string> = { DOWN: 'to bottom', RIGHT: 'to right', DIAGONAL: 'to bottom right' }

export const DIRECTION_LABELS: Record<GradientDirection, string> = {
  DOWN: 'Top to bottom',
  RIGHT: 'Left to right',
  DIAGONAL: 'Corner to corner',
}

/** The page background: a gradient of 2 or 3 colours when they are set (it runs over the whole length of the page, not just the screen), a plain colour with one, nothing for the built-in look. */
export function backgroundStyle(theme: Pick<StoreTheme, 'background_color' | 'gradient_bg_color' | 'gradient_bg_color3' | 'gradient_bg_direction'> | undefined): CSSProperties {
  if (!theme?.background_color) return {}

  if (theme.gradient_bg_color) {
    return {
      backgroundImage: `linear-gradient(${DIRECTIONS[theme.gradient_bg_direction] ?? DIRECTIONS.DOWN}, ${[theme.background_color, theme.gradient_bg_color, theme.gradient_bg_color3].filter(Boolean).join(', ')})`,
    }
  }

  return { backgroundColor: theme.background_color }
}

export const WIDTH_LABELS: Record<StoreWidth, string> = {
  NARROW: 'Narrow',
  STANDARD: 'Standard',
  WIDE: 'Wide (default)',
  FULL: 'Full width of the screen',
}
