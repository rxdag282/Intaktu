import streamlit as st
import json
from google import genai
from google.genai import types
import PIL.Image

# 1. Configuración de la interfaz
st.title("📄 Extractor de Nóminas con Gemini IA")
st.write("Sube una imagen (PNG/JPG) de una nómina y la IA de Google la analizará en vivo gratis.")

# Componente para introducir la API Key de Google de forma segura
api_key_usuario = st.text_input("Introduce tu Gemini API Key (de AI Studio):", type="password")

# Componente para subir el archivo
archivo_subido = st.file_uploader("Elige una foto de la nómina", type=["png", "jpg", "jpeg"])

# El Prompt estricto para forzar el formato estructurado JSON
PROMPT_SISTEMA = """
Eres un sistema experto e inflexible en extracción de datos financieros de nóminas españolas.
Tu tarea es analizar minuciosamente la imagen provista y extraer:
1. nombre_empleado (Busca palabras como 'Empleado', 'Trabajador', 'Titular' o el texto que esté justo encima del DNI)
2. importe_neto (Busca términos como 'Líquido a percibir', 'Neto', 'Transferencia' o 'Total a cobrar'. DEBE SER UN NÚMERO FLOTANTE o ENTERO)
3. empresa (Busca en la cabecera, cerca del CIF, términos como 'Empresa', 'Razón Social' o logos)

REGLAS CRÍTICAS DE CALIDAD:
- Está terminantemente PROHIBIDO devolver null si el dato existe pero está en un formato confuso. Haz tu mejor esfuerzo probabilístico para deducirlo.
- Si un campo es ABSOLUTAMENTE ilegible o no aparece en toda la imagen, pon "NO_ENCONTRADO" en lugar de null. Esto nos permitirá activar protocolos de revisión humana.

Debes responder ÚNICAMENTE con un objeto JSON válido, sin bloques de código Markdown ni texto introductorio.

Formato de salida requerido:
{
  "nombre_empleado": string,
  "importe_neto": float,
  "empresa": string
}
"""

# 2. Flujo de ejecución real con Gemini
if archivo_subido is not None and api_key_usuario:
    
    # Abrimos la imagen usando PIL (lo que le gusta a la librería de Google)
    imagen = PIL.Image.open(archivo_subido)
    st.image(imagen, caption="Nómina cargada", use_container_width=True)
    
    if st.button("Analizar Nómina con Gemini"):
        with st.spinner("Conectando con Google Gemini y procesando imagen..."):
            try:
                # Inicializamos el cliente real de Gemini con la clave del usuario
                client = genai.Client(api_key=api_key_usuario)
                
                # LLAMADA MULTIMODAL REAL A GEMINI
                response = client.models.generate_content(
                    model='gemini-2.5-flash', # El modelo rápido, potente y gratuito para dev de Google
                    contents=[imagen, PROMPT_SISTEMA]
                )
                
                respuesta_bruta = response.text.strip()

                # --- LIMPIADOR DE MARKDOWN (El toque profesional) ---
                # Si Gemini envuelve el JSON en ```json ... ```, se lo quitamos
                if respuesta_bruta.startswith("```json"):
                    respuesta_bruta = respuesta_bruta.replace("```json", "", 1).replace("```", "", 1).strip()
                elif respuesta_bruta.startswith("```"):
                    respuesta_bruta = respuesta_bruta.replace("```", "", 1).replace("```", "", 1).strip()
                
                # --- CAPA DE VERIFICACIÓN Y CONTROL DE ERRORES (Tus escudos) ---
                try:
                    datos_extraidos = json.loads(respuesta_bruta)
                    
                    # Validación de llaves requeridas
                    campos_requeridos = ["nombre_empleado", "importe_neto", "empresa"]
                    for campo in campos_requeridos:
                        if campo not in datos_extraidos:
                            raise ValueError(f"El modelo olvidó el campo: {campo}")
                    
                    # Forzar conversión a float por seguridad
                    if datos_extraidos["importe_neto"] is not None:
                        datos_extraidos["importe_neto"] = float(datos_extraidos["importe_neto"])
                    
                    # Éxito absoluto: Mostramos los datos reales en la web
                    st.success("🎉 ¡Extracción completada y validada por el código!")
                    st.json(datos_extraidos)
                    
                    # Regla de negocio en base al dato real obtenido de la API
                    if datos_extraidos["importe_neto"] and datos_extraidos["importe_neto"] > 1000:
                        st.info("📊 Regla de Negocio: Inquilino solvente (>1000€ neto).")
                    else:
                        st.error("📊 Regla de Negocio: Alerta. Nivel de ingresos por debajo del óptimo.")
                        
                except (json.JSONDecodeError, ValueError) as error_formato:
                    st.error("🚨 Error: Gemini devolvió los datos pero rompieron los filtros de validación.")
                    st.info(f"Detalle técnico: {error_formato}")
                    st.text("Respuesta en bruto del modelo:")
                    st.code(respuesta_bruta)
                    
            except Exception as e:
                st.error(f"🚨 Error en la llamada a la API de Gemini: {e}")

elif archivo_subido is not None and not api_key_usuario:
    st.warning("⚠️ Por favor, introduce tu Gemini API Key para activar el análisis.")