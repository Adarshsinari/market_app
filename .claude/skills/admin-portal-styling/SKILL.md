---
name: admin-portal-styling
description: Frontend styling conventions for this project's admin portal (layout root, card titles, labels, Title Case, info icons, remove buttons, skeletons, cursors). Use when building or restyling any admin page or component under frontend/src/pages or components.
---

# Admin portal styling

Follow these when adding or changing admin screens. Reuse the existing pieces; do not invent new variants.

## Page layout
- Every admin page root is `mx-auto w-full max-w-[100rem] space-y-5`. No narrow per-page caps and no narrow centred cards.
- Use the extra width with columns: lists in two columns from `xl` (Reviews; the Slider stays one stacked list), settings beside a list from `lg`, images beside details from `xl`.
- Long forms keep a sticky save bar (Reset, if any, sits on its right). Below `md` the sidebar is a slide-in menu.

## Text
- Title Case for page headings, card titles, dialog titles, field labels and button text ("Logo And Favicon", "Page Background", "Reset To Built-In Look"). Leave sidebar labels, hint lines, placeholders and storefront text as they are.
- Card titles: `text-lg font-semibold text-slate-900` with a bottom border (`CARD_TITLE` in `pages/Theme.tsx`: `border-b border-slate-100 pb-3`).
- Field labels: `text-sm font-medium text-slate-600` (`FIELD_LABEL`). Inputs and pickers go **below** their label.

## Help text
- Explanations go in an info icon beside the label, not a line under the field: `components/InfoTip.tsx`, or `Field`'s `info` prop (`components/Field.tsx`). Keep `hint` only for short constraints; errors use `Field`'s `error`.

## Buttons
- Use `components/ui/button.tsx` variants. Destructive actions on a form are red: `variant="destructive"`.
- Remove buttons for pictures (logo, favicon) are icon-only (bin icon, `size="sm"`), soft red (`border-red-200 bg-red-50 text-red-700 hover:bg-red-100`), placed under the file chooser, with an `aria-label` and a floating dark tooltip on hover/focus (`group relative` button plus an absolutely placed `role="tooltip"` span). No native `title`.
- Everything clickable shows a pointer cursor (set globally in `src/index.css`); disabled ones `not-allowed`.

## Loading and feedback
- Never plain "Loading…" text. Use `components/ui/skeleton.tsx` (`Skeleton`, `LoadingRegion`) and `components/PageSkeleton.tsx` (`TableSkeletonRows`, `PageSkeleton`).
- Delete in the UI means deactivate or archive, matching the API.

## Checks
Run `npm run build` (type check) and `npm run lint` in `frontend/`. Say plainly when a change was not seen in a browser.
