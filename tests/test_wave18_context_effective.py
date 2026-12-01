"""WAVE 18 HF-03: ContextWindowLayers honesty — usable budget ≠ advertised."""

from __future__ import annotations

import sys
import types
import unittest
from unittest.mock import patch

from PyQt6.QtWidgets import QApplication

_APP = QApplication.instance() or QApplication(sys.argv)

from iris.infrastructure.ollama_client import ContextWindowLayers, OllamaClient  # noqa: E402
from iris.ui.window.main_window import MainWindow  # noqa: E402


class TestWave18ContextEffective(unittest.TestCase):
    def test_layers_advertised_without_modelfile_uses_conservative_budget(self):
        client = OllamaClient()
        metadata = {
            "capabilities": ["completion", "tools"],
            "model_info": {"example.context_length": 131072},
        }
        with (
            patch.object(client, "show_model", lambda *_a, **_k: metadata),
            patch.object(client, "loaded_context_length", lambda *_a, **_k: None),
        ):
            layers = client.context_window_layers(
                "example", requested=64000, user_configured=64000,
            )
        self.assertIsInstance(layers, ContextWindowLayers)
        self.assertEqual(layers.advertised, 131072)
        self.assertEqual(layers.requested, 64000)
        self.assertEqual(layers.allocation_status, "UNKNOWN")
        self.assertEqual(layers.user_configured, 64000)
        self.assertEqual(layers.safe_usable_budget, 4096)
        self.assertEqual(layers.budget_source, "conservative_default")
        self.assertEqual(layers.loaded_status, "UNKNOWN")
        self.assertIsNone(layers.effective_loaded)

    def test_layers_modelfile_num_ctx_caps_by_advertised(self):
        client = OllamaClient()
        metadata = {
            "capabilities": ["completion", "tools"],
            "model_info": {"example.context_length": 131072},
            "parameters": "temperature 0.5\nnum_ctx 8192",
        }
        with (
            patch.object(client, "show_model", lambda *_a, **_k: metadata),
            patch.object(client, "_get_json", lambda *_a, **_k: {
                "models": [{"name": "example:latest", "context_length": 8192}],
            }),
        ):
            layers = client.context_window_layers("example", requested=16384)
            # /v1 cannot apply requested; budget stays Modelfile-capped.
            tuple_view = client.openai_context_budget(
                "example", requested=16384, metadata=metadata,
            )
        self.assertEqual(layers.safe_usable_budget, 8192)
        self.assertEqual(layers.budget_source, "loaded")
        self.assertEqual(layers.effective_loaded, 8192)
        self.assertEqual(layers.loaded_status, "OBSERVED")
        self.assertEqual(layers.requested, 16384)
        self.assertEqual(tuple_view, (131072, 8192, 8192, True))

    def test_loaded_context_is_effective_even_when_default_or_profile_disagrees(self):
        client = OllamaClient()
        metadata = {"model_info": {"example.context_length": 131072}, "parameters": "num_ctx 64000"}
        with patch.object(client, "loaded_context_length", return_value=8192):
            layers = client.context_window_layers("example", requested=64000, metadata=metadata)
        self.assertEqual(layers.effective_loaded, 8192)
        self.assertEqual(layers.safe_usable_budget, 8192)
        self.assertEqual(layers.budget_source, "loaded")
        self.assertEqual(layers.requested, 64000)
        self.assertEqual(layers.allocation_status, "MISMATCH")
        metadata["parameters"] = ""
        with patch.object(client, "loaded_context_length", return_value=32768):
            layers = client.context_window_layers("example", metadata=metadata)
        self.assertEqual(layers.safe_usable_budget, 32768)
        self.assertEqual(layers.allocation_status, "UNREQUESTED")

    def test_gui_context_limit_uses_safe_usable_not_advertised(self):
        win = types.SimpleNamespace(
            _context_limit_cache={},
            _context_layers_cache={},
            _settings=types.SimpleNamespace(ollama_base_url="http://127.0.0.1:11434"),
        )
        win._context_layers_for = types.MethodType(MainWindow._context_layers_for, win)
        win._context_limit_for = types.MethodType(MainWindow._context_limit_for, win)
        layers = ContextWindowLayers(
            advertised=131072,
            user_configured=64000,
            requested=64000,
            effective_loaded=None,
            safe_usable_budget=4096,
            reserved_output=None,
            tool_schema_budget=None,
            loaded_status="UNKNOWN",
            budget_source="conservative_default",
        )
        fake = types.SimpleNamespace(
            context_window_layers=lambda *_a, **_k: layers,
        )
        with patch("iris.infrastructure.ollama_client.OllamaClient", return_value=fake):
            limit = win._context_limit_for("example")
        self.assertEqual(limit, 4096)
        self.assertNotEqual(limit, layers.advertised)

    def test_gui_unknown_local_allocation_does_not_show_model_maximum(self):
        win = types.SimpleNamespace(_context_limit_cache={}, _context_layers_for=lambda _model: None,
                                    _settings=types.SimpleNamespace(ollama_base_url="http://127.0.0.1:11434"))
        with patch("iris.infrastructure.ollama_client.OllamaClient") as client:
            client.return_value.model_context_length.return_value = 131072
            limit = MainWindow._context_limit_for(win, "gpt-oss:20b")
        self.assertEqual(limit, 4096)

    def test_context_ring_tooltip_distinguishes_advertised_when_different(self):
        from iris.ui.widgets.context_ring import ContextRingWidget

        ring = ContextRingWidget()
        ring.set_usage(100, 4096, advertised=131072, status="Context allocation unverified")
        tip = ring.toolTip()
        self.assertIn("4096", tip.replace(",", ""))
        self.assertIn("131072", tip.replace(",", ""))
        self.assertIn("allocation unverified", tip)
        self.assertTrue(
            "usable" in tip.lower() or "advertised" in tip.lower() or "모델" in tip,
        )


if __name__ == "__main__":
    unittest.main()
