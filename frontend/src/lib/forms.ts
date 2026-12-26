import { get, type FieldValues, type Path, type UseFormReturn } from 'react-hook-form'

import { ApiError } from './api'

/**
 * Puts the server's field errors on the matching inputs. Paths such as
 * "variants.1.sku" are the same as the form's field names.
 * Returns the message to show for the form as a whole.
 */
export function applyServerErrors<T extends FieldValues>(
  form: UseFormReturn<T>,
  error: unknown,
  prefix = '',
) {
  if (!(error instanceof ApiError)) return 'Something went wrong. Please try again.'

  for (const [path, message] of Object.entries(error.fieldErrors)) {
    form.setError(`${prefix}${path}` as Path<T>, { type: 'server', message })
  }

  return error.message
}

/** The error message at a form path, including errors on a whole list. */
export function errorAt<T extends FieldValues>(form: UseFormReturn<T>, path: string) {
  const error = get(form.formState.errors, path) as
    | { message?: string; root?: { message?: string } }
    | undefined

  return error?.message ?? error?.root?.message
}
