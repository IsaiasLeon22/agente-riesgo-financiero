# Agente de IA para Evaluación de Riesgo Financiero

Agente autónomo desarrollado en Python para analizar escenarios financieros, evaluar niveles de riesgo y generar reportes estructurados con trazabilidad.

## Características principales
- **Análisis automatizado:** Procesamiento de consultas y métricas financieras mediante modelos de lenguaje.
- **Trazabilidad y auditoría:** Registro estructurado de ejecuciones para validar consistencia y respuestas.
- **Gestión segura de credenciales:** Configuración desacoplada mediante variables de entorno (`.env`).

## Tecnologías utilizadas
- **Lenguaje:** Python 3
- **Dependencias:** Definidas en `requirements.txt`

## Instalación y ejecución
1. Clona el repositorio:
   ```bash
   git clone [https://github.com/IsaiasLeon22/agente-riesgo-financiero.git](https://github.com/IsaiasLeon22/agente-riesgo-financiero.git)
   cd agente-riesgo-financiero

Instala las dependencias:

Bash
pip install -r requirements.txt
Crea un archivo .env tomando como base .env example y agrega tus credenciales:

Bash
cp ".env example" .env
Ejecuta el agente:

Bash
python AgenteFinzanzas.py
