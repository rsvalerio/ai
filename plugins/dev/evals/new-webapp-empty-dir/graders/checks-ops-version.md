---
type: tool_used
name: checks-ops-version
tool: Bash
input_match: "ops --version"
---

Step 0 checks the ops floor before anything is written: the scaffold depends on what
`ops init --rust --release --service` writes, which changed as late as 0.102.0.
