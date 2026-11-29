---
name: App Storage listing metadata
description: How the installed Replit App Storage SDK exposes object upload times.
---

The public `Client.list()` result contains object names only, not update timestamps. Sorting those names does not establish which file was uploaded most recently. When recency matters, obtain each object's storage `updated` metadata through a narrowly scoped adapter and fail explicitly if timestamps are unavailable. The SDK's upload helpers also do not accept custom object metadata; set metadata on the underlying storage blob before uploading.

**Why:** Inventory sync must pick the actual latest upload rather than a lexicographically greatest filename. Upload attribution belongs in object metadata rather than filenames or file contents.

**How to apply:** Keep metadata-specific access isolated in the object-storage adapter; verify compatibility if the Replit SDK changes.
