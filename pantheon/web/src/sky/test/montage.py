import sys
from PIL import Image
out, cols, width, *files = sys.argv[1:]
cols, width = int(cols), int(width)
images = [Image.open(f).convert("RGB") for f in files]
images = [i.resize((width, round(i.height * width / i.width)), Image.LANCZOS) for i in images]
rows = (len(images) + cols - 1) // cols
sheet = Image.new("RGB", (cols * width, rows * images[0].height))
for k, image in enumerate(images):
    sheet.paste(image, ((k % cols) * width, (k // cols) * images[0].height))
sheet.save(out)
