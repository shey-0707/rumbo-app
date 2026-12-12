from typing import Optional
from pydantic import BaseModel, Field


class Evaluacion(BaseModel):
    nombre: str = Field(description="Nombre de la evaluación, p. ej. 'Parcial', 'Examen final', 'PC1'")
    fecha: Optional[str] = Field(
        default=None,
        description="Fecha en formato YYYY-MM-DD. Null si el silabo no la indica con claridad.",
    )
    peso_pct: Optional[float] = Field(default=None, description="Peso porcentual en la nota final")
    modalidad: str = Field(default="escrito", description="oral | escrito | trabajo | no indicada")
    temas: list[str] = Field(default_factory=list, description="Temas que evalúa")
    semana: Optional[int] = Field(default=None, ge=1, description="Semana de la evaluación si el sílabo la indica")
    semana_desde: Optional[int] = Field(default=None, ge=1, description="Semana inicial del contenido evaluado si se indica explícitamente")


class TemaSemana(BaseModel):
    semana: int
    tema: str


class Silabo(BaseModel):
    curso: str
    evaluaciones: list[Evaluacion] = Field(default_factory=list)
    temario_semanal: list[TemaSemana] = Field(default_factory=list)
    nota_aprobatoria: Optional[float] = Field(default=None, description="Nota mínima aprobatoria si el silabo la indica")
    confianza: str = Field(default="media", description="alta | media | baja")
    campos_dudosos: list[str] = Field(
        default_factory=list,
        description="Campos que la IA no pudo leer con certeza y que el usuario debe revisar",
    )


class CursoIn(BaseModel):
    """Lo que el usuario confirma/corrige tras la extracción."""
    silabo: Silabo
    horas_por_dia: float = 2.0
    hoy: Optional[str] = Field(
        default=None,
        description="Fecha local del usuario (YYYY-MM-DD). Evita desfases de zona horaria en el servidor.",
    )
    dificultad: dict[str, int] = Field(
        default_factory=dict,
        description="Dificultad percibida por tema (1 fácil – 3 difícil). Opcional.",
    )
