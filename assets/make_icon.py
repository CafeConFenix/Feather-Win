"""Generates assets/logo.png and assets/icon.ico (needs Pillow, build-time only)."""
from PIL import Image, ImageDraw
S = 1024
im = Image.new("RGBA", (S, S)); d = ImageDraw.Draw(im)
for y in range(S):
    d.line([(0, y), (S, y)], fill=(int(20 + 10 * y / S), int(120 + 80 * y / S), int(230 - 40 * y / S), 255))
mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, S, S], 220, fill=255)
im.putalpha(mask); d = ImageDraw.Draw(im)
d.polygon([(250, 780), (330, 520), (560, 250), (790, 200), (760, 440), (520, 700)], fill="white")
d.line([(250, 780), (640, 360)], fill=(30, 140, 220), width=26)
for i in range(3): d.line([(420 + i * 60, 600 - i * 60), (500 + i * 60, 620 - i * 60)], fill=(30, 140, 220), width=14)
im.save("assets/logo.png"); im.save("assets/icon.ico", sizes=[(256, 256), (64, 64), (32, 32), (16, 16)])
