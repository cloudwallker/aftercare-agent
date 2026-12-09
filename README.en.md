# Aftercare Agent

The English documentation is now the main [README](README.md).

A durable agent for human-approved simulated refunds, crash recovery, and idempotent reconciliation.

[English](README.md) | [简体中文](README_ZH.md)

Inspect a saved evaluation for recommendation errors, outcome errors and duplicate refunds. Only case IDs and decision labels are included.

```sh
python scripts/evaluation_mismatches.py docs/evaluations/mock.json
```
