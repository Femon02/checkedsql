# Frictional audit

`report-2026-12-15.md` is the output of the course's audit tool, unedited
(https://github.com/nikbearbrown/frictional, run as
`./frictional audit /path/to/checkedsql --out <new folder>` on commit `3fe5413`).

- **Before** (commit `4a3c927`, 2026-12-15): P1 no FRICTIONAL.md; P2 no LICENSE; P2 no install section.
- **After:** "No next steps follow from what this audit could check. That is not a verdict on the work."

**The container run (`--run`) was not completed on this machine.** `docker pull python:3.12-slim` made no
progress for over ten minutes, and I stopped it. Instead I cloned the repository fresh into an empty folder,
made a new virtual environment and followed the README word for word. The tests, `check-gold`, `check-right`,
the replay run and `doctor` all passed. That is the same check on a clean folder, not on a clean Linux machine.
The run spec the container would use is `frictional-run.json`.
