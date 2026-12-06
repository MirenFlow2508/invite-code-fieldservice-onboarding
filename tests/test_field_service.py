import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from field_service import OnboardingRequest, onboard


class Client:
    def __init__(self):
        self.calls = []

    def post(self, path, body):
        self.calls.append((path, body))
        return {"id": "user-7"} if path.endswith("user/create") else {"id": "session-7"}


def test_wrong_invite_code_never_creates_external_identity():
    os.environ["FIELD_SERVICE_INVITE_CODE"] = "crew-42"
    client = Client()
    result = onboard(OnboardingRequest("guess", "a@b.test", "secret", "A", "t-7"), client)
    assert result == {"accepted": False, "reason": "invite_code_required"}
    assert client.calls == []
