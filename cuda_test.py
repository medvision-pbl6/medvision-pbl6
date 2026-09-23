import sys, os, time, base64, io, hashlib
sys.path.insert(0, "../Medvision_AI/AI_model")
from pathlib import Path
import inference as original
import torch
import numpy as np

def test_equivalence():
    device_cpu = torch.device("cpu")
    if not torch.cuda.is_available():
        print("CUDA NOT AVAILABLE")
        return
    device_gpu = torch.device("cuda")

    print(f"CUDA Available. GPU Name: {torch.cuda.get_device_name(0)}")

    original.MODEL_PATH = Path("../Medvision_AI/AI_model/model.pth")
    original.BASE_DIR = Path("../Medvision_AI/AI_model")
    labels, thresholds, pre = original.load_configuration()
    
    print("Loading model on CPU...")
    t0 = time.time()
    model_cpu = original.load_model(device_cpu)
    print(f"CPU Load Time: {time.time()-t0:.2f}s")

    print("Loading model on GPU...")
    t0 = time.time()
    model_gpu = original.load_model(device_gpu)
    print(f"GPU Load Time: {time.time()-t0:.2f}s")
    
    # Generate random test tensor
    torch.manual_seed(42)
    tensor_cpu = torch.randn(1, 3, 384, 384)
    tensor_gpu = tensor_cpu.to(device_gpu)

    print("Running inference CPU...")
    t0 = time.time()
    with torch.inference_mode():
        out_cpu = torch.sigmoid(model_cpu(tensor_cpu))[0].numpy()
    print(f"CPU Inference Time: {time.time()-t0:.4f}s")

    print("Running inference GPU...")
    # warm up
    with torch.inference_mode():
        _ = torch.sigmoid(model_gpu(tensor_gpu))[0]
    torch.cuda.synchronize()

    t0 = time.time()
    with torch.inference_mode():
        out_gpu = torch.sigmoid(model_gpu(tensor_gpu))[0].cpu().numpy()
    torch.cuda.synchronize()
    print(f"GPU Inference Time: {time.time()-t0:.4f}s")
    
    diff = np.abs(out_cpu - out_gpu)
    print(f"Inference Max Abs Diff: {np.max(diff):.8f}")
    print(f"Inference Mean Abs Diff: {np.mean(diff):.8f}")

    print("Running Grad-CAM CPU...")
    t0 = time.time()
    cam_cpu = original.generate_gradcam_for_class(model_cpu, tensor_cpu, 0)
    print(f"CPU Grad-CAM (1 class) Time: {time.time()-t0:.4f}s")

    print("Running Grad-CAM GPU...")
    t0 = time.time()
    cam_gpu = original.generate_gradcam_for_class(model_gpu, tensor_gpu, 0)
    torch.cuda.synchronize()
    print(f"GPU Grad-CAM (1 class) Time: {time.time()-t0:.4f}s")

    diff_cam = np.abs(cam_cpu - cam_gpu)
    print(f"Grad-CAM Max Abs Diff: {np.max(diff_cam):.8f}")
    print(f"Grad-CAM Mean Abs Diff: {np.mean(diff_cam):.8f}")

if __name__ == "__main__":
    test_equivalence()
