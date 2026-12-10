from app.limite import LimiteRichieste


def test_limite_per_indirizzo_e_finestra() -> None:
    lim = LimiteRichieste(3, 60.0)
    assert [lim.consenti("a", t) for t in (0.0, 1.0, 2.0)] == [True, True, True]
    assert lim.consenti("a", 3.0) is False  # quarta nel minuto
    assert lim.consenti("b", 3.0) is True  # un altro indirizzo non è toccato
    assert lim.consenti("a", 61.0) is True  # passata la finestra si riparte


def test_senza_massimo_non_limita() -> None:
    lim = LimiteRichieste(0)
    assert all(lim.consenti("a", float(t)) for t in range(1000))


class _Richiesta:
    def __init__(self, intestazioni: dict[str, str], host: str = "10.0.0.9") -> None:
        self.headers = intestazioni
        self.client = type("C", (), {"host": host})()


def test_indirizzo_vero_non_quello_scritto_dal_visitatore() -> None:
    from app.limite import ip_cliente

    # il proxy scrive l'indirizzo vero in «cf-connecting-ip»: vale quello, non «x-forwarded-for»
    r = _Richiesta({"cf-connecting-ip": "203.0.113.7", "x-forwarded-for": "1.2.3.4, 203.0.113.7"})
    assert ip_cliente(r) == "203.0.113.7"
    assert ip_cliente(_Richiesta({"true-client-ip": " 203.0.113.8 "})) == "203.0.113.8"
    # senza proxy (in locale) si usa l'indirizzo del collegamento
    assert ip_cliente(_Richiesta({})) == "10.0.0.9"


def test_il_limite_non_si_aggira_cambiando_x_forwarded_for(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from fastapi.testclient import TestClient

    from app import main

    monkeypatch.setattr(main, "_limite", LimiteRichieste(3, 60.0))
    client = TestClient(main.app)
    codici = [
        client.post(
            "/api/basi/nessuna/anteprima",
            json={},
            headers={"cf-connecting-ip": "203.0.113.50", "x-forwarded-for": f"9.9.9.{k}"},
        ).status_code
        for k in range(5)
    ]
    assert codici == [404, 404, 404, 429, 429]
