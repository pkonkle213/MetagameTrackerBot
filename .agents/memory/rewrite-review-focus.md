---
name: Rewrite review focus
description: The user's requested standard for ongoing bot rewrite work.
---

Prioritize clean code with clear single responsibilities. Check apparent unused functions for all callers before removing them.

**Why:** The user asked to continue the rewrite with this focus and specifically include caller checks.

**How to apply:** During future refactoring, split functions only when they mix real responsibilities; account for framework decorators and dynamic registrations before classifying a function as dead.
