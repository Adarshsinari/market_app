import { Plus, Trash2 } from 'lucide-react'
import { DangerIconButton } from '@/components/DangerIconButton'
import { useFieldArray, type FieldValues, type UseFormReturn } from 'react-hook-form'

import { errorAt } from '@/lib/forms'

import { Button } from './ui/button'
import { Input } from './ui/input'

type KeyValueRowsProps = {
  // The rows live at `name` as [{ key, value }].
  // oxlint-disable-next-line no-explicit-any
  form: UseFormReturn<any>
  name: string
  keyPlaceholder: string
  valuePlaceholder: string
  addLabel: string
}

export function KeyValueRows({ form, name, keyPlaceholder, valuePlaceholder, addLabel }: KeyValueRowsProps) {
  const { fields, append, remove } = useFieldArray({ control: form.control, name })
  const listError = errorAt(form as UseFormReturn<FieldValues>, name)

  return (
    <div className="space-y-2">
      {fields.map((field, index) => (
        <div key={field.id}>
          <div className="flex gap-2">
            <Input placeholder={keyPlaceholder} aria-label={keyPlaceholder} {...form.register(`${name}.${index}.key`)} />
            <Input placeholder={valuePlaceholder} aria-label={valuePlaceholder} {...form.register(`${name}.${index}.value`)} />
            <DangerIconButton icon={<Trash2 size={14} />} label="Remove row" onClick={() => remove(index)} />
          </div>
          {errorAt(form as UseFormReturn<FieldValues>, `${name}.${index}.key`) && (
            <p role="alert" className="mt-1 text-xs text-red-600">
              {errorAt(form as UseFormReturn<FieldValues>, `${name}.${index}.key`)}
            </p>
          )}
        </div>
      ))}
      {listError && (
        <p role="alert" className="text-xs text-red-600">
          {listError}
        </p>
      )}
      <Button variant="outline" size="sm" onClick={() => append({ key: '', value: '' })}>
        <Plus size={14} />
        {addLabel}
      </Button>
    </div>
  )
}
