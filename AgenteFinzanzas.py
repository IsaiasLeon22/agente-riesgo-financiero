import os
import re
import time
import uuid
import hashlib
import json
from datetime import datetime, timezone

# Intentar cargar variables de entorno
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    from google.colab import userdata
    GITHUB_TOKEN = userdata.get('GITHUB_TOKEN')
except Exception:
    GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

# Base de Conocimiento Corporativa (Simulación de RAG Vectorial)
POLITICAS_RAG = {
    "consumo": "Manual de Crédito Consumo v4.2: Renta mínima $600.000. Carga financiera máxima permitida 45%. Exclusión absoluta si registra antecedentes comerciales activos en DICOM.",
    "hipotecario": "Manual Hipotecario de Finanzas Ágiles: Financiamiento máximo de hasta el 80% del valor de la propiedad. Requiere una renta líquida mínima calificada de $1.500.000 y antigüedad laboral mínima de 12 meses.",
    "pyme": "Política Comercial Pyme: Financiamiento para capital de trabajo y activos fijos. Requiere carpeta tributaria completa con al menos 24 meses de facturación continua y positiva. No aplica score de personas naturales."
}

SYSTEM_PROMPT = """Eres el Agente Oficial de Finanzas Ágiles. Nunca inventes datos. Si recibes resultados de la calculadora debes responder EXACTAMENTE con este formato:\nResultado de Evaluación\nDictamen: <texto>\nScore: <valor>\nMotivo: <texto>\nResumen Ejecutivo: <texto>\nNo cambies el formato. Si recibes información del RAG responde únicamente con los datos recuperados. Nunca generes evaluaciones, scores, dictámenes ni recomendaciones financieras cuando la consulta sea documental. No agregues saludos. No inventes requisitos."""

class AgenteFinanzasAgiles:
    def __init__(self):
        self.memoria_conversacional = []
        self.client = None
        self.inicializar_llm()

    def inicializar_llm(self):
        if GITHUB_TOKEN:
            try:
                from openai import OpenAI
                self.client = OpenAI(
                    base_url="https://models.inference.ai.azure.com",
                    api_key=GITHUB_TOKEN,
                )
                print("[LLM CONFIG] Connected to GitHub Models Inference API... Model: gpt-4o-mini")
            except Exception as e:
                print(f"[LLM CONFIG] Error al conectar a la API, usando respaldo local: {e}")
        else:
            print("[LLM CONFIG] Ejecutando en modo de contingencia adaptativa local.")

    def limpiar_contexto_cliente(self):
        """Limpia la memoria tras un flujo finalizado para permitir multiflujo limpio"""
        self.memoria_conversacional = []

    def _parsear_monto_chileno(self, texto, patron):
        match = re.search(patron, texto, re.IGNORECASE)

        if not match:
            return None

        numero = match.group(1)
        sufijo = (match.group(2) or "").lower()

        # Formato chileno con separador de miles y sin decimales: 1.800.000
        if "." in numero and "," not in numero:
            numero = numero.replace(".", "")
        else:
            numero = numero.replace(",", ".")

        try:
            valor = float(numero)
        except Exception:
            return None

        if sufijo in ["m", "millón", "millones"]:
            valor *= 1000000
        elif sufijo in ["k", "mil"]:
            valor *= 1000

        return int(valor)

    def _extraer_entidades_inteligente(self, texto):
        texto = texto.lower()
        entidades = {
            "ingresos": None,
            "deuda": 0,
            "dicom": False,
            "tipo_consulta": "evaluacion"
        }
        # ---------------- Help intent ----------------
        if any(x in texto for x in [
            "parametros",
            "parámetros",
            "que puedes hacer",
            "qué puedes hacer",
            "ayuda",
            "help"
        ]):
            entidades["tipo_consulta"] = "ayuda"
            return entidades

        # ---------------- RAG ----------------
        palabras_rag = [
            "politica",
            "política",
            "manual",
            "hipotecario",
            "hipoteca",
            "pyme",
            "consumo",
            "requisito",
            "requisitos",
            "condiciones",
            "financiamiento",
            "renta mínima"
        ]
        if any(p in texto for p in palabras_rag):
            entidades["tipo_consulta"] = "rag"
            return entidades
        # ---------------- Guardrail ----------------
        palabras_financieras = [
            "credito",
            "crédito",
            "prestamo",
            "préstamo",
            "sueldo",
            "ingreso",
            "ingresos",
            "renta",
            "deuda",
            "deudas",
            "dicom",
            "evaluar",
            "postulante",
            "gano",
            "gana",
            "debo",
            "compromisos"
        ]
        if not any(p in texto for p in palabras_financieras):
            entidades["tipo_consulta"] = "fuera_de_alcance"
            return entidades
        
        entidades["ingresos"] = self._parsear_monto_chileno(
            texto,
            r"(?:gano|gana|sueldo|ingresos?|renta).*?([0-9]+(?:[.,][0-9]{3})*(?:[.,][0-9]+)?)\s*(millones?|mil|m(?!ensual)|k)?\b"
        )
        
        entidades["deuda"] = self._parsear_monto_chileno(
            texto,
            r"(?:deuda|deudas|debo|deber|compromisos?).*?([0-9]+(?:[.,][0-9]{3})*(?:[.,][0-9]+)?)\s*(millones?|mil|m(?!ensual)|k)?\b"
        )
        
        if entidades["deuda"] is None:
            entidades["deuda"] = 0

        if "dicom" in texto:
            if re.search(
                r"\b(?:no|sin|ni)\b.{0,25}dicom",
                texto,
                re.IGNORECASE
            ):
                entidades["dicom"] = False
            else:
                entidades["dicom"] = True
        print(entidades)
        return entidades

    def herramienta_calculadora_riesgo(self, ingresos, deuda, tiene_dicom):
        """Capa determinista de Python libre de alucinaciones matemáticas"""
        if not ingresos or ingresos <= 0:
            return {"dictamen": "PENDIENTE", "score": 0, "motivo": "Falta indicar el sueldo líquido mensual."}
        
        if tiene_dicom:
            return {
                "dictamen": "RECHAZADO",
                "score": 210,
                "motivo": "La presencia de antecedentes comerciales activos en registros de morosidad corporativa (DICOM) impide la aprobación del crédito."
            }
        
        if ingresos < 600000:
            return {
                "dictamen": "RECHAZADO",
                "score": 490,
                "motivo": f"La renta líquida mensual declarada de ${ingresos:,} CLP es inferior al mínimo requerido de $600.000 CLP según las políticas institucionales."
            }
            
        carga_financiera = (deuda / ingresos) * 100
        
        if carga_financiera > 45:
            return {
                "dictamen": "RECHAZADO",
                "score": 440,
                "motivo": f"Sobreendeudamiento crítico. La carga financiera calculada del {carga_financiera:.0f}% supera el umbral prudencial tolerado del 45%."
            }
        elif carga_financiera >= 20:
            return {
                "dictamen": "APROBADO CON CONDICIONES",
                "score": 690,
                "motivo": f"Carga financiera moderada del {carga_financiera:.0f}%. Aprobación sujeta a validación física de antigüedad laboral."
            }
        else:
            return {
                "dictamen": "APROBADO PREMIUM",
                "score": 840,
                "motivo": f"Excelente comportamiento ingreso-deuda. Carga financiera saludable de un {carga_financiera:.0f}%."
            }

    def herramienta_consultar_politicas(self, texto):
        texto_bajo = texto.lower()
        if "hipotecario" in texto_bajo or "hipotecaria" in texto_bajo or "hipoteca" in texto_bajo:
            return POLITICAS_RAG["hipotecario"]
        elif "pyme" in texto_bajo or "comercial" in texto_bajo:
            return POLITICAS_RAG["pyme"]
        else:
            return POLITICAS_RAG["consumo"]

    def _registrar_telemetria(self, inicio, input_usuario, status, herramientas, tokens=0):
        duracion = (time.time() - inicio) * 1000
        trace_id = str(uuid.uuid4())
        consulta_hash = hashlib.sha256(input_usuario.encode()).hexdigest()
        
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "") + "Z",
            "trace_id": trace_id,
            "consulta_hash": consulta_hash,
            "duracion_ms": round(duracion, 2),
            "tokens_total": tokens if tokens > 0 else len(input_usuario.split()) + 80,
            "status": status,
            "herramientas_utilizadas": herramientas
        }
        
        # Persistencia en JSON local
        try:
            logs = []
            if os.path.exists("logs_trazabilidad_financiera.json"):
                with open("logs_trazabilidad_financiera.json", "r", encoding="utf-8") as f:
                    try:
                        logs = json.load(f)
                    except json.JSONDecodeError:
                        logs = []
            logs.append(log_entry)
            with open("logs_trazabilidad_financiera.json", "w", encoding="utf-8") as f:
                json.dump(logs, f, indent=4)
        except Exception:
            pass

        print("\n============================== TELEMETRÍA LOG JSON ==============================")
        print(json.dumps(log_entry, indent=4))
        print("=================================================================================\n")

    def procesar_consulta(self, input_usuario):
        inicio = time.time()
        entidades = self._extraer_entidades_inteligente(input_usuario)
        
        # 1. Enrutamiento del Guardrail Temático Fuera de Alcance
        if entidades["tipo_consulta"] == "fuera_de_alcance":
            msg_guardrail = "Control Financiero: Como agente automatizado de Finanzas Ágiles, solo estoy parametrizado para resolver consultas asociadas a evaluaciones de créditos y políticas de riesgo corporativo corporativas."
            self._registrar_telemetria(inicio, input_usuario, "SUCCESS_LOCAL", [], tokens=95)
            return msg_guardrail

        if entidades["tipo_consulta"] == "ayuda":
            respuesta_ayuda = (
                "Puedo ayudarte con:\n"
                "• Evaluación financiera de postulantes.\n"
                "• Simulación de score crediticio.\n"
                "• Consulta de políticas de crédito.\n"
                "• Políticas hipotecarias.\n"
                "• Políticas de consumo.\n"
                "• Políticas PyME.\n"
                "Ejemplos:\n"
                "- evaluar postulante con sueldo de 1M y deuda de 300k\n"
                "- requisitos crédito hipotecario\n"
                "- sueldo 2.5M deuda 50k"
            )
            self._registrar_telemetria(inicio, input_usuario, "SUCCESS_LOCAL", [], tokens=95)
            return respuesta_ayuda

        datos_empaquetados = ""
        herramientas_activas = []

        # 2. Enrutamiento de Consulta Documental (RAG)
        if entidades["tipo_consulta"] == "rag":
            contexto_rag = self.herramienta_consultar_politicas(input_usuario)
            datos_empaquetados = f"INFORMACIÓN RECUPERADA DEL PIPELINE RAG DE POLÍTICAS CORPORATIVAS:\n{contexto_rag}\n\nConsulta original: {input_usuario}"
            herramientas_activas.append("herramienta_consultar_politicas")
        else:
            # 3. Enrutamiento de Evaluación Financiera (Calculadora)
            res_calc = self.herramienta_calculadora_riesgo(entidades["ingresos"], entidades["deuda"], entidades["dicom"])
            
            if entidades["ingresos"] is None:
                self._registrar_telemetria(
                    inicio,
                    input_usuario,
                    "SUCCESS_LOCAL",
                    [],
                    tokens=95
                )
                return (
                    "Control Financiero: "
                    "Debe indicar el sueldo líquido mensual del postulante."
                )
            
            if res_calc["dictamen"] == "RECHAZADO" and entidades["dicom"]:
                self._registrar_telemetria(
                    inicio,
                    input_usuario,
                    "SUCCESS_LOCAL",
                    ["herramienta_calculadora_riesgo"],
                    tokens=120
                )
                return (
                    f"Resultado de Evaluación\n"
                    f"Dictamen: {res_calc['dictamen']}\n"
                    f"Score: {res_calc['score']} pts.\n"
                    f"Motivo: {res_calc['motivo']}\n"
                    f"Resumen Ejecutivo: Solicitud rechazada debido a antecedentes comerciales activos."
                )
            
            herramientas_activas.append("herramienta_calculadora_riesgo")
            datos_empaquetados = (
                f"RESULTADOS DETERMINISTAS DE LA CALCULADORA DE RIESGO PYTHON:\n"
                f"- Dictamen de Riesgo: {res_calc['dictamen']}\n"
                f"- Score Asignado: {res_calc['score']} pts.\n"
                f"- Motivo Técnico: {res_calc['motivo']}\n\n"
                f"DATOS DE LA SESIÓN DETECTADOS:\n"
                f"- Renta Líquida: ${entidades['ingresos']:,} CLP\n"
                f"- Deuda Vigente: ${entidades['deuda']:,} CLP\n"
                f"- Antecedentes DICOM: {'Sí' if entidades['dicom'] else 'No'}\n"
            )

        # Determinar canal de inferencia (API Real vs Fallback Local)
        if self.client:
            try:
                response = self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": datos_empaquetados}
                    ],
                    temperature=0.1
                )
                output_texto = response.choices[0].message.content
                tokens_usados = response.usage.total_tokens
                self._registrar_telemetria(inicio, input_usuario, "SUCCESS_LLM", herramientas_activas, tokens=tokens_usados)
                self.limpiar_contexto_cliente()
                return output_texto
            except Exception as e:
                pass

        # Fallback de salida formateada en modo local
        time.sleep(1.2)  # Simular latencia de red variable
        if entidades["tipo_consulta"] == "rag":
            output_texto = f"SISTEMA FINANZAS ÁGILES - BASE DE CONOCIMIENTO:\nDe acuerdo con las políticas institucionales recuperadas de forma síncrona:\n{contexto_rag}"
        else:
            output_texto = (
                f"SISTEMA FINANZAS ÁGILES:\n"
                f"Dictamen: {res_calc['dictamen']}\n"
                f"Score Asignado: {res_calc['score']} pts.\n"
                f"Motivo: {res_calc['motivo']}\n\n"
                f"[Historial de Sesión] -> Ingresos Registrados: ${entidades['ingresos']:,} CLP, Deuda Vigente: ${entidades['deuda']:,} CLP, Estado de DICOM: {'Sí' if entidades['dicom'] else 'No'}."
            )
        
        self._registrar_telemetria(inicio, input_usuario, "SUCCESS_LOCAL", herramientas_activas)
        self.limpiar_contexto_cliente()
        return output_texto

if __name__ == "__main__":
    print("=====================================================================")
    print("   AGENTE INTELIGENTE OPERACIONAL - FINANZAS ÁGILES v3.8 (FINAL)")
    print("=====================================================================")
    agente = AgenteFinanzasAgiles()
    
    while True:
        try:
            user_input = input("\nUsuario: ")
            if user_input.lower() in ["salir", "exit", "quit"]:
                print("Cerrando sesión del Agente Operacional.")
                break
            if not user_input.strip():
                continue
                
            respuesta = agente.procesar_consulta(user_input)
            print(f"Asistente: {respuesta}")
            print("-" * 69)
        except KeyboardInterrupt:
            break