from io import BytesIO
from pathlib import Path

import qrcode
import qrcode.image.svg
from flask import Flask, render_template, request, send_file

app = Flask(__name__, root_path=str(Path(__file__).resolve().parent))


@app.get("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["GET", "POST"])
def generate():
    data = request.get_json() if request.is_json else request.args
    text = data.get("text")
    fmt = data.get("format", "png")
    try:
        box_size = int(data.get("size", 8))
    except (ValueError, TypeError):
        return {"error": "Invalid box size."}, 400
    if (
        not isinstance(text, str)
        or not 1 <= len(text.encode()) <= 512
        or fmt not in ("svg", "png")
        or not 1 <= box_size <= 16
    ):
        return {
            "error": "Use up to 512 bytes, PNG or SVG, and a box size from 1 to 16."
        }, 400
    image = qrcode.QRCode(
        box_size=box_size, border=4, error_correction=qrcode.constants.ERROR_CORRECT_H
    )
    image.add_data(text)
    image.make(fit=True)
    stream = BytesIO()
    if fmt == "svg":
        image.make_image(image_factory=qrcode.image.svg.SvgPathImage).save(stream)
    else:
        image.make_image(fill_color="black", back_color="white").save(
            stream, format="PNG"
        )
    stream.seek(0)
    return send_file(
        stream,
        mimetype="image/svg+xml" if fmt == "svg" else "image/png",
        download_name="code." + fmt,
    )
