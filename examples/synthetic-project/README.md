# SYNTHETIC fixture

No architectural source assets or generated footage are shipped. Run
`python scripts/offline_demo.py --project work/demo` to generate small FFmpeg test
patterns, fake provider acknowledgements and simulated operator/reviewer records.
The fixture is deliberately not a property layout and is not a real approval.
See fixtures.py for canonical mock contracts. The demo outputs local clips outside
Git and writes acceptance-summary.json with relative output paths and mock disclosures.
All FAKE_* provider identifiers and synthetic approvals are forbidden in real projects.
