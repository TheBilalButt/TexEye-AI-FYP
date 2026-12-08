# Graphite + Copper design system — Premium Industrial Minimalism

**Single source:** `shared/src/tokens.ts`. The web app writes the tokens into CSS variables
(`web/src/lib/theme.tsx`); the mobile app reads them through `mobile/src/theme.tsx`. Screens use
the variables or the theme object only. The project stylesheet contains no hex colour values.

## Colours
* Brand: Graphite `#2E3136`, Copper `#C5754A`, Off-White `#F7F5F2`, Deep Charcoal `#1A1D21`,
  Muted Grey `#A4A7AD`, Slate `#4B4F55`, Copper Hover `#D28A5E`, Deep Copper `#9C502E`.
* Dark mode (default) and light mode use exactly the surface, border, text and button values of the approved tables.
* Functional status colours (success, minor, major, critical, review, info, neutral) are separate from copper.
  Light mode uses darker accessible text variants of the same hues.
* Copper is used sparingly: primary button, active navigation marker, focus ring, links, brand mark.

## Status display
Every status is a pill with **icon + text** (`StatusBadge` on web, `StatusChip` on mobile), never colour alone.
Internal values stay exact (`InInspection`); labels are readable ("In Inspection").

## Type, spacing, shape
* Inter (400/500/600/700); tabular numbers for figures; monospace for roll codes.
* 8-point spacing grid; radius 8 / 10 / 12 px; shadows only on menus, toasts and dialogs.
* Mobile touch targets ≥ 48 dp, primary actions 56 dp; one main action per screen.

## Components
Web (`web/src/components/ui.tsx`): Button (primary, secondary, ghost, danger, loading), Field, TextInput,
PasswordInput (show/hide), Select, StatusBadge, Tag, PageHeader, Card, Stat, EmptyState, Loading,
ErrorBanner, InfoBanner, PlannedTag, Modal (focus trap, Esc), ConfirmDialog; Shell with role navigation.
Mobile (`mobile/src/components/`): Txt, Button, Card, Field (password toggle), StatusChip, Banner, Row, Screen, LogoMark.

## Future functions
Shown with a neutral **Next phase** tag and an honest empty state. They never show invented data or
pretend to work.

## Textile identity
The brand mark is a woven grid (copper warp, grey weft) with an inspection "eye". A faint weave pattern
appears only on the sign-in brand panel — never behind operational data.
