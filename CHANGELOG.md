# Changelog

## 2026-12-25

- **F-002 Logger and inverter simulator:** added `python -m simulator`, which pretends to be one data logger with one inverter and sends made-up but repeatable readings over TCP, so DIGI SIDL can be built and tested without hardware. Settings are in a TOML file. Register names and value ranges are placeholders. Guide: [docs/simulator.md](docs/simulator.md). Feature record: [F-002](docs/sdlc/features/F-002-logger-inverter-simulator/).
