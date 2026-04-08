import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from src.openai_compat_client import (
    _build_modelscope_image_payload,
    _edit_image_via_modelscope,
    _extract_modelscope_image_url,
)
from src.provider_utils import (
    detect_provider,
    resolve_default_image_edit_model,
    resolve_default_text_model,
)


class ProviderUtilsTests(unittest.TestCase):
    def test_modelscope_provider_defaults(self) -> None:
        base_url = "https://api-inference.modelscope.cn/v1"
        self.assertEqual(detect_provider(base_url), "modelscope")
        self.assertEqual(resolve_default_text_model(base_url), "moonshotai/Kimi-K2.5")
        self.assertEqual(
            resolve_default_image_edit_model(base_url),
            "FireRedTeam/FireRed-Image-Edit-1.1",
        )


class ModelScopeImageEditTests(unittest.TestCase):
    def test_build_payload_contains_base64_variants(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp.write(b"fake-image-bytes")
            image_path = tmp.name

        try:
            payloads = _build_modelscope_image_payload(
                "FireRedTeam/FireRed-Image-Edit-1.1",
                "remove text",
                image_path,
            )
        finally:
            os.unlink(image_path)

        self.assertEqual(len(payloads), 3)
        self.assertIn("image_url", payloads[0])
        self.assertTrue(payloads[0]["image_url"].startswith("data:image/png;base64,"))
        self.assertIn("image_base64", payloads[1])

    def test_extract_modelscope_image_url_supports_string_or_object(self) -> None:
        self.assertEqual(
            _extract_modelscope_image_url({"output_images": ["https://example.com/a.png"]}),
            "https://example.com/a.png",
        )
        self.assertEqual(
            _extract_modelscope_image_url({"images": [{"url": "https://example.com/b.png"}]}),
            "https://example.com/b.png",
        )

    @patch("src.openai_compat_client._download_image", return_value=b"edited-image")
    @patch(
        "src.openai_compat_client._poll_modelscope_task",
        return_value={"task_status": "SUCCEED", "output_images": ["https://example.com/final.png"]},
    )
    @patch("src.openai_compat_client.httpx.Client")
    @patch("src.openai_compat_client._get_api_key", return_value="token")
    @patch("src.openai_compat_client._get_base_url", return_value="https://api-inference.modelscope.cn/v1")
    def test_async_modelscope_image_edit_is_polled(
        self,
        _mock_base_url,
        _mock_api_key,
        mock_httpx_client,
        mock_poll_task,
        mock_download,
    ) -> None:
        post_response = MagicMock()
        post_response.is_success = True
        post_response.json.return_value = {"task_id": "task-123"}

        client_instance = MagicMock()
        client_instance.post.return_value = post_response
        mock_httpx_client.return_value.__enter__.return_value = client_instance

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp.write(b"fake-image-bytes")
            image_path = tmp.name

        try:
            result = _edit_image_via_modelscope(
                "FireRedTeam/FireRed-Image-Edit-1.1",
                "remove text",
                image_path,
            )
        finally:
            os.unlink(image_path)

        self.assertEqual(result, b"edited-image")
        client_instance.post.assert_called()
        mock_poll_task.assert_called_once_with(
            "https://api-inference.modelscope.cn/v1",
            "token",
            "task-123",
        )
        mock_download.assert_called_once_with("https://example.com/final.png")


if __name__ == "__main__":
    unittest.main()
