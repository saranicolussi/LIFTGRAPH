# Persistent Relate store

`liftgraph.rl` is the single-file Relate store built from `data/csv` by `python -m liftgraph.build`.
Inspect it with the Relate CLI, read-only:

```bash
relate query -d store/liftgraph.rl --read-only
relate --json -d store/liftgraph.rl "MATCH (t:ServiceTicket:IneffectiveRepair) RETURN count(t)"
```
