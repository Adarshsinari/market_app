import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { useStoreProduct, type StoreProduct, type StoreVariant } from '@/api/store'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/input'
import { ApiError } from '@/lib/api'
import { MAX_QUANTITY, useCart } from '@/lib/cart'
import { formatPrice } from '@/lib/money'
import { cn } from '@/lib/utils'

type Selection = Record<string, string>

/** Option names in the order they first appear, each with its values in order. */
function optionChoices(variants: StoreVariant[]) {
  const choices = new Map<string, string[]>()

  for (const variant of variants) {
    for (const [name, value] of Object.entries(variant.options)) {
      const values = choices.get(name) ?? []
      if (!values.includes(String(value))) values.push(String(value))
      choices.set(name, values)
    }
  }

  return choices
}

function matches(variant: StoreVariant, selection: Selection) {
  return Object.entries(selection).every(([name, value]) => String(variant.options[name]) === value)
}

function firstChoice(variants: StoreVariant[]): Selection {
  const first = variants.find((variant) => variant.in_stock) ?? variants[0]

  return Object.fromEntries(Object.entries(first?.options ?? {}).map(([name, value]) => [name, String(value)]))
}

export function ProductDetailPage() {
  const { slug = '' } = useParams()
  const product = useStoreProduct(slug)

  if (product.isPending) return <p className="text-sm text-slate-500">Loading…</p>

  if (product.isError) {
    const missing = product.error instanceof ApiError && product.error.status === 404

    return (
      <div className="rounded-lg bg-white p-8 text-center">
        <p className="font-medium">{missing ? 'This product is not available.' : 'Could not load this product.'}</p>
        <Link to="/" className="text-sm underline">
          Back to all products
        </Link>
      </div>
    )
  }

  // Keyed so choices start fresh when moving to another product.
  return <ProductView key={product.data.id} product={product.data} />
}

function ProductView({ product }: { product: StoreProduct }) {
  const [selection, setSelection] = useState<Selection>(() => firstChoice(product.variants))
  const [pickedImage, setPickedImage] = useState<number | null>(null)
  const [quantity, setQuantity] = useState(1)
  const [added, setAdded] = useState(false)
  const cart = useCart()

  const choices = optionChoices(product.variants)
  const variant = product.variants.find((candidate) => matches(candidate, selection))

  // A picture chosen by the shopper wins; otherwise show the variant's own picture.
  const shown =
    product.images.find((image) => image.id === pickedImage) ??
    product.images.find((image) => variant && image.variant_id === variant.id) ??
    product.images[0]

  const compare = variant?.compare_at_price && Number(variant.compare_at_price) > Number(variant.price)
    ? variant.compare_at_price
    : null

  const choose = (name: string, value: string) => {
    setPickedImage(null)
    setAdded(false)
    setSelection((current) => {
      const next = { ...current, [name]: value }
      if (product.variants.some((candidate) => matches(candidate, next))) return next

      // Not every combination exists: when the other choices do not fit, switch to a variant that has this value.
      const fallback = product.variants.find((candidate) => String(candidate.options[name]) === value)
      return fallback
        ? Object.fromEntries(Object.entries(fallback.options).map(([key, option]) => [key, String(option)]))
        : current
    })
  }

  return (
    <div className="space-y-4">
      <nav aria-label="Breadcrumb" className="text-sm text-slate-500">
        <Link to="/" className="hover:underline">
          All products
        </Link>
        {product.category_path.map((category) => (
          <span key={category.id}>
            {' / '}
            <Link to={`/c/${category.slug}`} className="hover:underline">
              {category.name}
            </Link>
          </span>
        ))}
      </nav>

      <div className="grid gap-8 md:grid-cols-2">
        <div className="space-y-3">
          <div className="aspect-square overflow-hidden rounded-lg bg-slate-100">
            {shown && <img src={shown.url} alt={product.name} className="size-full object-cover" />}
          </div>
          {product.images.length > 1 && (
            <ul className="flex flex-wrap gap-2">
              {product.images.map((image, index) => (
                <li key={image.id}>
                  <button
                    type="button"
                    aria-label={`Show image ${index + 1}`}
                    aria-pressed={image.id === shown?.id}
                    onClick={() => setPickedImage(image.id)}
                    className={cn(
                      'size-16 overflow-hidden rounded border-2',
                      image.id === shown?.id ? 'border-slate-900' : 'border-transparent',
                    )}
                  >
                    <img src={image.url} alt="" className="size-full object-cover" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="space-y-5">
          <h1 className="text-3xl font-semibold">{product.name}</h1>

          <p className="text-2xl">
            {variant ? formatPrice(variant.price) : `From ${formatPrice(product.price_from)}`}
            {compare && <span className="ml-3 text-base text-slate-400 line-through">{formatPrice(compare)}</span>}
          </p>

          {[...choices.entries()].map(([name, values]) => (
            <fieldset key={name} className="space-y-2">
              <legend className="text-sm font-medium capitalize">{name}</legend>
              <div className="flex flex-wrap gap-2">
                {values.map((value) => (
                  <button
                    key={value}
                    type="button"
                    aria-pressed={selection[name] === value}
                    onClick={() => choose(name, value)}
                    className={cn(
                      'rounded-md border px-3 py-1 text-sm',
                      selection[name] === value ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-300 bg-white hover:bg-slate-100',
                    )}
                  >
                    {value}
                  </button>
                ))}
              </div>
            </fieldset>
          ))}

          <p className={cn('text-sm font-medium', variant?.in_stock ? 'text-green-700' : 'text-slate-500')}>
            {variant ? (variant.in_stock ? 'In stock' : 'Out of stock') : 'Choose an option'}
          </p>

          <div className="flex items-center gap-3">
            <Select
              className="w-20"
              aria-label="Quantity"
              value={quantity}
              onChange={(event) => setQuantity(Number(event.target.value))}
            >
              {Array.from({ length: MAX_QUANTITY }, (_, index) => index + 1).map((count) => (
                <option key={count} value={count}>
                  {count}
                </option>
              ))}
            </Select>
            <Button
              disabled={!variant?.in_stock}
              onClick={() => {
                if (variant) {
                  cart.add(variant.id, quantity)
                  setAdded(true)
                }
              }}
            >
              Add to cart
            </Button>
          </div>
          {added && (
            <p role="status" className="text-sm text-green-700">
              Added to your cart.{' '}
              <Link to="/cart" className="underline">
                View cart
              </Link>
            </p>
          )}

          {product.description && <p className="whitespace-pre-line text-slate-700">{product.description}</p>}

          {Object.keys(product.attributes).length > 0 && (
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
              {Object.entries(product.attributes).map(([name, value]) => (
                <div key={name} className="contents">
                  <dt className="font-medium capitalize">{name}</dt>
                  <dd className="text-slate-700">{String(value)}</dd>
                </div>
              ))}
            </dl>
          )}
        </div>
      </div>
    </div>
  )
}
