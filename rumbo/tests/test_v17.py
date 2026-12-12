import json
from fastapi.testclient import TestClient
from app import gemini_client as gc
from app.main import app


def test_preguntas_vacias():
    a = gc.ApunteTema(tema='Mediana', resumen='Valor central', puntos=['', 'Ordenar', 'Ordenar'], preguntas_clave=[' ', '-'])
    assert a.puntos == ['Ordenar']
    assert len(a.preguntas_clave) == 2
    assert all('Mediana' in q for q in a.preguntas_clave)


def test_mejorar_sin_archivos(monkeypatch):
    c = TestClient(app)
    assert c.post('/api/apuntes', data={'previos':'[]'}).status_code == 400
    assert c.post('/api/apuntes', data={'previos':'{"tema":"Mediana"}'}).status_code == 400
    a = gc.ApunteTema(tema='Mediana', semana=2, resumen='Valor central', puntos=['Ordenar'])
    def fake(files, temas, previos):
        assert files == [] and temas == ['Semana 2: Mediana']
        assert json.loads(previos)[0]['tema'] == 'Mediana'
        return gc.Apuntes(apuntes=[a.model_copy(update={'ejemplo':'1, 3, 5: mediana = 3'})])
    monkeypatch.setattr(gc,'generar_apuntes',fake)
    r = c.post('/api/apuntes',data={'previos':json.dumps([a.model_dump()]), 'temas':'Semana 2: Mediana'})
    assert r.status_code == 200 and r.json()['apuntes'][0]['ejemplo']


def test_limite_por_solicitud():
    c = TestClient(app)
    pdf = ('archivo.pdf', b'demo', 'application/pdf')
    assert c.post('/api/apuntes',files=[('archivos',pdf)]*7).status_code == 400
