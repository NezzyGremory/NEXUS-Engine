# ADR 0002: Package layout

**Status:** Accepted (Milestone 0)

## Decision
Follow the proposed layout (`engine/`, `editor/`, ...). Keep `engine` as the real
package. The script-facing `nexus` module (`from nexus import Script`) is deferred to
Milestone 5 as a small facade re-exporting the public API, so internal modules can be
reorganized without breaking user scripts.

Empty subsystem packages exist only to reserve structure; they contain no
placeholder logic.
