# Author: Anthony Speicher
# Date: 7/2/2026
# Description: training file for the classification model

from pathlib import Path
import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

# config ------------------------------------------------
DATA_DIR = Path("data/images/")
BATCH_SIZE = 32
IMG_HEIGHT = 224
IMG_WIDTH = 224
HEAD_EPOCHS = 2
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
    "Pleural_Thickening",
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

# ensure condition vector :/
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

# sigmoid output per condition on DenseNet121
inputs = keras.Input((IMG_HEIGHT, IMG_WIDTH, 1))
# grayscale
x = layers.Concatenate()([inputs, inputs, inputs])
x = layers.Rescaling(1. / 255)(x)
x = layers.Normalization(mean=[0.485, 0.456, 0.406], variance=[0.229 ** 2, 0.224 ** 2, 0.225 ** 2])(x)
base = keras.applications.DenseNet121(include_top=False, weights="imagenet", pooling="avg")
x = base(x, training=False)
x = layers.Dropout(0.3)(x)
outputs = layers.Dense(len(CONDITION_VECTOR), activation="sigmoid")(x)
model = keras.Model(inputs, outputs)

checkpoint = keras.callbacks.ModelCheckpoint("medassist.keras", monitor="val_auc", mode="max", save_best_only=True)

def train(learning_rate, epochs, callbacks):
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate),
        loss="binary_crossentropy",
        metrics=[keras.metrics.AUC(multi_label=True, name="auc")],
    )
    model.fit(train_ds, validation_data=val_ds, epochs=epochs, callbacks=callbacks)

# stop training over pretrained layers
base.trainable = False
model.summary()
train(1e-3, HEAD_EPOCHS, [checkpoint])

# fine-tune
base.trainable = True
train(1e-4, EPOCHS, [
    checkpoint,
    keras.callbacks.EarlyStopping(monitor="val_auc", mode="max", patience=3, restore_best_weights=True),
])

# test model
loss, auc = model.evaluate(test_ds)
print(f"Tested loss: {loss}  Tested AUC: {auc}")

# MIN_SCORE for analyze.py: the top score that best separates X-rays with and without a condition
top = model.predict(val_ds).max(axis=1)
sick = labels[val_mask].any(axis=1).to_numpy()
cutoffs = np.arange(0.05, 0.60, 0.01)
balance = [(top[sick] >= c).mean() + (top[~sick] < c).mean() for c in cutoffs]
print(f"Best MIN_SCORE: {cutoffs[np.argmax(balance)]:.2f}")
