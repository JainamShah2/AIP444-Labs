from PIL import Image, ImageOps
import io
import base64\

from openai import OpenAI

def process_image(path):
    with Image.open(path) as img:
        img = ImageOps.exif_transpose(img)  # Fix phone photo rotation
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img, mask=img.getchannel("A"))
            img = bg
        else:
            img = img.convert("RGB")
        img.thumbnail((1024, 1024))  # Proportional, shrink-only
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=85)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")