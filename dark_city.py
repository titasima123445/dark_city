import os
import requests
from flask import Flask, request, render_template_string
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from pillow_heif import register_heif_opener

register_heif_opener()

app = Flask(__name__)

# Простой и понятный дизайн сайта (HTML-код)
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>OSINT Поиск по фото</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 600px; margin: 50px auto; padding: 20px; background: #f4f4f9; text-align: center; }
        .box { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        h2 { color: #333; }
        input[type="file"] { margin: 20px 0; padding: 10px; }
        button { background: #007BFF; color: white; border: none; padding: 10px 20px; font-size: 16px; border-radius: 5px; cursor: pointer; }
        button:hover { background: #0056b3; }
        .result { margin-top: 30px; text-align: left; background: #eef9ff; padding: 15px; border-radius: 5px; word-break: break-all; }
        a { color: #007BFF; text-decoration: none; font-weight: bold; }
        a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="box">
        <h2>🌐 OSINT Локатор по фото</h2>
        <p>Загрузите оригинальное фото из окна для поиска места</p>
        <form method="POST" enctype="multipart/form-data">
            <input type="file" name="photo" accept="image/*" required><br>
            <button type="submit">Найти локацию</button>
        </form>

        {% if result %}
        <div class="result">
            <h3>Результаты анализа:</h3>
            <p>{{ result | safe }}</p>
        </div>
        {% endif %}
    </div>
</body>
</html>
"""

def upload_to_web(img_path):
    try:
        with open(img_path, 'rb') as file:
            response = requests.post('https://file.io', files={'file': file})
            if response.status_code == 200:
                img_url = response.json().get('link')
                yandex = f"https://yandex.ru{img_url}"
                google = f"https://google.com{img_url}"
                return (
                    f"<br><b>Визуальный OSINT поиск:</b><br>"
                    f"🔹 <a href='{yandex}' target='_blank'>Искать дома и улицы в Яндекс</a><br>"
                    f"🔹 <a href='{google}' target='_blank'>Искать объект в Google Lens</a>"
                )
    except:
        pass
    return "<br>[!] Не удалось отправить фото в поисковики."

def extract_gps(img_path):
    try:
        image = Image.open(img_path)
        exif = image._getexif()
        visual_links = upload_to_web(img_path)
        
        if not exif:
            return "В файле нет скрытых метаданных." + visual_links
            
        gps_info = {}
        for tag, value in exif.items():
            decoded = TAGS.get(tag, tag)
            if decoded == "GPSInfo":
                for t in value:
                    sub_decoded = GPSTAGS.get(t, t)
                    gps_info[sub_decoded] = value[t]
                    
        if not gps_info:
            return "Фото не содержит GPS-координат." + visual_links

        def to_deg(val):
            return float(val[0]) + (float(val[1]) / 60.0) + (float(val[2]) / 3600.0)

        lat = to_deg(gps_info['GPSLatitude'])
        lon = to_deg(gps_info['GPSLongitude'])
        
        if gps_info['GPSLatitudeRef'] != 'N': lat = -lat
        if gps_info['GPSLongitudeRef'] != 'E': lon = -lon

        map_link = f"https://google.com{lat},{lon}"
        return f"🎯 <b>Координаты найдены!</b><br>Широта: {lat}<br>Долгота: {lon}<br><a href='{map_link}' target='_blank'>Открыть на Google Картах</a><br>" + visual_links
    except Exception as e:
        return f"Ошибка при разборе фото: {e}"

@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    if request.method == "POST":
        file = request.files.get("photo")
        if file:
            temp_path = "temp_osint_image.jpg"
            file.save(temp_path)
            result = extract_gps(temp_path)
            if os.path.exists(temp_path):
                os.remove(temp_path)
    return render_template_string(HTML_TEMPLATE, result=result)

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
