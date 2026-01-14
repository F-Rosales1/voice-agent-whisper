import os
import json
import time
import subprocess
import requests
import numpy as np
import sounddevice as sd
from datetime import datetime
from pathlib import Path
from scipy.io.wavfile import write
from scipy.signal import resample

# --- CONFIGURACIÓN ---
BASE_DIR = Path(__file__).parent.absolute()
WHISPER_EXEC = BASE_DIR / "build" / "bin" / "whisper-cli"
WHISPER_MODEL = BASE_DIR / "models" / "ggml-medium.bin"
MODEL_OLLAMA = "llama3"

# Configuración de Proceso
JSON_FILE = "transcripciones_voz.json"
SEGMENT_DURATION = 20  # Segundos por bloque
TARGET_SAMPLE_RATE = 16000 
CHANNELS = 1
OUTPUT_DIR = BASE_DIR / "audio_segments"
OUTPUT_DIR.mkdir(exist_ok=True)



# --- FUNCIONES DE APOYO ---

def clean_whisper_output(text):
    """Filtra metadatos y basura técnica del output de whisper-cli."""
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        # Ignorar líneas de logs, advertencias o vacías
        if any(x in line for x in ["WARNING", "deprecated", "whisper_", "system_info"]): 
            continue
        if line.strip():
            cleaned_lines.append(line.strip())
    return " ".join(cleaned_lines)

def save_to_json(data):
    """Guarda la entrada en el JSON con formato de lista legible."""
    content = []
    if os.path.exists(JSON_FILE):
        try:
            with open(JSON_FILE, 'r', encoding='utf-8') as f:
                content = json.load(f)
        except:
            content = []
    
    content.append(data)
    with open(JSON_FILE, 'w', encoding='utf-8') as f:
        json.dump(content, f, indent=4, ensure_ascii=False)

def process_with_ollama(text):
    """Envía el texto a Ollama para corrección gramatical estricta."""
    url = "http://localhost:11434/api/generate"
    
    # Prompt optimizado para evitar explicaciones innecesarias y mantener idioma
    system_prompt = (
        "Eres un corrector de estilo. Tu tarea es tomar una transcripción de voz "
        "y corregir puntuación y errores menores. REGLAS: 1. Mantén el idioma original. "
        "2. No des explicaciones. 3. Devuelve ÚNICAMENTE el texto corregido."
    )
    
    try:
        payload = {
            "model": MODEL_OLLAMA,
            "prompt": f"{system_prompt}\n\nTexto: {text}",
            "stream": False
        }
        r = requests.post(url, json=payload, timeout=40)
        result = r.json().get("response", "").strip()
        
        # Si Ollama devuelve "Aquí tienes el texto:" lo limpiamos (heurística básica)
        if "\n" in result:
            lines = [l for l in result.split('\n') if len(l) > 5 and ":" not in l]
            if lines: return lines[0]
        return result
    except Exception as e:
        print(f"⚠️ Error Ollama: {e}")
        return text

# --- CORE ---

def main():
    print(f"\n{'='*50}")
    print(f"🎙️  VOICE AGENT v1.0 - UBUNTU 24")
    print(f"{'='*50}\n")

    if not WHISPER_EXEC.exists():
        print(f"❌ No se halló el ejecutable: {WHISPER_EXEC}")
        return

    # 1. Selección de Micrófono
    devices = sd.query_devices()
    print("Dispositivos de audio encontrados:")
    for idx, dev in enumerate(devices):
        if dev['max_input_channels'] > 0:
            print(f" [{idx}] {dev['name']} (SR: {dev['default_samplerate']}Hz)")
    
    try:
        mic_id = int(input("\n👉 Selecciona el ID del micrófono: "))
        device_info = sd.query_devices(mic_id)
        native_sr = int(device_info['default_samplerate'])
    except:
        print("❌ Selección inválida.")
        return

    print(f"\n🚀 Iniciando loop. Guardando en: {JSON_FILE}")
    print("Presiona Ctrl+C para detener con seguridad.\n")

    segment_count = 0
    try:
        while True:
            current_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            filename = OUTPUT_DIR / f"segment_{int(time.time())}.wav"
            
            # A. GRABACIÓN
            print(f"🔴 [{current_ts}] Grabando segmento {segment_count}...", end="\r")
            recording = sd.rec(int(SEGMENT_DURATION * native_sr), 
                               samplerate=native_sr, channels=CHANNELS, 
                               dtype='float32', device=mic_id)
            sd.wait()
            
            # B. RESAMPLING (De nativo a 16kHz)
            num_samples = int(len(recording) * TARGET_SAMPLE_RATE / native_sr)
            resampled_audio = resample(recording, num_samples)
            write(filename, TARGET_SAMPLE_RATE, (resampled_audio * 32767).astype(np.int16))
            
            # C. TRANSCRIPCIÓN (Whisper-cli)
            cmd = [str(WHISPER_EXEC), "-m", str(WHISPER_MODEL), "-f", str(filename), "-l", "auto", "-nt"]
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
            raw_text = clean_whisper_output(proc.stdout)
            
            # D. PROCESAMIENTO IA Y GUARDADO
            if raw_text and len(raw_text.strip()) > 5:
                print(f"\n📝 Transcrito: {raw_text[:70]}...")
                
                final_text = process_with_ollama(raw_text)
                print(f"✨ AI Clean:  {final_text[:70]}...")
                
                save_to_json({
                    "id": segment_count,
                    "fecha": current_ts,
                    "texto_original": raw_text,
                    "texto_ia": final_text,
                    "archivo_audio": str(filename)
                })
                print(f"✅ Guardado en JSON.")
            else:
                print(f"\n🔇 Segmento ignorado (sin voz clara).")
                if filename.exists(): filename.unlink()
            
            print("-" * 40)
            segment_count += 1

    except KeyboardInterrupt:
        print("\n\n👋 Finalizando agente de voz de forma segura...")

if __name__ == "__main__":
    main()
