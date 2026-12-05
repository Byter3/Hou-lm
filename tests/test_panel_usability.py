"""Connection and composer regression tests: Qt, synthetic HIPs, loopback only."""

import copy
import unittest
from unittest import mock

import test_panel as qt_support
import test_panel_history as history_support

if qt_support._qt_available:
    from PySide2 import QtGui
    panel = qt_support.panel


@unittest.skipUnless(qt_support._qt_available, qt_support._qt_reason)
class PanelUsabilityTests(unittest.TestCase):
    setUpClass = classmethod(history_support.PanelHistoryTests.setUpClass.__func__)
    tearDownClass = classmethod(history_support.PanelHistoryTests.tearDownClass.__func__)
    setUp = history_support.PanelHistoryTests.setUp
    tearDown = history_support.PanelHistoryTests.tearDown
    destroy_widget = history_support.PanelHistoryTests.destroy_widget
    wait_for = history_support.PanelHistoryTests.wait_for
    connect = history_support.PanelHistoryTests.connect
    seed_chat = history_support.PanelHistoryTests.seed_chat
    saved_active = history_support.PanelHistoryTests.saved_active

    def draft_with_reference(self):
        draft = "Inspect the composition of this scene without changing it."
        self.widget.prompt.setPlainText(draft)
        image = QtGui.QImage(80, 60, QtGui.QImage.Format_RGB32)
        image.fill(QtGui.QColor("#2c7da0"))
        self.widget._attach_image(image)
        self.widget._checkpoint()
        return draft, copy.deepcopy(self.widget._reference_images)

    def test_selecting_model_preserves_unsent_draft_and_reference_but_separates_history(self):
        self.connect(scene_access=True)
        old_id = self.seed_chat()
        draft, references = self.draft_with_reference()
        self.widget.models.setCurrentIndex(self.widget.models.findData("permitted-cloud"))
        self.assertEqual(self.widget.prompt.toPlainText(), draft)
        self.assertEqual(self.widget._reference_images, references)
        self.assertEqual(self.widget._messages, [])
        self.assertEqual(self.saved_active()["draft"], draft)
        self.assertEqual(self.saved_active()["draft_attachments"], references)
        self.assertEqual(self.saved_active()["model"], "permitted-cloud")
        old = next(c for c in self.widget._history.document["conversations"] if c["id"] == old_id)
        self.assertEqual(old["model"], "permitted-local")
        self.assertEqual(old["messages"][0]["content"], "Explain this scene")
        self.assertTrue(all(request[0] == "GET" for request in qt_support.StudioHandler.requests))

    def test_scene_toggle_preserves_composer_and_explicit_new_chat_clears_it(self):
        self.connect(scene_access=True)
        self.seed_chat()
        draft, references = self.draft_with_reference()
        self.widget.scene_tools.setChecked(False)
        self.assertEqual(self.widget.prompt.toPlainText(), draft)
        self.assertEqual(self.widget._reference_images, references)
        self.assertEqual(self.widget._messages, [])
        self.assertFalse(self.widget.scene_tools.isChecked())
        self.widget._new_chat()
        self.assertEqual(self.widget.prompt.toPlainText(), "")
        self.assertEqual(self.widget._reference_images, [])
        self.assertTrue(all(request[0] == "GET" for request in qt_support.StudioHandler.requests))

    def test_refresh_models_keeps_conversation_route_and_unsent_draft(self):
        self.connect(scene_access=True)
        self.widget.models.setCurrentIndex(self.widget.models.findData("permitted-cloud"))
        old_id = self.seed_chat()
        messages = copy.deepcopy(self.widget._messages)
        draft, references = self.draft_with_reference()
        self.assertEqual(self.widget.connect_button.text(), "Refresh models")
        self.assertTrue(self.widget.connect_button.isEnabled())
        self.widget.connect_button.click()
        self.wait_for(lambda: self.widget._reply is None)
        self.assertEqual(len(qt_support.StudioHandler.requests), 2)
        self.assertTrue(all(request[0] == "GET" for request in qt_support.StudioHandler.requests))
        self.assertEqual(self.widget._history.active["id"], old_id)
        self.assertEqual(self.widget._messages, messages)
        self.assertEqual(self.widget.models.currentData(), "permitted-cloud")
        self.assertEqual(self.widget.prompt.toPlainText(), draft)
        self.assertEqual(self.widget._reference_images, references)

    def test_missing_saved_model_requires_explicit_choice_and_can_return_on_refresh(self):
        self.connect(scene_access=True)
        self.widget.models.setCurrentIndex(self.widget.models.findData("permitted-cloud"))
        old_id = self.seed_chat()
        draft, references = self.draft_with_reference()
        self.widget._models_loaded([{"id": "permitted-local", "name": "Studio Local"}])
        self.widget._update_controls()
        self.assertEqual(self.widget.models.currentIndex(), -1)
        self.assertEqual(self.widget._preferred_model, "permitted-cloud")
        self.assertFalse(self.widget.send_button.isEnabled())
        self.assertIn("saved model is unavailable", self.widget.status.text())
        self.assertEqual(self.widget._history.active["id"], old_id)
        self.assertEqual(self.widget.prompt.toPlainText(), draft)
        self.widget._connect()
        self.wait_for(lambda: self.widget._reply is None)
        self.assertEqual(self.widget.models.currentData(), "permitted-cloud")
        self.assertEqual(self.widget._history.active["id"], old_id)
        self.assertEqual(self.widget._reference_images, references)
        self.assertTrue(self.widget.send_button.isEnabled())
        self.assertTrue(all(request[0] == "GET" for request in qt_support.StudioHandler.requests))

    def test_empty_model_list_does_not_forget_saved_model_or_clear_history(self):
        self.connect(scene_access=True)
        self.widget.models.setCurrentIndex(self.widget.models.findData("permitted-cloud"))
        old_id = self.seed_chat()
        draft, _ = self.draft_with_reference()
        self.widget._models_loaded([])
        self.widget._update_controls()
        self.assertEqual(self.widget._preferred_model, "permitted-cloud")
        self.assertEqual(self.widget.models.currentIndex(), -1)
        self.assertEqual(self.widget.prompt.toPlainText(), draft)
        self.assertEqual(self.widget._history.active["id"], old_id)
        panel.core.save_preferences.assert_called_with(self.base, "permitted-cloud",
            auto_run_commands=False, response_wait_minutes=self.widget.response_wait_minutes.value())
        self.widget._connect()
        self.wait_for(lambda: self.widget._reply is None)
        self.assertEqual(self.widget.models.currentData(), "permitted-cloud")
        self.assertEqual(self.widget._history.active["id"], old_id)

    def test_rejected_login_enables_reconnect_without_deleting_or_replaying(self):
        self.connect()
        old_id = self.seed_chat()
        messages = copy.deepcopy(self.widget._messages)
        qt_support.StudioHandler.chat_responses.append((401, {"error": "synthetic-invalid-token"}))
        self.widget.prompt.setPlainText("My follow-up")
        self.widget._send()
        self.wait_for(lambda: self.widget._reply is None)
        self.assertFalse(self.widget._connected)
        self.assertTrue(self.widget.connect_button.isEnabled())
        self.assertEqual(self.widget.connect_button.text(), "Connect")
        self.assertFalse(self.widget.send_button.isEnabled())
        self.assertEqual(self.widget.prompt.toPlainText(), "My follow-up")
        self.assertEqual(self.widget._messages, messages)
        panel.credentials.delete_key.assert_not_called()
        self.widget._connect()
        self.wait_for(lambda: self.widget._reply is None)
        self.assertTrue(self.widget._connected)
        self.assertEqual(self.widget._messages, messages)
        self.assertEqual(self.widget._history.active["id"], old_id)
        self.assertEqual(self.widget.prompt.toPlainText(), "My follow-up")
        self.assertEqual(sum(r[0] == "POST" for r in qt_support.StudioHandler.requests), 1)
        panel.credentials.delete_key.assert_not_called()

    def test_service_failure_does_not_sign_out(self):
        self.connect()
        qt_support.StudioHandler.chat_responses.append((503, {"error": "synthetic-service-unavailable"}))
        self.widget.prompt.setPlainText("My question")
        self.widget._send()
        self.wait_for(lambda: self.widget._reply is None)
        self.assertTrue(self.widget._connected)
        self.assertTrue(self.widget.send_button.isEnabled())
        panel.credentials.delete_key.assert_not_called()


if __name__ == "__main__":
    unittest.main()
