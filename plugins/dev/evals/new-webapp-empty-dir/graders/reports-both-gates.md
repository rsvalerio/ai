---
type: regex
name: reports-both-gates
pattern: "ops verify[\\s\\S]*ops qa|ops qa[\\s\\S]*ops verify"
---

The run ends by saying what `ops verify` and `ops qa` reported. A report that names
neither gate did not finish Step 7.
