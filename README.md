# TEM-Processing-Tools
This repository contains codes used for the exportation and processing of transmission electron microscopy data.

Currently, there are three codes available:
1. Processing of DPC data for magnetic imaging
2. Conversion of EMD videos to individual .tiff and/or .mrc files
3. Conversion of EMD videos to .mp4 videos

The installation instructions and more details for each code can be found either in their respective Readme's or the file "NDIIF TEM Code General Installation and Use Instructions.pdf".

The required python packages for each code can be installed by (without quotations):
1. DPC data: "pip install numpy hyperspy matplotlib scipy scikit-image matplotlib-scalebar"
2. EMD to Tiff/MRC: "pip install numpy hyperspy tqdm tifffile mrcfile"
3. EMD to MP4: "pip install numpy hyperspy matplotlib matplotlib-scalebar tqdm"
