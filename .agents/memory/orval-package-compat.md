---
name: Orval package compatibility
description: Package registry and runtime constraints affecting OpenAPI client generation.
---

When updating OpenAPI generation, Orval's supported `execa` 9 dependency path currently resolves to a cross-spawn 7 release blocked by the package registry. Cross-spawn 8 is ESM-only and breaks Execa 9's default import. Orval 8.51.0 works with the targeted `execa` 10.2.1 override, which removes cross-spawn from the dependency chain.

**Why:** The workspace's registry rejected the otherwise compatible cross-spawn 7 package, while the existing cross-spawn 8 override made code generation crash before producing clients.

**How to apply:** Keep the `orval>execa` override and verify with `pnpm --filter @workspace/api-spec run codegen` after changes to Orval or the workspace package policy.
