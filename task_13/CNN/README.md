# Spider-Man Sobel CNN Edge Detection

Open `sobel_cnn_edge_detection.ipynb` in Jupyter and run every cell.

The notebook uses a fixed two-channel PyTorch `Conv2d` layer containing the horizontal and vertical Sobel kernels. It then demonstrates ReLU and max-pooling, converts the full-resolution convolution responses to an edge magnitude map, and thresholds it into a white-on-black character-edge image.

OpenCV is not used. Grayscale conversion, binary dilation, and Otsu threshold selection are implemented from scratch with NumPy so you can study each image-processing step directly.

## Project layout

- `assets/spiderman_source.png` — local copy of the source image supplied for this project.
- `outputs/03_spiderman_white_edges.png` — final required black background / white edge result after the notebook runs.
- `outputs/01_grayscale_input.png` and `outputs/02_sobel_edge_strength.png` — intermediate learning outputs.
- `requirements.txt` — every non-standard Python package used by the notebook.

The notebook does not train a classifier because the desired target is an edge map, not a class label. Instead, Sobel weights are placed directly in a real CNN convolution layer so the forward pass is deterministic and easy to study.

Source image URL: https://toppng.com/uploads/preview/spider-man-standing-transparent-background-png-mcu-original-spiderman-suit-11563039257i6i3m6bcxv.png
