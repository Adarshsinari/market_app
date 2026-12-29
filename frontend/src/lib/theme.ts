import type { CSSProperties } from 'react'

import { useStoreInfo } from '@/api/store'
import type { GradientDirection, SectionColour, StoreTheme } from '@/api/theme'

const DIRECTIONS: Record<GradientDirection, string> = { DOWN: 'to bottom', RIGHT: 'to right', DIAGONAL: 'to bottom right' }

export const DIRECTION_LABELS: Record<GradientDirection, string> = {
  DOWN: 'Top to bottom',
  RIGHT: 'Left to right',
  DIAGONAL: 'Corner to corner',
}

/** The page background: a gradient when both colours are set, a plain colour with one, nothing for the built-in look. */
export function backgroundStyle(theme: Pick<StoreTheme, 'background_color' | 'background_color2' | 'gradient_direction'> | undefined): CSSProperties {
  if (!theme?.background_color) return {}

  if (theme.background_color2) {
    return {
      backgroundImage: `linear-gradient(${DIRECTIONS[theme.gradient_direction] ?? DIRECTIONS.DOWN}, ${theme.background_color}, ${theme.background_color2})`,
      backgroundAttachment: 'fixed',
    }
  }

  return { backgroundColor: theme.background_color }
}

/**
 * Props for a home page section: a band of colour across the whole width of the page behind it
 * when the admin chose a colour, nothing otherwise. The shadow and the clip paint the colour out
 * to both screen edges without making the page scroll sideways.
 */
export function useSectionBand(section: SectionColour): { className: string; style?: CSSProperties } {
  const colour = useStoreInfo().data?.theme[section]

  // Sections sit directly against each other and carry their own vertical space, so a band has no gap above or below it.
  return colour
    ? {
        className: 'py-6',
        style: { backgroundColor: colour, boxShadow: `0 0 0 100vmax ${colour}`, clipPath: 'inset(0 -100vmax)' },
      }
    : { className: 'py-4' }
}
