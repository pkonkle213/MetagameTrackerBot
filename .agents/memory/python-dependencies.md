---
name: Python dependency installation
description: Replit's Nix-managed Python runtime requires project-local dependency installs.
---

Use `uv sync --locked --no-install-project` for this workspace's Python dependencies. In the Replit environment, uv installs into `.pythonlibs`, which the configured Python runtime already includes.

**Why:** The interpreter under `/nix/store` is immutable, so `uv pip install` targeting it fails with an externally-managed-environment error.

**How to apply:** Keep bot dependency installation project-local and lockfile-based. Do not install packages directly into the Nix interpreter.
