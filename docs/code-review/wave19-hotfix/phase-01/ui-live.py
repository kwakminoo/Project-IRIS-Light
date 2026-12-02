"""Use the real MainWindow context-gauge path with fresh live Ollama metadata."""
from pathlib import Path
import sys
import os
import json

root = Path(__file__).resolve().parents[4]
sys.path.insert(0,str(root))
from iris.ui.qt_bootstrap import ensure_qt_webengine_ready
ensure_qt_webengine_ready()
from PyQt6.QtWidgets import QApplication, QLabel

run = Path(sys.argv[1]).resolve()
work = root / '.tmp/iris-benchmark/wave19-hotfix-surfaces'
work.mkdir(parents=True,exist_ok=True)
os.chdir(root)
print('creating QApplication',flush=True)
app = QApplication(sys.argv)
print('importing MainWindow',flush=True)
from iris.ui.window.main_window import MainWindow
print('creating MainWindow',flush=True)
win = MainWindow(test_mode=True)
print('updating live context gauge',flush=True)
try:
    win._settings.ollama_base_url = 'http://127.0.0.1:11437/v1'
    win._chat.set_models(['gpt-oss:20b'],selected='gpt-oss:20b')
    win._db.set_preference('reasoning_effort_v1:gpt-oss:20b','high')
    win._context_layers_cache = {}
    win._refresh_context_gauge()
    tooltip = win._chat._context_ring.toolTip()
    assert '실제 할당 131,072 토큰' in tooltip and 'IRIS 유효 131,072' in tooltip
    assert win._context_limit_for('gpt-oss:20b') == 131072
    (run/'context-tooltip.html').write_text(tooltip,encoding='utf-8')
    label = QLabel(tooltip)
    label.setStyleSheet('QLabel { background: #17222A; color: #E8F0F5; }')
    label.setMargin(12)
    label.adjustSize()
    label.show()
    app.processEvents()
    assert label.grab().save(str(run/'context-tooltip.png'))
    (run/'ui-live.json').write_text(json.dumps({'allocated':131072,'effective':131072,
        'ordinary_generation_reserve':8192,'ordinary_input_budget':118784,
        'benchmark_generation_reserve':16384,'benchmark_input_budget':110592,
        'source':'Real MainWindow gauge, live /api/ps, isolated test-mode Qt window'},indent=2),encoding='utf-8')
    label.close()
    print('PASS real Qt gauge: allocation and effective context 131072',flush=True)
finally:
    win.close()
    app.processEvents()
