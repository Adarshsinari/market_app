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

- Table and list rows (`<tr>`, or `<li>` rows that span the whole card) highlight on hover: `transition-colors hover:bg-slate-100`.

## Help text
- Explanations go in an info icon beside the label, not a line under the field: `components/InfoTip.tsx`, or `Field`'s `info` prop (`components/Field.tsx`). Keep `hint` only for short constraints; errors use `Field`'s `error`.

## Buttons
- Use `components/ui/button.tsx` variants. Destructive actions on a form are red: `variant="destructive"`.
- Remove, deactivate and archive-style icon buttons use `components/DangerIconButton.tsx`: icon-only, soft red, `aria-label` plus a floating dark tooltip on hover and focus (no native `title`). Pass `side="left"` inside scrolling tables so the tag is not cut off. Picture remove buttons sit under the file chooser.
- Everything clickable shows a pointer cursor (set globally in `src/index.css`); disabled ones `not-allowed`.

## Loading and feedback
- Do not write inline "Saved" lines: every successful admin mutation shows a toast automatically (`MutationCache` in `main.tsx`). Show only errors on the page.
- Never plain "Loading…" text. Use `components/ui/skeleton.tsx` (`Skeleton`, `LoadingRegion`) and `components/PageSkeleton.tsx` (`TableSkeletonRows`, `PageSkeleton`).
- Delete in the UI means deactivate or archive, matching the API.

## Checks
Run `npm run build` (type check) and `npm run lint` in `frontend/`. Say plainly when a change was not seen in a browser.
