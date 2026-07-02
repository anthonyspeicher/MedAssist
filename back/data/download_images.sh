#!/bin/bash

# download zips from NIHCC dataset
python data_downloader.py

# unzip each file
for file in ./images_*; do
  tar -xvf $file
  rm $file
done
