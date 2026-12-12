from app.models import Silabo


def test_evaluation_weeks_roundtrip():
    s = Silabo.model_validate({'curso':'Estadística','evaluaciones':[{'nombre':'PC1','semana':4,'semana_desde':1},{'nombre':'PC2','temas':['Probabilidad']}]})
    d = s.model_dump()['evaluaciones']
    assert d[0]['semana'] == 4 and d[0]['semana_desde'] == 1
    assert d[1]['semana'] is None and d[1]['temas'] == ['Probabilidad']
