"""Planificador determinista: convierte un silabo en un plan diario de estudio.

No usa IA a propósito: así el plan es predecible, depurable y barato.
Gemini se encarga de *entender* el documento; este módulo decide *cuándo* estudiar.
"""
from datetime import date, datetime, timedelta
from typing import Optional

from .models import Evaluacion, Silabo

DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MIN_ESTUDIO = {1: 25, 2: 45, 3: 60}  # minutos por tema según dificultad percibida
MIN_REPASO = 15
MIN_SIMULACRO = 90
OFFSETS_REPASO = (1, 3, 7)  # repaso espaciado: a 1, 3 y 7 días de estudiar un tema


def parse_fecha(valor: Optional[str]) -> Optional[date]:
    try:
        return datetime.strptime(valor or "", "%Y-%m-%d").date()
    except ValueError:
        return None


def _temas_de(e: Evaluacion, temas_curso: list[str]) -> list[str]:
    propios = [t.strip() for t in e.temas if t.strip()]
    if not propios or any("todo" in t.lower() for t in propios):
        return temas_curso or ["Repaso general del curso"]
    return propios


def generar_plan(
    silabo: Silabo,
    hoy: date,
    horas_por_dia: float = 2.0,
    dificultad: Optional[dict[str, int]] = None,
) -> dict:
    dificultad = dificultad or {}
    temas_curso = [t.tema.strip() for t in sorted(silabo.temario_semanal, key=lambda x: x.semana) if t.tema.strip()]
    avisos: list[str] = []
    evals: list[tuple[date, Evaluacion]] = []

    for e in silabo.evaluaciones:
        f = parse_fecha(e.fecha)
        if f is None:
            avisos.append(f"«{e.nombre}» no tiene una fecha válida, así que no entró en el plan.")
        elif f < hoy:
            continue  # evaluación pasada
        else:
            evals.append((f, e))
    evals.sort(key=lambda x: x[0])

    def dif(tema: str) -> int:
        return min(3, max(1, int(dificultad.get(tema, 2))))

    dias: dict[date, list[dict]] = {}

    def add(d: date, item: dict) -> None:
        dias.setdefault(d, []).append(item)

    inicio = hoy
    for f, e in evals:
        temas = _temas_de(e, temas_curso)
        ventana = (f - inicio).days  # días disponibles: inicio .. f-1
        if ventana <= 0:
            avisos.append(f"«{e.nombre}» es hoy o se solapa con la evaluación anterior: sin tiempo de preparación.")
            inicio = max(inicio, f + timedelta(days=1))
            continue

        dias_estudio = ventana - 1  # el último día antes del examen es el simulacro
        if dias_estudio <= 0:
            avisos.append(f"Solo queda 1 día para «{e.nombre}»: se programó únicamente el simulacro.")
        else:
            primera_vuelta = dias_estudio if dias_estudio <= 3 else max(2, round(dias_estudio * 0.6))
            total = sum(dif(t) for t in temas)
            acum = 0
            for t in temas:
                idx = min(int(acum / total * primera_vuelta), primera_vuelta - 1)
                acum += dif(t)
                add(inicio + timedelta(days=idx),
                    {"tipo": "estudio", "tema": t, "minutos": MIN_ESTUDIO[dif(t)], "evaluacion": e.nombre})
                for off in OFFSETS_REPASO:
                    if idx + off <= dias_estudio - 1:  # estrictamente antes del simulacro
                        add(inicio + timedelta(days=idx + off),
                            {"tipo": "repaso", "tema": t, "minutos": MIN_REPASO, "evaluacion": e.nombre})

        add(f - timedelta(days=1),
            {"tipo": "simulacro", "tema": f"Simulacro de {e.nombre}", "minutos": MIN_SIMULACRO,
             "evaluacion": e.nombre, "temas": temas, "modalidad": e.modalidad})
        inicio = f + timedelta(days=1)

    limite = horas_por_dia * 60
    orden = {"estudio": 0, "repaso": 1, "simulacro": 2}
    plan = []
    for d in sorted(dias):
        items = sorted(dias[d], key=lambda i: orden[i["tipo"]])
        total_min = sum(i["minutos"] for i in items)
        plan.append({
            "fecha": d.isoformat(),
            "etiqueta": f"{DIAS[d.weekday()]} {d.day} {MESES[d.month - 1]}",
            "items": items,
            "minutos_total": total_min,
            "sobrecarga": total_min > limite,
        })

    if any(p["sobrecarga"] for p in plan):
        avisos.append("Algunos días superan tus horas disponibles: sube las horas por día o empieza antes.")

    return {
        "curso": silabo.curso,
        "evaluaciones": [
            {"nombre": e.nombre, "fecha": f.isoformat(), "dias_restantes": (f - hoy).days, "peso_pct": e.peso_pct, "modalidad": e.modalidad}
            for f, e in evals
        ],
        "plan": plan,
        "avisos": avisos,
    }
