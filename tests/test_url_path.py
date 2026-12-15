import pytest
import requests

from easypost import EasyPostClient
from easypost.errors import InvalidParameterError
from easypost.requestor import RequestMethod, Requestor
from easypost.url_path import encode_path_segment


class RecordingAdapter(requests.adapters.BaseAdapter):
    """Records the prepared request instead of sending it, so tests see the URL that would go on the wire."""

    def __init__(self):
        super().__init__()
        self.requests = []

    def send(self, request, **kwargs):
        self.requests.append(f"{request.method} {request.url}")
        response = requests.Response()
        response.status_code = 200
        response._content = b'{"object": "Webhook", "id": "hook_123"}'
        response.request = request
        return response

    def close(self):
        pass


@pytest.fixture
def recorded():
    client = EasyPostClient("EZTK_dummy")
    adapter = RecordingAdapter()
    # Replace every adapter (the client mounts its own on the API host) so nothing can leave the machine.
    client._requests_session.adapters.clear()
    client._requests_session.mount("https://", adapter)
    client._requests_session.mount("http://", adapter)
    return client, adapter.requests


def test_encode_path_segment():
    assert encode_path_segment("shp_123") == "shp_123"
    assert encode_path_segment("../api_keys") == "..%2Fapi_keys"
    assert encode_path_segment("a?b#c\\d%2e") == "a%3Fb%23c%5Cd%252e"
    assert encode_path_segment(123456) == "123456"


@pytest.mark.parametrize("value", ["", ".", ".."])
def test_encode_path_segment_rejects_dot_segments(value):
    with pytest.raises(InvalidParameterError):
        encode_path_segment(value)


def test_ids_cannot_change_the_request_path(recorded):
    client, requests_made = recorded

    client.webhook.delete("../api_keys/ak_123")
    client.webhook.retrieve("wh_1?x=1#frag")
    client.claim.cancel("../api_keys/ak_123")
    client.api_keys.enable("../../beta/x")
    client.event.retrieve_payload("evt_1", "../../api_keys")

    assert requests_made == [
        "DELETE https://api.easypost.com/v2/webhooks/..%2Fapi_keys%2Fak_123",
        "GET https://api.easypost.com/v2/webhooks/wh_1%3Fx%3D1%23frag",
        "POST https://api.easypost.com/v2/claims/..%2Fapi_keys%2Fak_123/cancel",
        "POST https://api.easypost.com/v2/api_keys/..%2F..%2Fbeta%2Fx/enable",
        "GET https://api.easypost.com/v2/events/evt_1/payloads/..%2F..%2Fapi_keys",
    ]


def test_dot_segment_ids_are_rejected_before_any_request(recorded):
    client, requests_made = recorded

    with pytest.raises(InvalidParameterError):
        client.webhook.delete("..")

    assert requests_made == []


def test_beta_only_swaps_the_version_segment(recorded):
    client, requests_made = recorded

    Requestor(client).request(method=RequestMethod.GET, url="/rates/v2_thing", beta=True)
    Requestor(client).request(method=RequestMethod.GET, url="/rates/v2_thing")

    assert requests_made == [
        "GET https://api.easypost.com/beta/rates/v2_thing",
        "GET https://api.easypost.com/v2/rates/v2_thing",
    ]
