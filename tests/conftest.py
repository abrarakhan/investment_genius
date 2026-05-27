import sys
import pathlib
# Ensure project root is on sys.path for imports like `src` during pytest
project_root = pathlib.Path(__file__).resolve().parents[1]
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))
