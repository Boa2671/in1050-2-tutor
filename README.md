# Tutor conversacional de repaso para estudiantes universitarios

Proyecto integrador de **Herramientas de Procesamiento para IA (IN1050)** · Universidad Iberoamericana León · Otoño 2026 · Equipo **VRAM Squad**.

> Un tutor conversacional en español que ayuda a estudiantes universitarios a repasar un tema cuando no tienen a un profesor o compañero disponible, especialmente en semanas de alta carga académica. Funciona con un modelo abierto de lenguaje pequeño, ejecutado en Google Colab.

---

## Equipo

| Integrante | Papel en el proyecto |
|---|---|
| Uriel Gutiérrez Mosqueira | Investigación: impacto ético y referencias |
| Sebastián Guerrero Ambriz | Estructura del repositorio, space y README |
| Angela de la Rosa Sevilla | Investigación: el problema y soluciones existentes |
| Alejandro Zapien Castrejón | Investigación: modelo, usuarios y requisitos |

Las fichas individuales de cada integrante se encuentran en la carpeta [`equipo/`](equipo).

---

## Problemática

Los estudiantes universitarios suelen tener dudas fuera del horario de clase y no siempre hay un profesor o compañero a quien preguntar, sobre todo en semanas de exámenes y entregas finales. Esto deja dudas sin resolver o lleva al alumno a buscar explicaciones dispersas e imprecisas en internet. 

Este proyecto propone una primera explicación estructurada y disponible en cualquier momento, orientada a guiar el estudio **sin sustituir la labor del docente**. El análisis completo se encuentra en [`docs/investigacion.md`](docs/investigacion.md).

---

## Caso de Uso

* **Usuario:** Estudiante universitario que quiere repasar un tema o resolver una duda académica.
* **Entrada al sistema:** El tema, pregunta o concepto específico, escrito en lenguaje natural.
* **Salida del sistema:** Una explicación breve en español, a nivel universitario, con la posibilidad de dar seguimiento a la conversación para pedir mayor detalle, simplificar la explicación o solicitar un ejemplo distinto.

---

## Modelo

| Campo | Valor |
|---|---|
| Identificador | [`meta-llama/Llama-3.2-1B-Instruct`](https://huggingface.co/meta-llama/Llama-3.2-1B-Instruct) |
| Tarea (pipeline tag) | `text-generation` (chat instruct) |
| Parámetros | ≈ 1.23 mil millones (1.23B) |
| Licencia | Llama 3.2 Community License |
| Limitación declarada | Las pruebas de los autores se realizaron principalmente en inglés y no cubrieron todos los escenarios posibles, por lo que el modelo puede producir en ocasiones respuestas inexactas, sesgadas o inapropiadas ante ciertas instrucciones. |

## La app

Prueba el tutor directamente en el Space: [in1050-2-tutor](https://huggingface.co/spaces/Boa2671/in1050-2-tutor)

![Captura de la app](docs/captura_app.png)

### Correrla en local

```bash
# 1. Clonar el repositorio
git clone <URL-DE-TU-REPO>
cd <carpeta-del-repo>

# 2. Crear y activar el entorno
python -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate

# 3. Instalar la receta del Space
pip install -r requirements.txt

# 4. Instalar lo que la receta no trae
pip install gradio spaces

# 5. Ejecutar
python app.py
```

---

## Cómo Funciona

```mermaid
flowchart TD
    A([Usuario ingresa su duda o tema]) --> B[Prompt de Sistema + Mensaje del Usuario]
    B --> C[Modelo Llama-3.2-1B-Instruct en Colab]
    C --> D[Respuesta del Tutor + Aviso de Verificación]
    D --> E{¿El usuario entiende el tema?}
    E -- No / Quiere profundizar --> F[Usuario pide más detalle o ejemplos]
    F --> B
    E -- Sí / Quiere evaluar --> G[Usuario activa Modo Quiz]
    G --> B
    E -- Sí / Finalizar --> H([Fin de la sesión])
```

