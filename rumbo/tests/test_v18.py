import pytest
from app import gemini_client as gc, local_ai as la


def setup_remote(monkeypatch, source='upstream_provider_shared_pool', fallback=True):
    monkeypatch.setattr(la, 'OPENROUTER_KEY', 'test-only')
    monkeypatch.setattr(la, 'OPENROUTER_URL', 'https://openrouter.ai/api/v1')
    monkeypatch.setattr(la, '_ollama_disponible', lambda: False)
    monkeypatch.setenv('OPENROUTER_FREE_FALLBACK', 'openrouter/free' if fallback else '')
    calls = []
    def remote(contents, schema, modelo=None):
        calls.append(modelo)
        if modelo: return 'respuesta alternativa'
        raise la.SinIALocal('límite remoto', 429, alcance=source)
    monkeypatch.setattr(la, '_generar_openrouter', remote)
    return calls


def test_respaldo_gratuito(monkeypatch):
    calls = setup_remote(monkeypatch)
    assert la.generar(['texto']) == 'respuesta alternativa'
    assert calls == [None, 'openrouter/free']


def test_limite_general(monkeypatch):
    calls = setup_remote(monkeypatch, 'openrouter_free_tier_per_minute')
    with pytest.raises(la.SinIALocal) as e: la.generar(['texto'])
    assert e.value.http == 429 and calls == [None]


def test_respaldo_optativo(monkeypatch):
    calls = setup_remote(monkeypatch, fallback=False)
    with pytest.raises(la.SinIALocal): la.generar(['texto'])
    assert calls == [None]
    monkeypatch.setenv('OPENROUTER_FREE_FALLBACK', 'openrouter/auto')
    assert not la.modelo_respaldo()


def test_conserva_diagnostico(monkeypatch):
    monkeypatch.setattr(gc, 'IA_LOCAL', 'auto')
    monkeypatch.setattr(gc, 'modo_sin_gemini', lambda: False)
    monkeypatch.setattr(gc, '_a_gemini', lambda c: c)
    monkeypatch.setattr(la, 'disponible', lambda: True)
    def fail(*a): raise gc.ErrorGemini('cuota Gemini', 429)
    def other(*a): raise la.SinIALocal('cuota OpenRouter', 429)
    monkeypatch.setattr(gc, '_llamar_gemini', fail)
    monkeypatch.setattr(la, 'generar', other)
    with pytest.raises(gc.ErrorGemini) as e: gc._llamar(['texto'])
    assert e.value.http == 429 and 'cuota Gemini' in str(e.value) and 'cuota OpenRouter' in str(e.value)


def test_reintento_breve(monkeypatch):
    setup_remote(monkeypatch)
    calls = []
    def remote(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1: raise la.SinIALocal('limite', 429, espera=2)
        return 'ok'
    monkeypatch.setattr(la, '_generar_openrouter', remote)
    delays = []
    monkeypatch.setattr(la.time, 'sleep', delays.append)
    assert la.generar(['texto']) == 'ok' and delays == [2] and len(calls) == 2
