# Source inventory

This initial private snapshot contains the reviewed profile layout validator and its synthetic test suite, not a complete dual-display launcher distribution.

- `dual/mcdual_layout.py` — read-only validation of separate profile layouts and shared game resources.
- `tests/test-dual-layout.py` — temporary fixture tests for valid and invalid layouts.

Run `python3 -B tests/test-dual-layout.py` from the repository root. The test completed successfully with eleven reported PASS checks. This is a local synthetic test, not live simultaneous gameplay.

Other dual-display integration files will be admitted after review of private configuration, dependencies, upstream provenance and applicable licenses. No game binaries, accounts, world data, logs, internal infrastructure instructions, or historic private Git branches are included.

## Additional reviewed components

- `dual/mcdual-monitors.py`: generic monitor layout parser; synthetic fixture, no real device identifiers.
- `dual/probe/sdl3_probe.c` and `dual/probe/sdl3_fullscreen_cycles.c`: optional SDL3 diagnostics. Build with an appropriate SDL3 development environment; not compiled in this export.
- `tests/mcdual_tone_check.py`: local synthetic stereo signal checker. No recordings included.
- `dual/mcdual.conf.example` and `dual/desktop/*.desktop.in`: portable examples, not ready-to-run installers. Install directory must be supplied by the user.

Monitor self-test, synthetic tone check and configuration shell syntax passed. The probes' SDL3 compile/run is **NOT RUN**. Do not publish raw diagnostic outputs with real device identifiers or private user data. The live dual launcher and integration components are not yet a complete reproducible source snapshot.
