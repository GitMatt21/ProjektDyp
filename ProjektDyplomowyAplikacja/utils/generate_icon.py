from PIL import Image #type: ignore

# Lista plików PNG w różnych rozmiarach
png_files = [
    "assets/image_16.png",
    "assets/image_32.png",
    "assets/image_48.png",
    "assets/image_256.png"
]

# Ładujemy wszystkie obrazy
images = [Image.open(f) for f in png_files]

# Zapisujemy jako jeden plik ICO z wszystkimi rozdzielczościami
images[0].save("assets/icon.ico", format="ICO", sizes=[img.size for img in images])
