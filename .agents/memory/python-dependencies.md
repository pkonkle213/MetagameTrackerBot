---
name: Python dependency installation
description: Replit's Nix-managed Python runtime requires project-local dependency installs.
---

Use `uv sync --locked --no-install-project` for this workspace's Python dependencies. In the Replit environment, uv installs into `.pythonlibs`, which the configured Python runtime already includes.

**Why:** The interpreter under `/nix/store` is immutable, so `uv pip install` targeting it fails with an externally-managed-environment error.

**How to apply:** Keep bot dependency installation project-local and lockfile-based. Do not install packages directly into the Nix interpreter.

If an editor reports an unresolved import, verify it with `uv run python` before adding or reinstalling packages. The editor may be using a different interpreter; point Python tooling at `.pythonlibs/bin/python` and reload its language server.

**Why:** `discord` imported successfully from the project environment while the editor diagnostic remained after interpreter and Pyright path configuration.

**How to apply:** Treat runtime imports and editor diagnostics as separate checks. If runtime resolution works, align or reload the editor environment before changing project dependencies.
