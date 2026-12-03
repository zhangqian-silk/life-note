---
name: frontend-design
description: Design, implement, polish, or review web interfaces with cohesive visual craft, anti-slop discipline, accessibility, and mandatory real-browser visual verification.
---

# Frontend Design

Build interfaces that feel deliberately crafted for the product and audience rather than assembled from generic AI templates. Preserve an established product's visual language unless a redesign is explicitly requested.

## Modes

- **Design:** propose layout hierarchy, visual direction, typography, palette roles, and key interaction states; do not edit code unless requested.
- **Implement / Polish:** build or refine the surface and verify it visually in a real browser.
- **Review:** inspect code and rendered output read-only and report concrete visual, UX, or accessibility findings.

## Anti-Slop Discipline

Avoid default template patterns that make pages look generic or artificial:
- Do not stack decorative purple/neon gradients, glassmorphism cards-inside-cards, arbitrary glowing borders, or filler metric cards that carry no real user value.
- Do not invent placeholder dashboards, fake KPI numbers, or verbose marketing copy; show the actual product workflow, content, or realistic domain data.
- Keep layouts intentional: establish one clear primary action and reading flow per view; match density to the task (compact for operational tools, generous breathing room for editorial or landing surfaces).
- Do not add captions under self-explanatory visuals or decorative motion that slows down routine work. Prefer subtle state-explaining transitions and respect `prefers-reduced-motion`.

## System & Accessibility Rules

- **Reuse before inventing.** Adopt existing design tokens, components, and CSS variables first; centralize any new colors, spacing, radii, and elevation values.
- **Semantic palette.** Define explicit roles for foreground, background, surface, border, muted text, accent, success, warning, and destructive states with legible contrast in both light and dark modes (where supported).
- **Real states.** Handle hover, focus-visible, active, disabled, loading, empty, error, and long-text overflow states cleanly.
- **Container-aware & keyboard-usable.** Build layouts responsive to both container and viewport widths (desktop and narrow mobile); prefer semantic HTML, native controls, proper labels, and full keyboard navigation.

## Mandatory Visual Finish Gate

Do not declare a UI implementation or polish task done solely because code compiles or unit tests pass:
1. Render the changed surface in a real browser (pair with `web-verification` when starting a local dev server or driving interactions).
2. Capture and inspect rendered views across **desktop and narrow/mobile widths**, and **both light and dark themes** when the app supports theming.
3. Check directly from the rendered result for clipping, horizontal overflow, misaligned columns, weak contrast, broken icons/fonts, and console/network errors.
4. Fix any visual defects found and re-inspect before handoff. Keep temporary evidence screenshots outside the Git repository unless explicitly requested.

If browser rendering is genuinely unavailable in the environment, disclose that verification gap explicitly instead of claiming visual confirmation.
