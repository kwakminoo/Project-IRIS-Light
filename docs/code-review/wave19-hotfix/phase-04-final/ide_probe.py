from pathlib import Path
import sys
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from iris.system import iris_ide_runtime as rt
from iris.system._check_iris_ide_bridge_nav import _self_check
state = ROOT / '.tmp/phase04-final-ide'
state.mkdir(parents=True, exist_ok=True)
with patch.object(rt, 'iris_state_dir', return_value=state), patch.object(rt, 'runtime_install_dir', rt.runtime_source_dir):
    _self_check()
