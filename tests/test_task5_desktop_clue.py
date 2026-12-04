"""Regression for the desktop synchronous clue API."""
from unittest.mock import Mock
import pytest
from task5.api_client import ApiClientError
from task5.api_game_data_service import ApiGameDataService


def test_sync_desktop_clue_persists_only_confirmed_ids():
    service = ApiGameDataService("http://unused")
    service.client = Mock()
    service._progress["task4"] = {"80001": {"clue_ids": ["existing"], "quiz_attempts": 2}}
    service.client.post.return_value = {"collected": ["80001"]}
    assert service.collect_clue(80001, "80001", "Evidence") == {"collected": ["80001"]}
    service.client.post.assert_called_once_with("/clues/collect", {
        "ma_dia_diem": 80001, "ma_manh_moi": "80001", "tu_lieu_chon": "Evidence"})
    assert service._progress["task4"]["80001"] == {
        "clue_ids": ["80001", "existing"], "quiz_attempts": 2}
    service.client.post.side_effect = ApiClientError("failed")
    with pytest.raises(ApiClientError):
        service.collect_clue(80001, "other", "Other")
    assert service._progress["task4"]["80001"]["clue_ids"] == ["80001", "existing"]
