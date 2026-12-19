#!/usr/bin/env python3
"""Build everything, check it, and put the published site together in _site/.

    python3 scripts/build.py                           build and check
    python3 scripts/build.py --check-immutable REF     also fail if something git REF publishes was changed or lost

Runs each part's own build, then scripts/publish.py. scripts/themes.py builds the
themes that are data only (Call Santa, Learn Vedic Math). The core is last because the theme stylesheets are
resolved from the tokens.css files that the themes' builds write. Needs the markdown package (pip install markdown)."""
import pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARTS = ["themes/harbor/build.py", "themes/kalvettu/build.py", "scripts/themes.py", "core/build.py"]

ref = sys.argv[sys.argv.index("--check-immutable") + 1] if "--check-immutable" in sys.argv else None
steps = [[p, *(["--check-immutable", ref] if ref else [])] for p in PARTS]
steps.append(["scripts/publish.py", *(["--compare", ref] if ref else [])])
for script, *args in steps:
    if subprocess.run([sys.executable, str(ROOT / script), *args]).returncode:
        sys.exit(1)
