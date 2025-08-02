# Fichero: app.py

import os
import io
import zipfile
import secrets
import tempfile
import ffmpeg # Librería para interactuar con FFmpeg
from flask import Flask, render_template_string, request, send_file, redirect, url_for, session, flash, make_response
from PIL import Image

# ------------------- HTML COMO STRINGS -------------------
# He actualizado el texto y el input de archivos para aceptar videos.

LOGIN_PAGE_HTML = """
<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Acceso al Procesador</title>
<style>body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;background-color:#f0f2f5;display:flex;justify-content:center;align-items:center;min-height:100vh;margin:0}.login-container{background-color:#fff;padding:2.5rem;border-radius:12px;box-shadow:0 8px 30px rgba(0,0,0,.1);width:100%;max-width:400px;text-align:center}h1{margin-top:0;color:#1a1a1a}.form-group{margin-bottom:1.5rem}.form-group label{display:block;text-align:left;font-weight:700;margin-bottom:.5rem;color:#555}.form-group input{width:100%;padding:12px 15px;border:1px solid #ccc;border-radius:8px;font-size:1rem;box-sizing:border-box}.submit-btn{background-color:#007bff;color:#fff;width:100%;font-size:1rem;font-weight:700;padding:12px;border:none;border-radius:8px;cursor:pointer;transition:background-color .2s}.submit-btn:hover{background-color:#0056b3}.error{color:#dc3545;font-weight:700;margin-top:1rem}</style>
</head><body><div class="login-container"><h1>Acceso Protegido</h1><form action="/login" method="post"><div class="form-group"><label for="password">Contraseña</label><input type="password" id="password" name="password" required></div><button type="submit" class="submit-btn">Entrar</button>{% if error %}<p class="error">{{ error }}</p>{% endif %}</form></div></body></html>
"""

INDEX_PAGE_HTML = """
<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Procesador de Medios por Lotes</title>
<style>body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;background-color:#f0f2f5;display:flex;justify-content:center;align-items:center;min-height:100vh;margin:0}.main-container{position:relative;background-color:#fff;padding:2rem 3rem 3rem;border-radius:12px;box-shadow:0 8px 30px rgba(0,0,0,.1);max-width:550px;width:90%;text-align:center}.logout-link{position:absolute;top:15px;right:20px;font-size:.9rem;color:#6c757d;text-decoration:none}.logout-link:hover{text-decoration:underline}h1{color:#1a1a1a;margin-bottom:.5rem}p{color:#666;margin-bottom:2rem;line-height:1.5}.upload-area{display:flex;flex-direction:column;justify-content:center;align-items:center;border:2px dashed #007bff;border-radius:8px;padding:2rem;background-color:#f8f9fa;cursor:pointer;transition:background-color .2s;min-height:120px}.upload-area:hover{background-color:#e9ecef}input[type=file]{display:none}.upload-icon svg{width:40px;height:40px;color:#007bff;margin-bottom:1rem}.upload-label{font-weight:700;color:#007bff}#file-list{list-style-type:none;padding:0;margin:1rem 0 0;text-align:left;font-size:.9rem;color:#333;max-height:150px;overflow-y:auto}#file-list li{background-color:#f8f9fa;padding:5px 10px;border-radius:4px;margin-bottom:5px}.submit-btn{background-color:#007bff;color:#fff;font-size:1.1rem;font-weight:700;padding:.8rem 1.5rem;border:none;border-radius:8px;cursor:pointer;transition:background-color .2s,opacity .2s;margin-top:1.5rem;display:inline-flex;align-items:center;justify-content:center;gap:.5rem}.submit-btn:hover{background-color:#0056b3}.submit-btn:disabled{background-color:#a0cffc;opacity:.7;cursor:not-allowed}.spinner{border:3px solid #f3f3f3;border-top:3px solid #007bff;border-radius:50%;width:18px;height:18px;animation:spin 1s linear infinite;display:none}@keyframes spin{0%{transform:rotate(0)}100%{transform:rotate(360deg)}}.flash-error{padding:1rem;background-color:#f8d7da;color:#721c24;border:1px solid #f5c6cb;border-radius:8px;margin-bottom:1.5rem}</style>
</head><body><div class="main-container"><a href="/logout" class="logout-link">Cerrar sesión</a><h1>Procesador de Medios</h1><p>Sube imágenes PNG y videos (MP4, MOV). Las imágenes recibirán fondos de color y los videos serán limpiados de sus metadatos. Todo se empaquetará en un único .ZIP.</p>
{% with messages=get_flashed_messages(with_categories=True) %}{% if messages %}{% for category,message in messages %}<div class="flash-{{ category }}">{{ message }}</div>{% endfor %}{% endif %}{% endwith %}
<form id="upload-form" action="/process" method="post" enctype="multipart/form-data">
<label for="media-upload" class="upload-area"><div class="upload-icon"><svg xmlns="http://www.w3.org/2000/svg" fill="currentColor" viewBox="0 0 16 16"><path d="M8 0a5.53 5.53 0 0 0-3.594 1.342c-.766.66-1.321 1.52-1.464 2.383C1.266 4.095 0 5.555 0 7.318 0 9.366 1.708 11 3.781 11H7.5V5.707L5.354 7.854a.5.5 0 1 1-.708-.708l3-3a.5.5 0 0 1 .708 0l3 3a.5.5 0 0 1-.708.708L8.5 5.707V11h4.188C14.502 11 16 9.57 16 7.773c0-1.636-1.242-2.969-2.834-3.194C12.923 1.99 10.69 0 8 0zM7.5 14.5V11h1v3.5a.5.5 0 0 1-1 0z"/></svg></div>
<span id="upload-label" class="upload-label">Haz clic para seleccionar archivos</span></label>
<input type="file" id="media-upload" name="media_files" accept="image/png,video/mp4,video/quicktime,video/mov" multiple required>
<ul id="file-list"></ul><button type="submit" id="submit-btn" class="submit-btn" disabled><span class="spinner" id="spinner"></span><span id="btn-text">Generar Paquete .ZIP</span></button></form></div>
<script>
const uploadForm=document.getElementById("upload-form"),fileInput=document.getElementById("media-upload"),fileList=document.getElementById("file-list"),submitBtn=document.getElementById("submit-btn"),spinner=document.getElementById("spinner"),btnText=document.getElementById("btn-text");let downloadTimer;function resetButton(){spinner.style.display="none",btnText.textContent="Generar Paquete .ZIP",fileInput.files.length>0&&(submitBtn.disabled=!1)}function monitorDownload(){downloadTimer=window.setInterval(function(){document.cookie.includes("downloadComplete=true")&&(window.clearInterval(downloadTimer),document.cookie="downloadComplete=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;",resetButton())},500)}fileInput.addEventListener("change",function(){fileList.innerHTML="",this.files.length>0?(Array.from(this.files).forEach(file=>{const listItem=document.createElement("li");listItem.textContent=file.name,fileList.appendChild(listItem)}),submitBtn.disabled=!1,uploadLabel.textContent=`${this.files.length} archivo(s) seleccionado(s)`):(submitBtn.disabled=!0,uploadLabel.textContent="Haz clic para seleccionar archivos")}),uploadForm.addEventListener("submit",function(){spinner.style.display="inline-block",btnText.textContent="Procesando...",submitBtn.disabled=!0,monitorDownload()});
</script></body></html>
"""

# ------------------- LÓGICA DE LA APLICACIÓN -------------------

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'clave-secreta-para-desarrollo-local')
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024 # Subir límite a 200 MB para videos

HEX_COLORS = [
    "#fcf4ff", "#fffafc", "#fcfff9", "#f9fcff", "#fffcf9", "#f9fff8", "#f8f9ff",
    "#fff8fc", "#fcfffc", "#fafffc", "#fcfff8", "#fcfaff", "#fffcfb", "#fdfcff",
    "#fffffc", "#f0f8ff", "#faebd7", "#e6e6fa", "#fff0f5", "#f5f5dc"
]

def process_image_with_background(image_bytes, hex_color):
    """Aplica un fondo de color a una imagen."""
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
        background = Image.new("RGBA", img.size, hex_color)
        background.paste(img, (0, 0), img)
        buffer = io.BytesIO()
        background.save(buffer, format='PNG')
        buffer.seek(0)
        return buffer.getvalue()
    except Exception as e:
        print(f"ERROR procesando imagen: {e}")
        return None

def clean_video_metadata(video_bytes):
    """Elimina metadatos de un video usando FFmpeg sin re-codificar."""
    try:
        with tempfile.NamedTemporaryFile(delete=True) as temp_in:
            temp_in.write(video_bytes)
            temp_in.flush()
            
            with tempfile.NamedTemporaryFile(delete=True, suffix='.mp4') as temp_out:
                # La lógica de tu script, implementada con el wrapper de Python
                (
                    ffmpeg
                    .input(temp_in.name)
                    .output(temp_out.name, map_metadata="-1", c="copy")
                    .run(capture_stdout=True, capture_stderr=True, overwrite_output=True)
                )
                temp_out.seek(0)
                return temp_out.read()
    except ffmpeg.Error as e:
        print('stdout:', e.stdout.decode('utf8'))
        print('stderr:', e.stderr.decode('utf8'))
        return None
    except Exception as e:
        print(f"ERROR procesando video: {e}")
        return None

@app.route('/')
def index():
    if not session.get('logged_in'): return redirect(url_for('login'))
    return render_template_string(INDEX_PAGE_HTML)

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        if request.form.get('password') == 'Censorads':
            session['logged_in'] = True
            return redirect(url_for('index'))
        else:
            error = 'Contraseña incorrecta.'
    return render_template_string(LOGIN_PAGE_HTML, error=error)

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

@app.route('/process', methods=['POST'])
def process():
    if not session.get('logged_in'): return redirect(url_for('login'))

    files = request.files.getlist('media_files')
    if not files or not files[0].filename:
        flash("Error: No has subido ningún archivo.", "error")
        return redirect(url_for('index'))

    processed_count = 0
    master_zip_buffer = io.BytesIO()
    with zipfile.ZipFile(master_zip_buffer, 'w', zipfile.ZIP_DEFLATED) as master_zip:
        for file in files:
            file_bytes = file.read()
            original_filename = file.filename
            
            if file.mimetype.startswith('image/'):
                for color in HEX_COLORS:
                    processed_img = process_image_with_background(file_bytes, color)
                    if processed_img:
                        master_zip.writestr(f"color_{color.lstrip('#')}/{secrets.token_hex(8)}.png", processed_img)
                processed_count += 1 # Contar una vez por imagen original
            elif file.mimetype.startswith('video/'):
                cleaned_video = clean_video_metadata(file_bytes)
                if cleaned_video:
                    _, ext = os.path.splitext(original_filename)
                    master_zip.writestr(f"videos_limpios/{secrets.token_hex(8)}{ext}", cleaned_video)
                    processed_count += 1

    if processed_count == 0:
        flash("Error: Ninguno de los archivos pudo ser procesado. Asegúrate de que sean PNG o videos MP4/MOV válidos.", "error")
        return redirect(url_for('index'))

    master_zip_buffer.seek(0)
    response = make_response(send_file(master_zip_buffer, download_name='paquete_de_medios.zip', as_attachment=True, mimetype='application/zip'))
    response.set_cookie('downloadComplete', 'true', max_age=20)
    return response

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)