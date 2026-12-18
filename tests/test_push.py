import json

from crm_cleaner.push import push_contacts


class FakeSender:
    def __init__(self, statuses):
        self.statuses = list(statuses)
        self.calls = []

    def __call__(self, url, payload, headers, timeout):
        self.calls.append((url, json.loads(payload), headers))
        return self.statuses.pop(0)


ROWS = [{"email": f"c{i}@example.com"} for i in range(5)]


def test_batches_and_auth_header():
    sender = FakeSender([200, 200, 201])
    result = push_contacts(ROWS, "https://api.example.com/contacts", token="t0k", batch_size=2, sender=sender)
    assert result.sent == 5 and result.batches == 3 and not result.failed_batches
    assert [len(c[1]) for c in sender.calls] == [2, 2, 1]
    assert sender.calls[0][2]["Authorization"] == "Bearer t0k"


def test_retries_on_429_then_succeeds():
    sleeps = []
    sender = FakeSender([429, 503, 200])
    result = push_contacts(ROWS[:1], "https://x", sender=sender, sleep=sleeps.append)
    assert result.sent == 1
    assert sleeps == [1, 2]


def test_does_not_retry_client_errors():
    sender = FakeSender([400])
    result = push_contacts(ROWS[:1], "https://x", sender=sender, sleep=lambda s: None)
    assert result.failed_batches == [1] and len(sender.calls) == 1


def test_gives_up_after_max_retries():
    sender = FakeSender([500] * 4)
    result = push_contacts(ROWS[:1], "https://x", max_retries=3, sender=sender, sleep=lambda s: None)
    assert result.failed_batches == [1] and len(sender.calls) == 4


def test_dry_run_sends_nothing():
    sender = FakeSender([])
    result = push_contacts(ROWS, "https://x", dry_run=True, sender=sender)
    assert result.sent == 5 and not sender.calls
