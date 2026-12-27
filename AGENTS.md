# Working on OutrunTheRain

Study how cycling speed affects intercepted rain over a fixed distance.
Build toward a scientifically validated interactive simulation. Follow
ROADMAP.md and implement only the requested stage.

- Communicate in French. Write code, identifiers, comments, docstrings,
  documentation and commit suggestions in English.
- Inspect Git status, files, interpreter and uv configuration first.
  Preserve user changes, the src layout, PyCharm settings and existing
  environment. Do not reinitialize Git or uv.
- Prefer Python 3.12 and use uv run for project commands. Keep V0
  standard-library only. Check compatibility and justify future dependencies.
- Keep functions small and typed. Separate SI calculations, explicit unit
  conversions and presentation. Validate inputs and document units.
  Avoid speculative abstractions and premature optimization.
- Challenge assumptions and explain trade-offs. Derive equations, check
  dimensions and test invariants, limiting cases and independent benchmarks.
  Preserve V0 as a reference for numerical models. Distinguish interception
  from absorption and empirical validation from mathematical checks.
- Implement and test routine changes autonomously. Run
  `uv run python main.py` and `uv run python -m unittest discover -s tests -v`.
  Check Git status and report only results actually observed.
- Ask before destructive operations or publishing. Never commit or push
  unless explicitly requested.
