"""Restart must serve the frontend that was built in the workspace."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from iris.system.iris_ide_runtime import IrisIdeRuntimeManager


class IdeFrontendSyncTests(unittest.TestCase):
    def test_missing_typescript_payload_is_restored_without_overwriting_plugins(self):
        with tempfile.TemporaryDirectory() as directory:
            source, installed = Path(directory) / 'source', Path(directory) / 'installed'
            relative = Path('plugins/vscode.typescript-language-features/extension')
            for root in (source, installed):
                (root / relative / 'deps/typescript').mkdir(parents=True)
                (root / relative / 'package.json').write_text('{"version":"1"}')
                (root / relative / 'deps/typescript/package.json').write_text('{"version":"5.9.3"}')
            library = source / relative / 'deps/typescript/lib'
            library.mkdir()
            (library / 'tsserver.js').write_text('validated payload')
            custom = installed / relative / 'custom-setting.json'
            custom.write_text('preserve')
            manager = IrisIdeRuntimeManager()
            with patch('iris.system.iris_ide_runtime.runtime_source_dir', return_value=source), \
                 patch('iris.system.iris_ide_runtime.runtime_install_dir', return_value=installed):
                manager._sync_prebuilt_frontend()
                target = installed / relative / 'deps/typescript/lib/tsserver.js'
                self.assertEqual(target.read_text(), 'validated payload')
                target.write_text('user payload')
                manager._sync_prebuilt_frontend()
                self.assertEqual(target.read_text(), 'user payload')
                self.assertEqual(custom.read_text(), 'preserve')

    def test_install_filter_preserves_nested_plugin_lib(self):
        from iris.system.iris_ide_runtime import _install_ignore
        root = Path('source')
        self.assertIn('lib', _install_ignore(root, root, ['lib', 'plugins']))
        self.assertNotIn('lib', _install_ignore(root, root / 'plugins/typescript', ['lib']))

    def test_installed_old_bundle_is_replaced_and_stale_build_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "workspace"
            installed = Path(directory) / "runtime"
            files = {
                "src/browser/iris-ide-frontend-contribution.ts": ("source", 100),
                "lib/browser/iris-ide-frontend-contribution.js": ("new URI handler", 200),
                "lib/frontend/bundle.js": ("new bundled URI handler", 300),
            }
            for rel, (content, timestamp) in files.items():
                file = source / rel
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(content)
                os.utime(file, (timestamp, timestamp))
            target = installed / "lib/frontend/bundle.js"
            target.parent.mkdir(parents=True)
            target.write_text("old tree ID handler")
            manager = IrisIdeRuntimeManager()
            with patch("iris.system.iris_ide_runtime.runtime_source_dir", return_value=source), \
                 patch("iris.system.iris_ide_runtime.runtime_install_dir", return_value=installed):
                manager._sync_prebuilt_frontend()
                self.assertEqual(target.read_text(), "new bundled URI handler")
                self.assertEqual((installed / "lib/browser/iris-ide-frontend-contribution.js").read_text(),
                                 "new URI handler")
                # A source edit after compilation must not publish a stale build.
                os.utime(source / "src/browser/iris-ide-frontend-contribution.ts", (400, 400))
                target.write_text("installed newer version")
                manager._sync_prebuilt_frontend()
                self.assertEqual(target.read_text(), "installed newer version")
                # A compilation without a subsequent rebundle is also stale.
                os.utime(source / "src/browser/iris-ide-frontend-contribution.ts", (100, 100))
                os.utime(source / "lib/browser/iris-ide-frontend-contribution.js", (400, 400))
                manager._sync_prebuilt_frontend()
                self.assertEqual(target.read_text(), "installed newer version")


if __name__ == "__main__":
    unittest.main()
