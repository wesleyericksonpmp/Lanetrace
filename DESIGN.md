# Lanetrace Design System

Direction **A, Refined tool** (chosen 2026-11-19). Lanetrace should look like a current, well-made work tool: crisp, dense, calm. Quiet chrome, loud data. The timeline is the hero; everything around it recedes.

Detailed history, theme packs and bar rendering rules stay in [docs/design-notes.md](docs/design-notes.md). This file is the source of truth for the app chrome.

## Principles

1. **Quiet chrome, loud data.** Neutral surfaces, one accent, color reserved for swimlanes and status.
2. **Hairlines first, shadows second.** Borders separate; shadows only show elevation (menus, dialogs, the settings panel). No gradients, no glow.
3. **Tight, consistent geometry.** Small radii (4 to 12 px), 32 px controls, a 4 px spacing grid.
4. **Every pack still works.** New tokens derive from the 19 pack variables with `color-mix()`, so Warm, Nord, Dracula and the rest pick up the new look in their own colors.
5. **Exports don't move.** PNG, SVG and PowerPoint exports take the pack's `light` colors, overlaid with its `exportLight` set. Corporate's `exportLight` keeps the pre-4.19 surfaces and navy date scale, so a slide made today matches one made before the restyle (checked byte for byte on 2026-11-19).

## Where the tokens live

One `:root` block at the top of the `<style>` in `public/lanetrace.html`, with a `[data-theme="dark"]` block under it. Plain CSS, no build step, no network. The desktop edition gets the same file.

Theme packs (`THEME_PACKS`) set the 19 color variables inline on `<html>` at runtime. The design tokens below are either fixed (geometry, type, motion) or derived from those pack variables.

## Color

The default pack (Corporate) uses zinc neutrals with Corporate Blue as the accent.

| Token | Light | Dark | Role |
|---|---|---|---|
| `--bg` | `#f7f7f8` | `#0b0b0d` | Page |
| `--card` | `#ffffff` | `#141417` | Cards, header, dialogs |
| `--text` | `#18181b` | `#ededef` | Primary text |
| `--muted` | `#71717a` | `#8b8b93` | Secondary text (4.5:1 on card) |
| `--border` | `#e4e4e7` | `#26262b` | Hairlines |
| `--blue` | `#0072CE` | `#0072CE` | Accent: primary button, focus, selection |
| `--scale-year/q/mo` | `#18181b` `#27272a` `#3f3f46` | `#0a0a0c` `#1c1c21` `#2a2a31` | Date-scale rows |

Derived (every pack):

| Token | Formula | Role |
|---|---|---|
| `--text-2` | text 80% into muted | Field labels |
| `--border-strong` | text 14% into border | Hover border |
| `--hover` | text 4.5% into card | Row and button hover |
| `--seg-bg` | text 5.5% into bg | Segmented control track |
| `--th-bg` | text 2% into card | Table header |
| `--row-line` | border 60% into card | Table row rules |
| `--hdr-bg` | card at 86% opacity | Sticky header (with blur) |
| `--ring` | accent at 24% (35% dark) | Focus ring |
| `--scrim` | `rgba(9,9,11,.38)` / `rgba(0,0,0,.6)` | Dialog backdrop |

Swimlane and status colors are unchanged (see design-notes.md).

## Type

System stack, no webfont: `--font-ui` stays `-apple-system, "Segoe UI", Inter, system-ui, sans-serif` (Segoe UI on Windows). The Font setting still sets `--font-ui`, and the timeline measures label widths with the same stack, so the stack is not changed for looks alone.

| Token | Value | Use |
|---|---|---|
| `--fs-xs` | 11px | Overlines, table headers |
| `--fs-sm` | 12.5px | Meta, hints, chips |
| `--fs-body` | 13.5px | UI default |
| `--fs-md` | 15px | Dialog titles |
| `--fs-title` | 16px | App title |
| Weights | 400, 500 (controls), 600 (labels, titles) | |

Field labels are sentence case, 12px, 600. Small overlines (filter labels, table headers) stay uppercase with 0.04 to 0.06em tracking. Tabular figures for dates, IDs and percentages.

## Space, size, radius

| Token | Value |
|---|---|
| `--sp-1` to `--sp-8` | 4, 8, 12, 16, 16, 20, 24, 28 px (`--sp-5` card padding, `--sp-6` header gutter, `--sp-8` page gutter) |
| `--ctl-h` | 32px (buttons, inputs, selects) |
| `--hdr-h` | 54px |
| `--r-xs` | 4px (menu items, chips inside controls) |
| `--r-sm` | 6px (buttons, inputs, swatches) |
| `--r-md` | 8px (popovers, segmented track, pack tiles) |
| `--r-lg` | 10px (cards) |
| `--r-xl` | 12px (dialogs) |

## Elevation

| Token | Light | Use |
|---|---|---|
| `--sh-ctl` | `0 1px 1px rgba(0,0,0,.04)` | Buttons |
| `--sh-card` | `0 1px 2px rgba(0,0,0,.04)` | Cards |
| `--sh-seg` | `0 1px 2px rgba(0,0,0,.08), 0 0 0 1px rgba(0,0,0,.04)` | Selected segment |
| `--sh-primary` | inner highlight + `0 1px 2px rgba(0,0,0,.12)` | Primary button |
| `--sh-pop` | `0 4px 12px rgba(0,0,0,.08)` + 1px ring | Menus, popovers |
| `--sh-dialog` | `0 16px 48px rgba(0,0,0,.16)` + 1px ring | Dialogs, settings panel |

Dark mode uses deeper shadows plus a 1px white ring at 6% so edges stay visible.

## Components

- **Header:** sticky, translucent card color with blur, hairline bottom. Title 16/600, meta 12.5 muted.
- **Buttons:** 32px, 6px radius, 500 weight. Secondary: card fill, hairline, hover tint. Primary: accent fill, no border. Danger: red text, red border on hover.
- **Segmented controls** (view tabs, List/By swimlane, Mode): tinted track, raised white segment.
- **Inputs:** 32px, 6px radius, accent border and 3px ring on focus. Filter box has a search icon.
- **Cards:** 10px radius, hairline, faint shadow.
- **Data grid:** 40px rows, light header tint, softer row rules, hover tint, 2px accent focus cell.
- **Dialogs:** 12px radius, dialog shadow, scrim with slight blur.
- **Menus and popovers:** 8px radius, pop shadow, 4px inset items with 4px radius.
- **Timeline:** card with 10px radius; date scale in neutral ink; swimlane panels, bars and milestones unchanged.

## Motion

120 to 200 ms ease for hover, dialogs and the settings panel. `prefers-reduced-motion` is respected by the existing rules.

## Don'ts

No gradients, no glow, no radius above 12px, no shadow on static content beyond `--sh-card`, no webfonts, no CDN, no framework.
