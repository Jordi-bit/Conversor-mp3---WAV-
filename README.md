# 🎵 Conversor MP3 ↔ WAV

App de escritorio para convertir archivos de audio entre formatos MP3 y WAV con interfaz gráfica moderna.

## Requisitos

### 1. Python 3.8+
Descarga desde https://www.python.org/downloads/

### 2. Instalar dependencias Python
```bash
pip install pydub
```

### 3. Instalar FFmpeg (obligatorio)
`pydub` necesita FFmpeg para leer y escribir archivos de audio.

**Opción A – Usando winget (Windows 10/11):**
```powershell
winget install Gyan.FFmpeg
```

**Opción B – Manual:**
1. Descarga desde https://www.gyan.dev/ffmpeg/builds/ → `ffmpeg-release-essentials.zip`
2. Extrae el ZIP, copia la carpeta a `C:\ffmpeg`
3. Añade `C:\ffmpeg\bin` al PATH del sistema

Verifica que funciona:
```bash
ffmpeg -version
```

## Uso

```bash
python app.py
```

1. Selecciona el **tipo de conversión** (MP3 → WAV o WAV → MP3)
2. Haz clic en el área superior para **seleccionar archivos** (puedes elegir varios).
3. Opcionalmente elige una **carpeta de destino** (por defecto guarda junto al archivo original).
4. Pulsa el botón de **convertir**.
5. Los archivos convertidos aparecerán en la carpeta de destino.

## Crear archivo .exe

Para generar un ejecutable standalone:

### 1. Instala PyInstaller
```bash
pip install pyinstaller
```

### 2. Genera el .exe
```bash
pyinstaller --onefile --noconsole --name "ConversorAudio" app.py
```

### 3. Buscar el ejecutable
El archivo `.exe` estará en la carpeta `dist/`.

### Notas
- El .exe incluye FFmpeg automáticamente si usaste winget para instalarlo
- Si prefieres que no dependa de FFmpeg externo, usa la versión de PyInstaller con `--add-binary`

## Características

- Conversión bidireccional: MP3 ↔ WAV
- Conversión por lotes (múltiples archivos a la vez)
- Carpeta de salida personalizable
- Barra de progreso en tiempo real
- Interfaz oscura moderna