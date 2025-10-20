# Saving costs by local classification of food plates

Food plate recognition - that's actually a well-solved problem with local models! Here are your best options:

**1. CLIP (OpenAI) - Recommended**
```python
from transformers import CLIPProcessor, CLIPModel
from PIL import Image

model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")

# Zero-shot classification
image = Image.open("photo.jpg")
labels = ["a plate of food", "empty plate", "table setting", "not food"]

inputs = processor(text=labels, images=image, return_tensors="pt", padding=True)
outputs = model(**inputs)
logits = outputs.logits_per_image
probs = logits.softmax(dim=1)
```

**Pros:** Fast, no training needed, excellent for "is this a plate of food?" binary decisions
**Speed:** ~50-100ms per image on CPU, <10ms on GPU

**2. MobileNet or EfficientNet (Pre-trained on ImageNet)**
```python
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.preprocessing import image
import numpy as np

model = MobileNetV2(weights='imagenet')
# ImageNet has many food categories built-in
```

**Pros:** Very fast, tiny model size (~14MB for MobileNetV2)
**Cons:** Limited to ImageNet's 1000 categories (but includes ~100 food types)

**3. Food-specific models:**

- **Food-101** (ETH Zurich dataset): Pre-trained models available
- **Nutrition5k**: More specialized

```python
# Using timm library
import timm
model = timm.create_model('efficientnet_b0', pretrained=True, num_classes=101)
# Load Food-101 weights
```

**4. Simple heuristic pre-filter (fastest):**

Before running ANY model, filter by:
- Image dimensions (plates usually have decent resolution)
- Color distribution (food images have warmer tones, saturation)
- Edge detection density (plates have specific patterns)

```python
def quick_filter(img_path):
    img = cv2.imread(img_path)
    
    # Check saturation
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    saturation = hsv[:,:,1].mean()
    
    # Check for circular shapes (plates)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1, 20)
    
    return saturation > 40 and circles is not None
```

**My Recommendation:**

**Two-stage approach:**
1. **Stage 1** (all images): Quick CV2-based heuristic filter (~1ms/image)
2. **Stage 2** (filtered set): CLIP for classification (~50ms/image)

This could give you:
- 90%+ rejection of obvious non-food images in stage 1
- High-quality classification in stage 2
- No API costs
- Fast enough for real-time processing

**Cost comparison:**
- API (GPT-4V): ~$0.01-0.03 per image
- Local CLIP: Free, $0 after initial setup
- Processing 10K images: $100-300 vs $0

Would you like code for the two-stage pipeline?


# Adding Restaurant Images:

**Visual signatures:**
- **Exteriors**: Strong horizontal/vertical lines (buildings), sky regions, signage, streetscape
- **Interiors**: Perspective lines (tables receding), lighting patterns, repeated elements (chairs, tables), distinct depth of field
- **Both**: High contrast, architectural elements, complex edge density

**Multi-category Classification Approach:**

**Option 1: CLIP with multiple labels (easiest)**
```python
labels = [
    "a plate of food on a table",
    "restaurant interior with tables and chairs", 
    "restaurant exterior storefront",
    "restaurant dining room",
    "building facade with restaurant",
    "not a restaurant"
]

# CLIP handles all categories at once
probs = classify_with_clip(image, labels)
category = labels[probs.argmax()]
```

**Option 2: Hierarchical classification (more accurate)**

```python
def classify_restaurant_image(img_path):
    img = cv2.imread(img_path)
    
    # Stage 1: Quick feature extraction
    features = extract_features(img)
    
    # Stage 2: Decision tree
    if features['has_plate'] and features['circular_objects']:
        return "food_plate"
    elif features['architectural_lines'] > threshold:
        if features['sky_region'] or features['outdoor_lighting']:
            return "exterior"
        elif features['perspective_depth'] and features['indoor_lighting']:
            return "interior"
    
    return "other"

def extract_features(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Detect lines (architectural features)
    edges = cv2.Canny(gray, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=100)
    
    # Detect sky (blue regions in upper portion)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    sky_region = detect_sky(hsv, img.shape)
    
    # Circular objects (plates, lights)
    circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1, 20)
    
    # Lighting analysis
    lighting = analyze_lighting(img)
    
    return {
        'architectural_lines': len(lines) if lines is not None else 0,
        'sky_region': sky_region,
        'has_plate': circles is not None and len(circles[0]) > 0,
        'circular_objects': len(circles[0]) if circles is not None else 0,
        'outdoor_lighting': lighting['outdoor_score'],
        'indoor_lighting': lighting['indoor_score'],
        'perspective_depth': calculate_perspective(lines)
    }
```

**Option 3: CLIP + specialized classifiers (best accuracy)**

```python
# Two-stage classification
stage1_labels = ["restaurant scene", "food plate", "other"]
category = clip_classify(img, stage1_labels)

if category == "restaurant scene":
    # More detailed classification
    stage2_labels = [
        "restaurant interior dining area",
        "restaurant exterior building",
        "restaurant bar or counter"
    ]
    subcategory = clip_classify(img, stage2_labels)
```

**Feature Detection for Restaurant Scenes:**

```python
def analyze_restaurant_features(img):
    """Extract features specific to restaurant photography"""
    
    # 1. Edge complexity (restaurants have high detail)
    edges = cv2.Canny(gray, 50, 150)
    edge_density = np.sum(edges > 0) / edges.size
    
    # 2. Vanishing point detection (interior perspective)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, 50)
    vanishing_point = find_vanishing_point(lines)
    has_perspective = vanishing_point is not None
    
    # 3. Lighting patterns
    # Interiors: concentrated light sources, shadows
    # Exteriors: more uniform, natural light
    lighting_variance = analyze_lighting_variance(img)
    
    # 4. Color palette
    # Interiors: warm tones, controlled lighting
    # Exteriors: more color variation, cooler tones
    color_temperature = analyze_color_temperature(img)
    
    # 5. Vertical vs horizontal dominance
    # Exteriors: strong verticals (buildings)
    # Interiors: more horizontals (tables, floors)
    orientation = analyze_line_orientation(lines)
    
    return {
        'edge_density': edge_density,
        'has_perspective': has_perspective,
        'lighting_variance': lighting_variance,
        'color_temp': color_temperature,
        'vertical_bias': orientation['vertical'] > orientation['horizontal']
    }
```

**Recommended Pipeline:**

```python
def categorize_image(img_path):
    img = cv2.imread(img_path)
    
    # Quick pre-filter
    if not is_restaurant_related(img):
        return "skip"
    
    # CLIP for primary categorization
    categories = [
        "a plate of food",
        "restaurant interior",
        "restaurant exterior",
        "other"
    ]
    
    probs = clip_classify(img, categories)
    primary = categories[probs.argmax()]
    confidence = probs.max()
    
    # If low confidence, use CV features as tiebreaker
    if confidence < 0.6:
        features = analyze_restaurant_features(img)
        primary = refine_with_features(primary, features)
    
    return primary, confidence
```

**Performance:**
- CV2 feature extraction: ~10-20ms per image
- CLIP classification: ~50ms per image  
- Total: ~70ms per image (14 images/second)

**Accuracy tips:**
- CLIP works surprisingly well with descriptive labels
- Adding context helps: "interior of a restaurant with tables" vs just "interior"
- For edge cases, combine CLIP confidence with CV2 features

Want me to flesh out the complete three-category classifier with the feature extraction code?