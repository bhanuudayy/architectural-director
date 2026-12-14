# Engineering boundaries
Keep this an offline Python 3.11+ engine with a documented agent/manual MCP handoff.
Never add a generation API client, Blender parser, arbitrary shell execution,
background worker or scene editing. Only the runtime head may operate Higgsfield.
Do not run real generation tests. Use `python -m unittest discover -s tests -v`
and `python scripts/offline_demo.py --project work/demo` for verification.
Do not commit production projects, credentials, signed URLs or generated footage.
Keep src/archfilm canonical; regenerate archives after changes and check hashes.
Preserve intent-before-submit, single-slot ambiguity, human pilot calibration,
evidence-bound reviews, rejection gates and explicit billing authorization.
Report mocks, procedural independence, unsupported runtime capabilities and host
checks truthfully. No claims of Windows or live connector execution without evidence.
