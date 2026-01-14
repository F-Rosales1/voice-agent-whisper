#!/bin/bash

echo "🚀 Iniciando configuración de Voice Agent 1.0..."

# 1. Instalar dependencias del sistema
echo "📦 Instalando dependencias de sistema (PortAudio)..."
sudo apt update && sudo apt install -y libportaudio2 python3-venv build-essential

# 2. Configurar el entorno virtual de Python
echo "🐍 Configurando entorno virtual de Python..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Entorno virtual creado."
else
    echo "ℹ️ El entorno virtual ya existe."
fi

# 3. Instalar librerías de Python
echo "📥 Instalando librerías de Python..."
source venv/bin/activate
pip install --upgrade pip
pip install sounddevice numpy scipy requests

# 4. Verificar ejecutable de Whisper
echo "🔨 Verificando compilación de Whisper..."
if [ ! -f "build/bin/whisper-cli" ]; then
    echo "⚠️ No se encontró whisper-cli. Compilando..."
    make
    # Si después de hacer make se llama 'main', lo vinculamos
    if [ -f "build/bin/main" ] && [ ! -f "build/bin/whisper-cli" ]; then
        cp build/bin/main build/bin/whisper-cli
    fi
else
    echo "✅ Whisper-cli listo."
fi

# 5. Verificar modelos
echo "📂 Verificando modelos..."
if [ ! -f "models/ggml-medium.bin" ]; then
    echo "📥 Descargando modelo medium (esto puede tardar)..."
    bash ./models/download-ggml-model.sh medium
fi

echo "---"
echo "🎉 ¡Todo listo! Para ejecutar el agente usa:"
echo "source venv/bin/activate && python voice_agent_full_v1.0.py"
