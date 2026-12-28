# Source inventory

This initial private snapshot contains the reviewed profile layout validator and its synthetic test suite, not a complete dual-display launcher distribution.

- `dual/mcdual_layout.py` — read-only validation of separate profile layouts and shared game resources.
- `tests/test-dual-layout.py` — temporary fixture tests for valid and invalid layouts.

Run `python3 -B tests/test-dual-layout.py` from the repository root. The test completed successfully with eleven reported PASS checks. This is a local synthetic test, not live simultaneous gameplay.

Other dual-display integration files will be admitted after review of private configuration, dependencies, upstream provenance and applicable licenses. No game binaries, accounts, world data, logs, internal infrastructure instructions, or historic private Git branches are included.
