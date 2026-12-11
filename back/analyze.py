# analyze image with the trained model
from pathlib import Path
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

def load_image(path):
    # preprocessing
    img = tf.io.decode_image(tf.io.read_file(path), channels=1, expand_animations=False)
    return tf.image.resize(img, (IMG_HEIGHT, IMG_WIDTH))


def analyze_image(file_path):
    probs = model.predict(load_image(str(file_path))[None], verbose=0)[0]
    top = int(probs.argmax())
    return {"condition": CONDITIONS[top], "confidence": round(float(probs[top]), 2)}
