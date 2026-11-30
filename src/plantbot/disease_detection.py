import os
import torch
import torch.nn.functional as F
import numpy as np
import cv2
from PIL import Image
from transformers import MobileNetV2ImageProcessor, AutoModelForImageClassification

# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------
MODEL_NAME = "linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification"
PROCESSOR_NAME = "google/mobilenet_v2_1.0_224"

# ---------------------------------------------------------
# 1. Grad-CAM Interpretation Engine
# ---------------------------------------------------------
class GradCAM:
    def __init__(self, model, target_layer):
        self.model = model
        self.target_layer = target_layer
        self.gradients = None
        self.activations = None
        
        self.target_layer.register_forward_hook(self._forward_hook)
        self.target_layer.register_full_backward_hook(self._backward_hook)

    def _forward_hook(self, module, input, output):
        self.activations = output

    def _backward_hook(self, module, grad_input, grad_output):
        self.gradients = grad_output[0]

    def generate_heatmap(self, inputs, target_class_idx):
        self.model.zero_grad()
        output = self.model(**inputs)
        logits = output.logits
        
        target_score = logits[0, target_class_idx]
        target_score.backward(retain_graph=True)
        
        pooled_gradients = torch.mean(self.gradients, dim=[0, 2, 3])
        activations = self.activations[0]
        
        for i in range(activations.size(0)):
            activations[i, :, :] *= pooled_gradients[i]
            
        heatmap = torch.mean(activations, dim=0).squeeze().detach().cpu().numpy()
        heatmap = np.maximum(heatmap, 0)
        
        max_val = np.max(heatmap)
        if max_val > 0:
            heatmap /= max_val
            
        return heatmap

# ---------------------------------------------------------
# 2. Dynamic Layer Resolver & Model Loader
# ---------------------------------------------------------
def get_last_conv_layer(model):
    for module in reversed(list(model.modules())):
        if isinstance(module, torch.nn.Conv2d):
            return module
    raise ValueError("No Conv2d layer found in the loaded model.")

def load_model_and_cam():
    processor = MobileNetV2ImageProcessor.from_pretrained(PROCESSOR_NAME)
    model = AutoModelForImageClassification.from_pretrained(MODEL_NAME)
    model.eval()

    # Dynamically select the last convolutional layer
    target_layer = get_last_conv_layer(model)
    cam_engine = GradCAM(model, target_layer)
    return processor, model, cam_engine

# ---------------------------------------------------------
# 3. Foliar Indices & Color Calculations
# ---------------------------------------------------------
def compute_foliar_indices(rgb_img_np):
    hsv = cv2.cvtColor(rgb_img_np, cv2.COLOR_RGB2HSV)
    green_mask = cv2.inRange(hsv, np.array([22, 35, 35]), np.array([90, 255, 255]))
    green_pixels = np.count_nonzero(green_mask)
    total_pixels = green_mask.size
    green_pct = float((green_pixels / total_pixels) * 100.0)

    img_float = rgb_img_np.astype(np.float32) / 255.0
    sum_rgb = img_float[:, :, 0] + img_float[:, :, 1] + img_float[:, :, 2] + 1e-6
    r = img_float[:, :, 0] / sum_rgb
    g = img_float[:, :, 1] / sum_rgb
    b = img_float[:, :, 2] / sum_rgb
    
    exg = (2.0 * g) - r - b
    avg_exg = float(np.mean(exg[green_mask > 0])) if green_pixels > 0 else float(np.mean(exg))
        
    return green_pct, avg_exg, green_mask

# ---------------------------------------------------------
# 4. Diagnostic Pipeline
# ---------------------------------------------------------
def run_full_diagnosis(image_input, processor, model, cam_engine, *args, conf_threshold=0.0, **kwargs):
    if isinstance(image_input, Image.Image):
        pil_img = image_input.convert("RGB")
    else:
        pil_img = Image.fromarray(image_input).convert("RGB")
        
    resized_pil = pil_img.resize((224, 224))
    resized_np = np.array(resized_pil)

    green_pct, avg_exg, mask = compute_foliar_indices(resized_np)

    inputs = processor(images=resized_pil, return_tensors="pt")
    with torch.no_grad():
        outputs = model(**inputs)
        probs = F.softmax(outputs.logits, dim=-1)[0]

    top_indices = torch.argsort(probs, descending=True)[:3]
    predictions = []
    for idx in top_indices:
        idx_item = idx.item()
        score = probs[idx_item].item()
        predictions.append({
            "label": model.config.id2label[idx_item],
            "score": score,
            "confidence": score * 100.0
        })

    if conf_threshold > 0.0:
        filtered = [p for p in predictions if p["score"] >= conf_threshold]
        if filtered:
            predictions = filtered

    top_idx = int(top_indices[0].item())
    raw_cam = cam_engine.generate_heatmap(inputs, top_idx)
    
    cam_resized = cv2.resize(raw_cam, (224, 224))
    heatmap_colored = cv2.applyColorMap(np.uint8(255 * cam_resized), cv2.COLORMAP_JET)
    heatmap_colored = cv2.cvtColor(heatmap_colored, cv2.COLOR_BGR2RGB)
    
    overlay = np.uint8(resized_np * 0.6 + heatmap_colored * 0.4)

    return {
        "predictions": predictions,
        "green_pct": green_pct,
        "avg_exg": avg_exg,
        "resized_orig": resized_np,
        "mask": mask,
        "overlay": overlay
    }

# ---------------------------------------------------------
# 5. Agronomical Remedies
# ---------------------------------------------------------
BASE_REMEDIES = {
    "tomato late blight": "Excise and incinerate infected leaves immediately. Spray copper-based fungicides or chlorothalonil, transition strictly to drip irrigation, and avoid leaf moisture.",
    "tomato early blight": "Prune lower leaves showing target-like concentric rings up to 30 cm from ground level. Apply copper octanoate or mancozeb and mulch root beds to stop rain-splash.",
    "tomato leaf mold": "Ventilate the growing area to drop relative humidity below 80%. Thin dense interior branches and spray Bacillus subtilis or copper protectants.",
    "tomato septoria leaf spot": "Remove spotted lower foliage immediately. Disinfect pruning shears between cuts and spray broad-spectrum copper fungicides or neem oil.",
    "tomato spider mites": "Rinse abaxial (underside) leaf surfaces with insecticidal soap or 1.5% neem oil. Raise canopy humidity above 60% to suppress mite reproduction.",
    "tomato yellow leaf curl virus": "Rogue out and destroy infected stunted plants immediately to prevent transmission. Deploy yellow sticky traps and spray neem oil to control whitefly vectors.",
    "tomato mosaic virus": "Remove infected specimens immediately; no chemical cure exists. Sterilize all tools in a 10% bleach solution and wash hands before handling healthy plants.",
    "tomato bacterial spot": "Apply a copper bactericide mixed with mancozeb. Cease overhead watering and avoid touching plants while foliage is wet.",
    "potato early blight": "Prune affected leaves, ensure balanced nitrogen/potassium soil fertility, and apply chlorothalonil or protectant copper sprays every 7–10 days.",
    "potato late blight": "Remove and bag infected stems immediately. Hill soil firmly over tubers to protect against spore wash, and apply systemic oomycete protectants.",
    "apple scab": "Rake and destroy fallen leaves to break spore life cycles. Apply preventative sulfur or captan sprays ahead of damp, rainy periods.",
    "grape black rot": "Prune out mummified berries and infected shoots. Trellis vines to maximize sunlight exposure and apply myclobutanil or mancozeb sprays."
}

def get_remedy(label_str: str) -> str:
    norm = label_str.lower().replace("___", " ").replace("_", " ").strip()
    if "healthy" in norm:
        return "Foliar structure is vigorous and healthy. Maintain current irrigation, balanced fertilizer, and microclimate controls."
    for key, text in BASE_REMEDIES.items():
        if key in norm or all(token in norm for token in key.split()):
            return text
    return "Localized foliar stress detected. Isolate the specimen, trim dead or chlorotic tissue with sanitized shears, and apply an organic neem oil protectant."
