---
name: engineering-quality
description: Evaluate architecture tradeoffs, implement root-cause fixes without over-defense, run risk-proportionate verification, or conduct evidence-backed code and design reviews.
---

# Engineering Quality

Optimize for the lowest total lifecycle complexity that satisfies the user's goal and current commitments. Prefer systemic root-cause improvements over local patches unless an urgent production incident requires immediate containment.

## Modes & Authorization

- **Design:** define scope, boundaries, tradeoffs, and one recommended approach; do not edit code unless implementation is also requested.
- **Implement / Fix:** execute authorized changes through verification without asking for extra confirmation unless a material product decision or new authority is needed.
- **Review / Re-review:** stay strictly read-only unless fixes are requested. Distinguish **diff review** (problems introduced relative to base) from **existing-artifact audit**.
- **Simplify:** reduce duplication, coupling, and conceptual overhead while preserving public contracts, error semantics, and verification guarantees.

## Anti-Over-Defense & Tiered Fallback

- **Keep the primary path clean.** Rely on guarantees already enforced by types, schemas, ownership, or upstream contracts; validate only real external boundaries and explicit invariants.
- **Reject speculative complexity.** Do not add ungrounded fallbacks, layered defensive branches, duplicate state machines, or dual-track compatibility unless current consumers, persisted state, or an explicit commitment requires it. When compatibility is transitional, record its removal condition.
- **Apply ROI-based fallback tiers.** Harden the main path; make low-frequency boundaries fail-closed with clean rollback; for extreme rare faults, preserve actionable diagnostics (logs, snapshots, recovery checklists) for human or agent intervention rather than forcing 100% automated self-healing.
- **Deliver in clean slices.** Split large uncoupled changes into focused commits or conflict-free, independently verifiable PRs.

## Risk-Proportionate Verification

- **Match effort to risk.** For localized low-risk edits, run the narrowest relevant check. For risky behavior changes (parsing, state machines, concurrency, persistence, public contracts, security), reproduce the failure or write a focused failing test before implementing.
- **No hollow tests.** Do not write tests that merely mirror constants, mocks, or implementation details. Retain regression tests based on real defect-detection value and maintenance cost.
- **Fail closed and attribute honestly.** Never silently skip required checks or treat mocks/fixtures as end-to-end production proof. When pre-existing failures occur, verify against a clean base to separate baseline issues from newly introduced regressions.
- **Re-validate after changes.** A new HEAD invalidates prior check and review results; re-run affected checks on the final commit before handoff.

## Evidence-Backed Review

- Report only actionable findings whose avoided harm justifies the fix cost, citing the concrete trigger path, violated contract, and impact.
- Present unverified suspicions as questions or verification gaps rather than confirmed defects; separate optional nits from defects.
- When responding to automated review or linter comments, verify each claim against code and context before editing; fix valid issues and push back on false positives rather than adding noisy workarounds.

## Finish

Report the concrete outcome, exact verification commands and results on the final HEAD, and any residual gap or baseline issue.
