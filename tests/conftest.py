"""pytest 的路径准备：内核检出存在时把它加进 sys.path（与产线同一份 ggcore）。"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KERNEL_SRC = ROOT / ".cache" / "gg4py" / "src"

if KERNEL_SRC.is_dir() and str(KERNEL_SRC) not in sys.path:
    sys.path.insert(0, str(KERNEL_SRC))
