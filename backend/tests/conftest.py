import os

os.environ.setdefault("TWITCH_READER", "0")  # i test non aprono connessioni verso Twitch
os.environ.setdefault("DEV_TOOLS", "1")
os.environ.setdefault(
    "RATE_LIMIT_PER_MIN", "0"
)  # i test fanno centinaia di richieste dallo stesso indirizzo


import pytest  # noqa: E402


@pytest.fixture
def energia_vecchia(monkeypatch: pytest.MonkeyPatch) -> None:
    """Per i test che verificano altre regole (ponte, forme, tecniche…) con conti esatti di
    energia scritti quando al turno N si avevano N energia: la regola della milestone 61
    (N+1) ha il suo test in test_duello_motore."""
    from app.duello import motore

    monkeypatch.setattr(motore, "ENERGIA_IN_PIU", 0)
