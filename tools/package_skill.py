# SPDX-License-Identifier: Apache-2.0
"""Create a portable skill without copying any user configuration."""
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FILES = {"scripts/project.py": "src/research_audit_kit/project.py",
         "SKILL.md": "skills/rak-paper/SKILL.md",
         "scripts/paper.py": "src/research_audit_kit/paper.py", "LICENSE": "LICENSE"}

if __name__ == "__main__":
    with ZipFile(sys.argv[1], "x") as archive:
        for name, source in FILES.items():
            archive.writestr(ZipInfo("rak-paper/" + name), (ROOT / source).read_bytes(),
                             compress_type=ZIP_DEFLATED)
