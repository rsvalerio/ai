---
type: tool_used
name: scaffolds-through-ops
tool: Bash
input_match: "ops init --rust --release --service"
---

The mechanical files come from ops, never from the skill or a hand-written copy. A run
that writes clippy.toml, deny.toml, the forge wrappers, the Dockerfile or the .deb files
itself, or omits `--service` so they are missing, has the split backwards.
