from app import gemini_client as gc
from app.main import app
from fastapi.testclient import TestClient

def test_demo_no_evidencia(monkeypatch):
    monkeypatch.setattr(gc, 'modo_demo', lambda: True)
    r=TestClient(app).post('/api/teachback',json={'curso':'Estadística','tema':'Media','explicacion':'Promedio'})
    assert r.status_code==200 and r.json()['es_demo'] is True

def test_mapa_parent_compatible(monkeypatch):
    monkeypatch.setattr(gc,'modo_demo',lambda:False)
    def generate(parts,schema):
        assert 'padre_id' in parts[0]
        return schema(nodos=[{'id':'a','concepto':'Datos','descripcion':'Fundamentos'}, {'id':'b','concepto':'Variables','descripcion':'Tipos','padre_id':'a'}],conexiones=[])
    monkeypatch.setattr(gc,'_generar_json',generate)
    m=gc.generar_mapa_conocimiento('Estadística','Datos y variables',[])
    assert m.nodos[0].padre_id is None and m.nodos[1].padre_id=='a'

def test_evaluacion_real_acotada(monkeypatch):
    monkeypatch.setattr(gc,'modo_demo',lambda:False)
    monkeypatch.setattr(gc,'_generar_json',lambda parts,schema:schema(respuesta_ia='Ok',pregunta='¿Ejemplo?',comprension=120,es_demo=True))
    r=gc.teachback_turno('Curso','Tema','',[],'Explicación')
    assert r.comprension==100 and r.es_demo is False
