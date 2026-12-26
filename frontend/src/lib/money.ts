// Every store sells in Indian rupees. There is no currency setting.
const rupees = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

/** Formats an API price such as "1499.00" as ₹1,499.00. */
export function formatPrice(value: string | number) {
  return rupees.format(Number(value))
}
