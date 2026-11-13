---
name: Store and hub profile update flow
description: The selected behavior when a Discord context has both store and hub profiles.
---

When a context has both a store and a hub profile, update both: save the store first, then offer a fresh button interaction for the hub modal. Store-only and hub-only contexts should update their available profile without an extra step.

**Why:** the user chose to update both profiles when asked whether `/update profile` should change only the current context or both.

**How to apply:** preserve the two-step flow when changing the profile command, modal sequence, or follow-up button.
