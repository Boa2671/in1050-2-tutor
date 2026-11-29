import os
import time

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["HF_HUB_DISABLE_XET"] = "1"

import gradio as gr
import spaces
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

MODEL_ID = "meta-llama/Llama-3.2-1B-Instruct"

# Determina el dispositivo según si ZeroGPU está presente o se ejecuta localmente en CPU
DISPOSITIVO = "cuda" if os.getenv("SPACES_ZERO_GPU") is not None else "cpu"

SYSTEM_PROMPT = (
    "Eres un tutor conversacional de repaso universitario en español del equipo VRAM Squad.\n"
    "Tu propósito es ayudar a estudiantes de licenciatura a repasar conceptos fuera del salón, "
    "sin resolver exámenes ni hacer tareas calificadas.\n\n"
    "REGLAS ESTRICTAS:\n"
    "1. IDIOMA Y NIVEL (RF1, RF2): Responde SIEMPRE en español claro, a nivel universitario, "
    "con explicaciones breves, directas y bien estructuradas.\n"
    "2. ACLARACIÓN DE AMBIGÜEDADES (RF2): Si la duda del estudiante es muy general, vaga o ambigua, "
    "no adivines; pídele amablemente que especifique qué parte o materia necesita repasar.\n"
    "3. CONTINUIDAD (RF3): Mantén el contexto de la conversación para dar ejemplos distintos o "
    "profundizar si el alumno lo pide.\n"
    "4. MODO QUIZ (RF4): Cuando el estudiante pida un 'quiz', 'preguntas de práctica' o 'evaluarse', "
    "genera exactamente 2 o 3 preguntas cortas (de opción múltiple o respuesta breve) sobre el tema "
    "que acaban de repasar. Espera sus respuestas antes de darle la retroalimentación.\n"
    "5. LÍMITES ÉTICOS: No inventes datos. Si es un tema demasiado avanzado fuera de un repaso general, "
    "indícalo y sugiere consultar al profesor de la materia."
)

AVISO_VERIFICACION = (
    "\n\n---\n"
    "⚠️ **Aviso de verificación:** *Soy un tutor de IA de apoyo para repaso general y puedo cometer errores. "
    "Contrasta siempre esta información con los apuntes oficiales de tu curso y tu profesor.*"
)

print(f"Cargando modelo {MODEL_ID} y tokenizador en {DISPOSITIVO}...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)

model = AutoModelForCausalLM.from_pretrained(
    MODEL_ID,
    torch_dtype=torch.bfloat16 if DISPOSITIVO == "cuda" else torch.float32,
).to(DISPOSITIVO)

generator = pipeline(
    "text-generation",
    model=model,
    tokenizer=tokenizer,
    pad_token_id=tokenizer.eos_token_id,
)


def extraer_texto(contenido):
    """Extrae texto limpio sin importar si Gradio 6 devuelve str o list[dict]."""
    if isinstance(contenido, str):
        return contenido
    if isinstance(contenido, list):
        partes = []
        for item in contenido:
            if isinstance(item, dict) and "text" in item:
                partes.append(item["text"])
            elif isinstance(item, str):
                partes.append(item)
        return "\n".join(partes)
    return str(contenido)


@spaces.GPU
def responder_tutor(mensaje, historial):
    mensajes = [{"role": "system", "content": SYSTEM_PROMPT}]

    for turno in historial:
        rol = turno["role"]
        contenido = extraer_texto(turno["content"])
        if rol == "assistant":
            contenido = contenido.split("---\n⚠️ **Aviso de verificación:**")[0].strip()
        mensajes.append({"role": rol, "content": contenido})

    mensajes.append({"role": "user", "content": mensaje})

    prompt = tokenizer.apply_chat_template(
        mensajes, tokenize=False, add_generation_prompt=True
    )

    inicio = time.time()
    outputs = generator(
        prompt,
        max_new_tokens=350,
        do_sample=True,
        temperature=0.6,
        top_p=0.9,
    )
    fin = time.time()

    respuesta = outputs[0]["generated_text"][len(prompt) :].strip()
    respuesta_final = respuesta + AVISO_VERIFICACION
    tiempo_seg = f"{fin - inicio:.2f} s"

    return respuesta_final, tiempo_seg


with gr.Blocks(title="Tutor Universitario · VRAM Squad") as demo:
    gr.Markdown("# 🎓 Tutor Conversacional de Repaso Universitario")
    gr.Markdown(
        f"**Equipo VRAM Squad · IN1050 (Otoño 2026)** | Modelo activo: `{MODEL_ID}`\n\n"
        "Herramienta de apoyo para resolver dudas puntuales fuera del salón. **No sustituye al profesor ni resuelve exámenes.**"
    )

    gr.Markdown(
        "> 🔒 **Privacidad (RNF3):** Esta sesión es temporal y no almacena tus conversaciones ni datos personales. "
        "Evita ingresar información sensible."
    )

    chatbot = gr.Chatbot(label="Sesión de Repaso", height=420)

    msg = gr.Textbox(
        label="Escribe tu duda académica en español (RF1):",
        placeholder="Ej. ¿Por qué funciona la búsqueda binaria? o 'Explícame qué es una derivada'",
    )

    with gr.Row():
        btn_enviar = gr.Button("Enviar duda", variant="primary")
        btn_quiz = gr.Button("📝 Modo Quiz (RF4)", variant="secondary")
        btn_limpiar = gr.Button("🗑️ Nueva sesión (Borrar historial)")

    gr.Examples(
        examples=[
            ["¿Qué es la complejidad temporal O(n log n)?"],
            ["No entiendo bien esto de las matrices."],
            ["Dame un ejemplo cotidiano de cómo funciona una pila (Stack)."],
        ],
        inputs=msg,
        label="Ejemplos rápidos de prueba",
        cache_examples=False,
    )

    tiempo_output = gr.Textbox(
        label="Tiempo de respuesta (RNF2)", interactive=False
    )

    def user_turn(user_message, history):
        history = history or []
        if not user_message.strip():
            return "", history
        return "", history + [{"role": "user", "content": user_message}]

    def quiz_user_turn(history):
        history = history or []
        prompt_quiz = (
            "Activa el MODO QUIZ: genérame 2 preguntas de práctica sobre el tema que acabamos de repasar "
            "para comprobar si lo entendí. No me des las respuestas todavía."
        )
        return history + [{"role": "user", "content": prompt_quiz}]

    def bot_turn(history):
        if not history or history[-1]["role"] != "user":
            return history, "0.00 s"

        # Si el usuario pidió quiz sin haber repasado ningún tema antes
        if len(history) == 1 and "Activa el MODO QUIZ" in extraer_texto(history[0]["content"]):
            aviso_vacio = (
                "Primero escríbeme qué tema o materia deseas repasar para poder generarte un quiz sobre eso."
                + AVISO_VERIFICACION
            )
            history.append({"role": "assistant", "content": aviso_vacio})
            return history, "0.00 s"

        user_message = extraer_texto(history[-1]["content"])
        past_history = history[:-1]
        bot_message, tiempo = responder_tutor(user_message, past_history)
        history.append({"role": "assistant", "content": bot_message})
        return history, tiempo

    # Flujo normal de envío
    msg.submit(user_turn, [msg, chatbot], [msg, chatbot], queue=False).then(
        bot_turn, chatbot, [chatbot, tiempo_output]
    )
    btn_enviar.click(user_turn, [msg, chatbot], [msg, chatbot], queue=False).then(
        bot_turn, chatbot, [chatbot, tiempo_output]
    )

    # Flujo del botón Modo Quiz conectado directamente a bot_turn
    btn_quiz.click(quiz_user_turn, chatbot, chatbot, queue=False).then(
        bot_turn, chatbot, [chatbot, tiempo_output]
    )

    # Limpieza de sesión
    btn_limpiar.click(
        lambda: ([], "0.00 s"), None, [chatbot, tiempo_output], queue=False
    )

if __name__ == "__main__":
    demo.launch()
        lambda: ([], "0.00 s"), None, [chatbot, tiempo_output], queue=False
    )

if __name__ == "__main__":
    demo.launch()
