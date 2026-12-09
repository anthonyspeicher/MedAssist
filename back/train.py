# Author: Anthony Speicher
# Date: 7/2/2026
# Description: training file for the classification model

from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import PIL
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.models import Sequential

# config ------------------------------------------------
DATA_DIR = Path("data/images/")
BATCH_SIZE = 32
IMG_HEIGHT = 180
IMG_WIDTH = 180
EPOCHS = 10
CONDITION_VECTOR = [
    "Atelectasis",
    "Consolidation",
    "Infiltration",
    "Pneumothorax",
    "Edema",
    "Emphysema",
    "Fibrosis",
    "Effusion",
    "Pneumonia",
    "Pleural_Thickening",  # spelled as in the CSV
    "Cardiomegaly",
    "Nodule",
    "Mass",
    "Hernia"
]

# test to make sure images exist
print(f"Images found: {len(list(DATA_DIR.glob('*.png')))}")

# import labels
df = pd.read_csv("data/Data_Entry_2017_v2020.csv")
df = df[df["Image Index"].map(lambda f: (DATA_DIR / f).exists())].reset_index(drop=True)
labels = df["Finding Labels"].str.get_dummies(sep="|")
assert set(labels.columns) <= set(CONDITION_VECTOR) | {"No Finding"}, f"unknown labels: {labels.columns}"
labels = labels.reindex(columns=CONDITION_VECTOR, fill_value=0).astype("float32")
print(f"Labeled images: {len(df)}")

# 70/15/15 split
rng = np.random.default_rng(777)
patients = df["Patient ID"].unique()
patient_rand = df["Patient ID"].map(pd.Series(rng.random(len(patients)), index=patients))
train_mask = patient_rand < 0.70
val_mask = (patient_rand >= 0.70) & (patient_rand < 0.85)
test_mask = patient_rand >= 0.85

def load_image(path, label):
    # ensure grayscale and resize
    img = tf.io.decode_png(tf.io.read_file(path), channels=1)
    return tf.image.resize(img, (IMG_HEIGHT, IMG_WIDTH)), label

def make_ds(mask, shuffle=False):
    paths = [str(DATA_DIR / f) for f in df.loc[mask, "Image Index"]]
    ds = tf.data.Dataset.from_tensor_slices((paths, labels[mask].values))
    if shuffle:
        ds = ds.shuffle(len(paths), seed=777)
    return ds.map(load_image, num_parallel_calls=tf.data.AUTOTUNE).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)

# create datasets
train_ds = make_ds(train_mask, shuffle=True)
val_ds = make_ds(val_mask)
test_ds = make_ds(test_mask)

# sigmoid per condition (multiple classifications per image)
model = Sequential([
    layers.Input((IMG_HEIGHT, IMG_WIDTH, 1)),
    layers.Rescaling(1. / 255),
    layers.Conv2D(16, 3, padding="same", activation="relu"),
    layers.MaxPooling2D(),
    layers.Conv2D(32, 3, padding="same", activation="relu"),
    layers.MaxPooling2D(),
    layers.Conv2D(64, 3, padding="same", activation="relu"),
    layers.MaxPooling2D(),
    layers.Flatten(),
    layers.Dropout(0.3),
    layers.Dense(128, activation="relu"),
    layers.Dense(len(CONDITION_VECTOR), activation="sigmoid"),
])
model.compile(
    optimizer="adam",
    loss="binary_crossentropy",
    metrics=[keras.metrics.AUC(multi_label=True, name="auc")],
)
model.summary()

# train
model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS,
    callbacks=[
        keras.callbacks.ModelCheckpoint("medassist.keras", monitor="val_auc", mode="max", save_best_only=True),
        keras.callbacks.EarlyStopping(monitor="val_auc", mode="max", patience=3, restore_best_weights=True),
    ],
)

# model test
loss, auc = model.evaluate(test_ds)
print(f"Tested loss: {loss}  Tested AUC: {auc}")

