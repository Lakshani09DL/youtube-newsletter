import sys
import types
import importlib

import pytest
from pytest_mock import MockerFixture


@pytest.fixture
def transcript_module(mocker: MockerFixture):
    # Stub external dependencies before importing the module under test
    ytapi_mod = types.ModuleType("youtube_transcript_api")
    proxies_mod = types.ModuleType("youtube_transcript_api.proxies")
    dotenv_mod = types.ModuleType("dotenv")

    def dummy_load_dotenv(*args, **kwargs):
        return None

    class DummyYT:
        def __init__(self, *args, **kwargs):
            pass

        def fetch(self, video_id):
            return []

    class DummyProxy:
        def __init__(self, *args, **kwargs):
            pass

    ytapi_mod.YouTubeTranscriptApi = DummyYT
    proxies_mod.WebshareProxyConfig = DummyProxy
    dotenv_mod.load_dotenv = dummy_load_dotenv

    mocker.patch.dict(
        sys.modules,
        {
            "youtube_transcript_api": ytapi_mod,
            "youtube_transcript_api.proxies": proxies_mod,
            "dotenv": dotenv_mod,
        },
    )

    # Ensure a fresh import each time
    sys.modules.pop("youtube.transcript", None)

    module = importlib.import_module("youtube.transcript")
    # Ensure credentials exist in the module under test
    setattr(module, "proxy_username", "test_user")
    setattr(module, "proxy_password", "test_pass")
    return module


def test_fetch_transcript_concatenates_texts_in_order(mocker: MockerFixture, transcript_module):
    yt_cls_mock = mocker.patch.object(transcript_module, "YouTubeTranscriptApi", autospec=True)
    yt_instance = yt_cls_mock.return_value
    yt_instance.fetch.return_value = [{"text": "Hello"}, {"text": "world!"}]

    result = transcript_module.fetch_transcript("vid123")

    assert result == "Hello world!"
    yt_instance.fetch.assert_called_once_with("vid123")


def test_fetch_transcript_supports_objects_with_text_attr(mocker: MockerFixture, transcript_module):
    yt_cls_mock = mocker.patch.object(transcript_module, "YouTubeTranscriptApi", autospec=True)
    yt_instance = yt_cls_mock.return_value

    class Item:
        def __init__(self, text):
            self.text = text

    yt_instance.fetch.return_value = [Item("First"), Item("Second"), Item("Third")]

    result = transcript_module.fetch_transcript("abc")
    assert result == "First Second Third"
    yt_instance.fetch.assert_called_once_with("abc")


def test_fetch_transcript_uses_proxy_and_calls_api(mocker: MockerFixture, transcript_module):
    proxy_mock = mocker.patch.object(transcript_module, "WebshareProxyConfig", autospec=True)
    yt_cls_mock = mocker.patch.object(transcript_module, "YouTubeTranscriptApi", autospec=True)
    yt_instance = yt_cls_mock.return_value
    yt_instance.fetch.return_value = []

    result = transcript_module.fetch_transcript("video_001")

    assert result == ""
    proxy_mock.assert_called_once_with(
        proxy_username="test_user",
        proxy_password="test_pass",
    )
    yt_cls_mock.assert_called_once_with(proxy_config=proxy_mock.return_value)
    yt_instance.fetch.assert_called_once_with("video_001")


def test_fetch_transcript_returns_no_transcript_on_exception(mocker: MockerFixture, transcript_module):
    yt_cls_mock = mocker.patch.object(transcript_module, "YouTubeTranscriptApi", autospec=True)
    yt_instance = yt_cls_mock.return_value
    yt_instance.fetch.side_effect = Exception("API error")

    result = transcript_module.fetch_transcript("bad_vid")

    assert result == "No transcript available"
    yt_instance.fetch.assert_called_once_with("bad_vid")


def test_fetch_transcript_returns_empty_string_on_empty_list(mocker: MockerFixture, transcript_module):
    yt_cls_mock = mocker.patch.object(transcript_module, "YouTubeTranscriptApi", autospec=True)
    yt_instance = yt_cls_mock.return_value
    yt_instance.fetch.return_value = []

    result = transcript_module.fetch_transcript("empty_vid")

    assert result == ""
    yt_instance.fetch.assert_called_once_with("empty_vid")


def test_fetch_transcript_falls_back_to_str_for_items_without_text(mocker: MockerFixture, transcript_module):
    yt_cls_mock = mocker.patch.object(transcript_module, "YouTubeTranscriptApi", autospec=True)
    yt_instance = yt_cls_mock.return_value

    class NoText:
        def __str__(self):
            return "NO_TEXT_OBJ"

    items = [
        {"foo": "bar"},  # dict without 'text' key
        NoText(),        # object without 'text' attribute but with __str__
    ]
    yt_instance.fetch.return_value = items

    result = transcript_module.fetch_transcript("weird_shapes")

    assert result == f"{str(items[0])} NO_TEXT_OBJ"
    yt_instance.fetch.assert_called_once_with("weird_shapes")