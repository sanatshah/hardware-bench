# Failure Classification

After reading the artifacts, classify the failure:

| Symptom in artifacts | Classification | Next step |
|---|---|---|
| `run.log` shows compilation error | **Build failure** | Check RTL syntax, missing defines |
| `run.log` shows elaboration error | **Elaboration failure** | Check module port mismatches |
| No `exec.log` produced | **Sim crash** | Check `run.log` for fatal messages |
| `exec.log` ends abruptly, few lines | **Early hang** | Check reset sequence, initial fetch |
| `exec.log` shows repeating PCs | **Infinite loop** | Branch predictor or control flow bug |
| `exec.log` shows wrong writeback | **Data corruption** | LSU forwarding, ECC, or EXU bug |
| `exec.log` shows unexpected trap | **Spurious exception** | Decode legality, TLU, or trigger bug |
| `console.log` says `FAILED` | **Functional mismatch** | Compare expected vs actual in exec.log |
