"""Focused real Qt/MainWindow/IDE probe, isolated DB/Wiki/config/workspace, no model."""
from pathlib import Path
import json
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).parent
from iris.ui.qt_bootstrap import ensure_qt_webengine_ready
ensure_qt_webengine_ready()
from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtWidgets import QApplication
from iris.system import iris_ide_runtime as rt
from iris.storage.database import Database
from iris.storage.user_profile import load_user_profile, save_user_profile
from iris.knowledge.iris_wiki import IrisWiki
from iris.ui.window import main_window as mw
from iris.ui.control_actions.project import project_write_file

def pause(seconds):
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()

def main():
    app = QApplication(sys.argv)
    sandbox = Path(tempfile.mkdtemp(prefix="iris-final-ide-"))
    workspace = sandbox / "workspace"
    workspace.mkdir()
    db = Database(sandbox / "iris.db")
    profile = load_user_profile(db)
    profile.preferred_ide = "iris_ide"
    save_user_profile(db, profile)
    wiki = IrisWiki(docs_root=sandbox / "docs", user_root=sandbox / "wiki")
    rows = []
    with patch.object(rt, 'iris_state_dir', return_value=sandbox), \
         patch.object(rt, 'runtime_install_dir', rt.runtime_source_dir), \
         patch.object(mw, 'Database', return_value=db), patch.object(mw, 'IrisWiki', return_value=wiki):
        win = mw.MainWindow(test_mode=True)
        win.show()
        try:
            err = win._open_ide_folder(str(workspace), source="chat")
            assert not err, err
            err = win._wait_for_iris_ide_workspace(str(workspace))
            assert not err, err
            pause(4)
            for name, body in (("TodoList.tsx", "export default function TodoList() { return <div>hello</div>; }\n"),
                               ("App.tsx", "import TodoList from './TodoList';\nexport default TodoList;\n"),
                               ("TodoList.tsx", "export default function TodoList() { return <div>updated</div>; }\n")):
                result = project_write_file(win, {"project_root": str(workspace), "path": name, "content": body})
                rows.append({"path": name, "result": result, "readback": (workspace / name).read_text(encoding="utf-8")})
                print(json.dumps(rows[-1], ensure_ascii=False), flush=True)
                assert result["ok"], result
                assert rows[-1]["readback"] == body
            pause(1)
            win._iris_ide_window._view.grab().save(str(OUT / "ide-editor.png"))
            app.primaryScreen().grabWindow(0).save(str(OUT / "ide-desktop.png"))
        finally:
            (OUT / "ide-app-results.json").write_text(json.dumps({"workspace": str(workspace), "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
            win.close()
            rt.shared_iris_ide_runtime().stop()
            app.processEvents()

if __name__ == '__main__':
    main()
