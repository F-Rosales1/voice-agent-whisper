# Voice-to-JSON Agent v1.0

Este proyecto es un agente de voz local que captura audio, lo transcribe con alta precisión usando **Whisper.cpp** y procesa el texto resultante con **Ollama (Llama 3)** para generar registros estructurados en JSON.

## 🚀 Características
- **Transcripción Local:** Basado en el modelo `ggml-medium.bin` de Whisper.
- **Curación con IA:** Limpieza de gramática y extracción de datos clave mediante Llama 3.
- **Privacidad:** Todo el procesamiento ocurre 100% en tu máquina.
- **Exportación:** Genera un archivo `transcripciones_voz.json` automáticamente.

## 🛠️ Instalación y Uso

1. **Configuración rápida:**
   Ejecuta el script de instalación que prepara el entorno virtual y las dependencias:
   ```bash
   chmod +x setup.sh
   ./setup.sh
