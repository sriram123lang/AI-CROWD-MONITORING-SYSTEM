"""
Emergency diagnostic - Find why detection returns 0
"""
import cv2
import numpy as np
import os

print("="*70)
print("EMERGENCY DIAGNOSTIC - Finding Detection Failure")
print("="*70)

# Load your video
VIDEO_PATH = 'HC.MP4.mp4'
MODEL_PATH = os.environ.get('YOLO_MODEL_PATH', 'models/yolov8m.onnx')
TEST_FRAME = 1187680045  # Your frame number from screenshot

print(f"\nModel: {MODEL_PATH}")
print(f"Video: {VIDEO_PATH}")
print(f"Frame: {TEST_FRAME}")

# Load video
cap = cv2.VideoCapture(VIDEO_PATH)
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
print(f"Total frames in video: {total_frames}")

if TEST_FRAME >= total_frames:
    print(f"\n⚠️  WARNING: Frame {TEST_FRAME} doesn't exist!")
    print(f"Using frame 100 instead...")
    TEST_FRAME = 100

cap.set(cv2.CAP_PROP_POS_FRAMES, TEST_FRAME)
ret, frame = cap.read()
cap.release()

if not ret:
    print("❌ ERROR: Cannot read frame!")
    exit(1)

print(f"Frame loaded: {frame.shape[1]}x{frame.shape[0]}")

# Test 1: Check if frame has content
print("\n" + "="*70)
print("TEST 1: Frame Content Check")
print("="*70)
mean_brightness = np.mean(frame)
print(f"Average brightness: {mean_brightness:.1f}")

if mean_brightness < 10:
    print("❌ Frame is almost black!")
elif mean_brightness > 245:
    print("❌ Frame is almost white!")
else:
    print("✅ Frame has normal content")

# Save frame
cv2.imwrite("diagnostic_frame.jpg", frame)
print("Frame saved: diagnostic_frame.jpg")

# Test 2: Load model and check
print("\n" + "="*70)
print("TEST 2: Model Loading")
print("="*70)

try:
    net = cv2.dnn.readNetFromONNX(MODEL_PATH)
    print("✅ Model loaded successfully")
    
    # Get layer info
    layer_names = net.getLayerNames()
    print(f"Total layers: {len(layer_names)}")
    
    try:
        output_layers = [layer_names[i - 1] for i in net.getUnconnectedOutLayers()]
    except:
        output_layers = net.getUnconnectedOutLayersNames()
    
    if not output_layers:
        output_layers = ['output0']
    
    print(f"Output layers: {output_layers}")
    
except Exception as e:
    print(f"❌ Model loading failed: {e}")
    exit(1)

# Test 3: Run inference and inspect output
print("\n" + "="*70)
print("TEST 3: Inference Test")
print("="*70)

# Prepare input
input_size = 640
img = cv2.resize(frame, (input_size, input_size))
blob = cv2.dnn.blobFromImage(img, 1/255.0, (input_size, input_size),
                             swapRB=True, crop=False)

print(f"Input blob shape: {blob.shape}")

# Forward pass
net.setInput(blob)
outputs = net.forward(output_layers)

print(f"Number of outputs: {len(outputs)}")

if len(outputs) > 0:
    preds = outputs[0]
    print(f"Predictions shape: {preds.shape}")
    print(f"Predictions dtype: {preds.dtype}")
    print(f"Predictions min: {np.min(preds):.4f}")
    print(f"Predictions max: {np.max(preds):.4f}")
    print(f"Predictions mean: {np.mean(preds):.4f}")
else:
    print("❌ No outputs from model!")
    exit(1)

# Test 4: Parse predictions with EXTREME settings
print("\n" + "="*70)
print("TEST 4: Parsing Predictions (EXTREME)")
print("="*70)

# Handle shape
if len(preds.shape) == 3:
    preds = preds[0]
    print(f"Reshaped to: {preds.shape}")

# Transpose if needed
if preds.shape[0] == 84 or (preds.shape[0] < preds.shape[1]):
    preds = preds.T
    print(f"Transposed to: {preds.shape}")

print(f"Final predictions shape: {preds.shape}")
print(f"Expected format: [num_detections, 84]")

# Count detections at different thresholds
thresholds = [0.001, 0.01, 0.05, 0.10, 0.20, 0.30]
orig_h, orig_w = frame.shape[:2]

print(f"\nTesting different confidence thresholds:")
print("-"*70)

for conf_thresh in thresholds:
    person_detections = 0
    all_detections = 0
    
    for pred in preds:
        if len(pred) < 84:
            continue
        
        x_center, y_center, width, height = pred[0:4]
        class_scores = pred[4:84]
        class_id = int(np.argmax(class_scores))
        confidence = float(class_scores[class_id])
        
        all_detections += 1
        
        if class_id == 0 and confidence >= conf_thresh:  # person class
            person_detections += 1
    
    print(f"Threshold {conf_thresh:.3f}: {person_detections:4d} people (of {all_detections} total detections)")

# Test 5: Show top detections
print("\n" + "="*70)
print("TEST 5: Top 10 Detections Details")
print("="*70)

detections_list = []
for pred in preds:
    if len(pred) < 84:
        continue
    
    class_scores = pred[4:84]
    class_id = int(np.argmax(class_scores))
    confidence = float(class_scores[class_id])
    
    detections_list.append({
        'class_id': class_id,
        'confidence': confidence,
        'bbox': pred[0:4]
    })

# Sort by confidence
detections_list.sort(key=lambda x: x['confidence'], reverse=True)

print("Top 10 detections (any class):")
for i, det in enumerate(detections_list[:10]):
    class_name = "PERSON" if det['class_id'] == 0 else f"class_{det['class_id']}"
    print(f"{i+1:2d}. Class: {class_name:15s} Confidence: {det['confidence']:.4f}")

# Test 6: Try with EXTREME low threshold
print("\n" + "="*70)
print("TEST 6: Full Detection with 0.001 Threshold")
print("="*70)

boxes = []
confidences = []
EXTREME_THRESHOLD = 0.001

for pred in preds:
    if len(pred) < 84:
        continue
    
    x_center, y_center, width, height = pred[0:4]
    class_scores = pred[4:84]
    class_id = int(np.argmax(class_scores))
    confidence = float(class_scores[class_id])
    
    if class_id != 0:  # Only person
        continue
    
    if confidence < EXTREME_THRESHOLD:
        continue
    
    # Convert coordinates
    x1 = int((x_center - width / 2) / input_size * orig_w)
    y1 = int((y_center - height / 2) / input_size * orig_h)
    x2 = int((x_center + width / 2) / input_size * orig_w)
    y2 = int((y_center + height / 2) / input_size * orig_h)
    
    x1 = max(0, min(x1, orig_w - 1))
    y1 = max(0, min(y1, orig_h - 1))
    x2 = max(0, min(x2, orig_w - 1))
    y2 = max(0, min(y2, orig_h - 1))
    
    if x2 <= x1 or y2 <= y1:
        continue
    
    boxes.append([x1, y1, x2 - x1, y2 - y1])
    confidences.append(confidence)

print(f"Raw detections (before NMS): {len(boxes)}")

if len(boxes) > 0:
    # Apply NMS
    indices = cv2.dnn.NMSBoxes(boxes, confidences, EXTREME_THRESHOLD, 0.70)
    
    final_count = len(indices) if len(indices) > 0 else 0
    print(f"After NMS: {final_count} people")
    
    if final_count > 0:
        print("✅ DETECTION WORKING!")
        
        # Draw boxes
        result = frame.copy()
        if isinstance(indices, tuple):
            indices = indices[0]
        
        for i in (indices.flatten() if hasattr(indices, 'flatten') else indices):
            x, y, w, h = boxes[i]
            cv2.rectangle(result, (x, y), (x+w, y+h), (0, 255, 0), 2)
            cv2.putText(result, f"{confidences[i]:.2f}", (x, y-5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        cv2.putText(result, f"DETECTED: {final_count} people", (20, 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
        
        cv2.imwrite("diagnostic_result.jpg", result)
        print("Result saved: diagnostic_result.jpg")
    else:
        print("❌ NO DETECTIONS EVEN WITH EXTREME THRESHOLD!")
else:
    print("❌ NO PERSON DETECTIONS FOUND!")

# Summary
print("\n" + "="*70)
print("DIAGNOSTIC SUMMARY")
print("="*70)

if len(boxes) == 0:
    print("\n❌ CRITICAL PROBLEM: Model not detecting people!")
    print("\nPOSSIBLE CAUSES:")
    print("1. Wrong model format or corrupted model file")
    print("2. Model not trained on this type of images")
    print("3. Input preprocessing incorrect")
    print("4. Model expecting different input size")
    print("\nSOLUTIONS TO TRY:")
    print("1. Re-download model:")
    print("   python -c \"from ultralytics import YOLO; YOLO('yolov8m.pt').export(format='onnx')\"")
    print("\n2. Try different model size:")
    print("   python -c \"from ultralytics import YOLO; YOLO('yolov8l.pt').export(format='onnx')\"")
    print("\n3. Verify model with Ultralytics directly:")
    print("   python -c \"from ultralytics import YOLO; model = YOLO('yolov8m.pt'); model('diagnostic_frame.jpg')\"")
elif len(boxes) < 50:
    print(f"\n🟡 LOW DETECTION: Only {len(boxes)} people found")
    print("\nRECOMMENDATIONS:")
    print(f"1. Use threshold 0.001 (currently: 0.01)")
    print(f"2. Upgrade to YOLOv8l or YOLOv8x")
    print(f"3. Enable multi-scale detection")
else:
    print(f"\n✅ GOOD! Found {len(boxes)} people")
    print("\nThe detection IS working!")
    print("Problem might be in your app.py configuration.")

print("\nFiles created:")
print("  - diagnostic_frame.jpg (input frame)")
if len(boxes) > 0:
    print("  - diagnostic_result.jpg (with boxes)")