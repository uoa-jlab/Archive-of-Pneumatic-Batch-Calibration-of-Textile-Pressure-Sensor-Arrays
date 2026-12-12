#!/bin/sh
# Rebuild data/raw/stream.csv (954 MB) from the split gzip parts (GitHub limits files to 100 MB).
cd "$(dirname "$0")/../data/raw" && cat stream.csv.gz.part-* | gunzip > stream.csv && \
  echo "1a5b528e0e6278e8d6514338a687b314249c7a1b6525fed35d89c07fb5218844  stream.csv" | shasum -a 256 -c -
