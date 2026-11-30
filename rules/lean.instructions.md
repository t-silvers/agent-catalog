---
applyTo: "**/*.lean,**/lakefile.toml,**/lakefile.lean"
---

# Lean 4 Proof Discipline

- Never introduce `sorry`, `admit`, custom `axiom`, `unsafe`, `@[implemented_by ...]`, or `@[extern ...]` escape hatches in target proof modules.
- Preserve exact theorem statements and signatures; prove every obligation through the Lean kernel and verify axioms with `#print axioms` where applicable.
- Run full `lake build` (and repository verification) before reporting completion.
