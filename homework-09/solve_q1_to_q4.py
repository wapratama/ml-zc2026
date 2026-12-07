import onnxruntime as ort
from PIL import Image
from lambda_function import prepare_image, download_image

SAMPLE_URL = "https://habrastorage.org/webt/yf/_d/ok/yf_dokzqy3vcritme8ggnzqlvwa.jpeg"

# --- Q1: Inspect ONNX graph ---
session = ort.InferenceSession(
    "hair_classifier_v1.onnx",
    providers=["CPUExecutionProvider"],
)
print("Q1 Inputs:", [i.name for i in session.get_inputs()])
print("Q1 Outputs:", [o.name for o in session.get_outputs()])

# --- Q2: Target size ---
input_shape = session.get_inputs()[0].shape
print(f"Q2 target size: {input_shape[2]}x{input_shape[3]}")

# --- Q3: Normalized input (first pixel of Red channel) ---
img = Image.open("sample.jpeg").convert("RGB")
tensor = prepare_image(img)
print(f"Q3 tensor[0, 0, 0, 0]: {tensor[0, 0, 0, 0]:.3f}")

# --- Q4: Local ONNX inference ---
output = session.run(
    ["output"],
    {"input": prepare_image(download_image(SAMPLE_URL))},
)[0]
prob = float(output.reshape(-1)[0])
print(f"Q4 output probability: {prob:.3f}")