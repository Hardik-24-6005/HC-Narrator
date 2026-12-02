import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import config
from .factory import get_image_model

def generate_images(sections: list[dict], run_dir: str, model: str = None, aspect_ratio: str = "16:9", quality: str = None) -> list[dict]:
    """
    Generate images for all sections in parallel (free engine or OpenAI models).
    Delegates to the appropriate ImageModel class based on the model string.
    """
    
    # Defaults resolving
    model = model or getattr(config, "IMAGE_MODEL", "dall-e-3")
    quality = quality or getattr(config, "IMAGE_QUALITY", "standard")
    
    images_dir = os.path.join(run_dir, config.IMAGES_SUBDIR)
    os.makedirs(images_dir, exist_ok=True)

    image_model_instance = get_image_model(model)

    print(f"\n[Step 3] Generating {len(sections)} images (Model: {model})...")

    results = [None] * len(sections)

    kwargs = {}
    if quality:
        kwargs["quality"] = quality

    with ThreadPoolExecutor(max_workers=config.IMAGE_CONCURRENT) as executor:
        future_to_idx = {}
        for i, s in enumerate(sections):
            # We pass aspect_ratio down directly so the model can choose its best size
            future = executor.submit(image_model_instance.generate_and_save, s, images_dir, aspect_ratio, **kwargs)
            future_to_idx[future] = i
            
        for future in as_completed(future_to_idx):
            idx = future_to_idx[future]
            results[idx] = future.result()

    return results
