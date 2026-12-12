import json
import pytest
from fastapi.testclient import TestClient
from app import gemini_client as gc
from app.main import app

PDF = ('trabajo.pdf', b'contenido', 'application/pdf')
RUB = ('rubrica.pdf', b'criterios', 'application/pdf')
AUDIO = ('exposicion.webm', b'audio', 'audio/webm')


def test_sustentacion_turno_con_audio_y_rubrica(monkeypatch):
    monkeypatch.setattr(gc, 'modo_demo', lambda: False)
    seen = []
    def fake(contents, schema):
        seen.extend(contents)
        return schema(respuesta_comprendida=True, resumen_respuesta='Explicó el muestreo', feedback='Justifica el tamaño de muestra.', pregunta='¿Por qué ese tamaño?')
    monkeypatch.setattr(gc, '_generar_json', fake)
    r = TestClient(app).post('/api/sustentacion', files=[('trabajo', PDF), ('rubricas', RUB), ('audio', AUDIO)], data={'parte':'Objetivo 6','historial':json.dumps([{'pregunta':'¿Qué método?','respuesta':'Muestreo','feedback':'Bien'}])})
    assert r.status_code == 200, r.text
    assert r.json()['pregunta'] == '¿Por qué ese tamaño?'
    assert (b'contenido','application/pdf') in seen and (b'criterios','application/pdf') in seen and (b'audio','audio/webm') in seen
    assert 'Objetivo 6' in seen[-1] and '¿Qué método?' in seen[-1]


def test_sustentacion_texto_y_validacion(monkeypatch):
    monkeypatch.setattr(gc,'modo_demo',lambda:False)
    monkeypatch.setattr(gc,'_generar_json',lambda contents,schema:schema(respuesta_comprendida=False,feedback='Aclarar',pregunta='¿Qué significa?'))
    c = TestClient(app)
    assert c.post('/api/sustentacion', files=[('trabajo',PDF)], data={'parte':'Resultados','respuesta':'Mi explicación'}).status_code == 200
    assert c.post('/api/sustentacion', files=[('trabajo',PDF)], data={'parte':'Resultados'}).status_code == 400
    assert c.post('/api/sustentacion', files=[('trabajo',PDF)], data={'parte':'Resultados','respuesta':'Texto','historial':'[{"role":"system"}]'}).status_code == 400
    assert c.post('/api/sustentacion', files=[('trabajo',PDF),('audio',PDF)], data={'parte':'Resultados'}).status_code == 415


def test_no_feedback_inventado_en_demo(monkeypatch):
    monkeypatch.setattr(gc,'modo_demo',lambda:True)
    r=TestClient(app).post('/api/sustentacion', files=[('trabajo',PDF)], data={'parte':'Resultados','respuesta':'Texto'})
    assert r.status_code==503
