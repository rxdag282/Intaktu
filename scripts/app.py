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
                
                # --- CAPA DE VERIFICACIÓN TÉCNICA PURA ---
                try:
                    datos_extraidos = json.loads(respuesta_bruta)
                    
                    # 1. Comprobación de Estructura: ¿Están los 3 campos que pedimos?
                    campos_requeridos = ["nombre_empleado", "importe_neto", "empresa"]
                    for campo in campos_requeridos:
                        if campo not in datos_extraidos:
                            raise ValueError(f"Estructura inválida: Falta el campo '{campo}'")
                    
                    # 2. Comprobación de Tipo/Contenido: ¿La IA ha podido leer los datos o se ha rendido?
                    valores_invalidos = ["NO_ENCONTRADO", None, "null"]
                    
                    if (datos_extraidos["nombre_empleado"] in valores_invalidos or 
                        datos_extraidos["empresa"] in valores_invalidos or 
                        datos_extraidos["importe_neto"] in valores_invalidos):
                        
                        # Si cualquiera de los datos críticos no es válido, la lectura completa falla
                        st.error("❌ LECTURA INVÁLIDA: El documento no es una nómina legible o faltan datos críticos.")
                        st.json(datos_extraidos)
                        
                    else:
                        # Intento de conversión a float SOLO si es un número real para evitar el error anterior
                        try:
                            datos_extraidos["importe_neto"] = float(datos_extraidos["importe_neto"])
                            
                            # Si pasa todos los filtros, la lectura técnica es 100% VÁLIDA
                            st.success("🎯 LECTURA VÁLIDA: Datos extraídos y verificados técnicamente.")
                            st.json(datos_extraidos)
                            
                        except ValueError:
                            st.error("❌ LECTURA INVÁLIDA: El importe neto extraído no tiene un formato numérico válido.")
                            st.json(datos_extraidos)
                            
                except (json.JSONDecodeError, ValueError) as error_formato:
                    st.error("🚨 LECTURA INVÁLIDA: El modelo de IA no devolvió un formato JSON estructurado.")
                    # Guardamos el detalle técnico en un colapsable oculto, solo para ojos del programador
                    with st.expander("Ver logs técnicos del error"):
                        st.code(f"Error: {error_formato}")
                        st.text("Respuesta en bruto:")
                        st.code(respuesta_bruta)
                    
            except Exception as e:
                st.error(f"🚨 Error en la llamada a la API de Gemini: {e}")

elif archivo_subido is not None and not api_key_usuario:
    st.warning("⚠️ Por favor, introduce tu Gemini API Key para activar el análisis.")
