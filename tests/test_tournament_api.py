from unittest.mock import MagicMock, patch

import pytest

from model_orchestrator.entities import ModelInfo
from model_orchestrator.infrastructure.tournament import TournamentApi


def response(status, body):
    r = MagicMock(status_code=status, text=str(body))
    r.json.return_value = body
    return r


PROJECTS = [{"id": 16243, "name": "fast-vol-t", "userId": 7}]


def test_failed_user_mapping_is_retried_on_next_call():
    api = TournamentApi("https://api")
    with patch("requests.get", return_value=response(500, "Connection refused")), \
            patch("requests.post", return_value=response(200, PROJECTS)):
        with pytest.raises(Exception):
            api.loads(["16243"])

    with patch("requests.get", return_value=response(200, {"7": "fuzzy-katlun"})) as get, \
            patch("requests.post", return_value=response(200, PROJECTS)):
        assert api.loads(["16243"]) == {"16243": ModelInfo(name="fast-vol-t", cruncher_name="fuzzy-katlun")}
        get.assert_called_once()


def test_unknown_user_leaves_the_model_out():
    api = TournamentApi("https://api")
    with patch("requests.get", return_value=response(200, {})), \
            patch("requests.post", return_value=response(200, PROJECTS)):
        assert api.loads(["16243"]) == {}
