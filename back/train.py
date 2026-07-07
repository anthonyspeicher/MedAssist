# Author: Anthony Speicher
# Date: 7/2/2026
# Description: training file for the classification model

from pathlib import Path
import matplotlib.pyplot as plt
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

# test to make sure images exist
print(f"Images found: {len(list(DATA_DIR.glob('*.png')))}")

train_ds = tf.keras.utils.image_dataset_from_directory(
  DATA_DIR,
  validation_split=0.2,
  subset="training",
  seed=777,
  image_size=(IMG_HEIGHT, IMG_WIDTH),
  batch_size=BATCH_SIZE,
  labels=None)

val_ds = tf.keras.utils.image_dataset_from_directory(
  DATA_DIR,
  validation_split=0.2,
  subset="validation",
  seed=777,
  image_size=(IMG_HEIGHT, IMG_WIDTH),
  batch_size=BATCH_SIZE,
  labels=None)

plt.figure(figsize=(10, 10))
for images in train_ds.take(1):
    for i in range(9):
        ax = plt.subplot(3, 3, i + 1)
        plt.imshow(images[i].numpy().astype("uint8"))
        plt.axis("off")
    break

plt.show()
