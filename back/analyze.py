# analyze image with the trained model
from io import BytesIO
from pathlib import Path
from PIL import Image
import tensorflow as tf

# conditions in NIH dataset, same order as CONDITION_VECTOR in train.py
CONDITIONS = [
    "Atelectasis", "Consolidation", "Infiltration", "Pneumothorax",
    "Edema", "Emphysema", "Fibrosis", "Effusion",
    "Pneumonia", "Pleural_Thickening", "Cardiomegaly",
    "Nodule", "Mass", "Hernia"
]
model = tf.keras.models.load_model(Path(__file__).parent / "medassist.keras")
IMG_HEIGHT, IMG_WIDTH = model.input_shape[1:3]

# Below this top score the answer is "No clear finding". It belongs to this model.
# train.py prints the most balanced value (0.22 here); 0.20 is slightly lower, to miss fewer conditions.
# On the 17,473 test X-rays: 67% of the healthy ones fall below it, but so do 29% of those with a condition.
MIN_SCORE = 0.20

MAX_PIXELS = 25_000_000  # chest X-rays are about 4 to 18 million


class ImageTooLarge(Exception):
    pass


class UnreadableImage(Exception):
    pass


def load_image(path):
    data = tf.io.read_file(path)
    # Check the size from the header first: a small file can decode to a huge image.
    try:
        with Image.open(BytesIO(data.numpy()), formats=["PNG", "JPEG"]) as header:
            too_large = header.width * header.height > MAX_PIXELS
    except Image.DecompressionBombError:  # Pillow's own, higher limit
        too_large = True
    except (OSError, ValueError) as error:  # what Pillow raises for damaged or unknown files
        raise UnreadableImage from error
    if too_large:
        raise ImageTooLarge

    # preprocessing
    try:
        img = tf.io.decode_image(data, channels=1, expand_animations=False)
    except tf.errors.InvalidArgumentError as error:
        raise UnreadableImage from error
    return tf.image.resize(img, (IMG_HEIGHT, IMG_WIDTH))


def analyze_image(img):
    probs = model.predict(img[None], verbose=0)[0]
    top = int(probs.argmax())
    if probs[top] < MIN_SCORE:
        # no confidence: the score says how likely a condition is, not how sure "no finding" is
        return {"condition": "No clear finding", "confidence": None, "note": "This does not rule out a condition."}
    return {"condition": CONDITIONS[top], "confidence": round(float(probs[top]), 2)}
