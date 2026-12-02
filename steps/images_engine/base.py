import os
import requests
import config

class BaseImageModel:
    """
    Abstract base class for all image generation models.
    Handles common prompt preparation, image downloading, and defining interface for size mapping.
    """
    
    def __init__(self, model_name: str, client):
        self.model_name = model_name
        self.client = client
        
        # Common realism hint shared by models that accept long prompts
        self.system_prompt_enhancement = " (Highly detailed, photorealistic, cinematic lighting.)"

    def get_supported_size(self, aspect_ratio: str) -> str:
        """Return the closest supported resolution string for the given aspect ratio (e.g., '16:9', '9:16', '1:1')."""
        raise NotImplementedError("Subclasses must define supported sizes per aspect ratio.")

    def build_prompt(self, user_prompt: str) -> str:
        """Combine common base style and enhancements with user's prompt."""
        prompt = config.IMAGE_STYLE_PREFIX + user_prompt + self.system_prompt_enhancement
        if len(prompt) > 3900:
            prompt = prompt[:3900]
        return prompt

    def generate_image_data(self, prompt: str, size: str, **kwargs) -> object:
        """Make the strict API call to get the image data object."""
        raise NotImplementedError("Subclasses must call the API and return an image data object (containing url or b64_json).")

    def save_image(self, image_data: object, dest_path: str):
        """Standardized image saver (supports URL downloading or base64 decoding)."""
        import base64
        
        if getattr(image_data, 'b64_json', None):
            with open(dest_path, "wb") as f:
                f.write(base64.b64decode(image_data.b64_json))
        elif getattr(image_data, 'url', None):
            response = requests.get(image_data.url, timeout=60)
            response.raise_for_status()
            with open(dest_path, "wb") as f:
                f.write(response.content)
        else:
            raise ValueError(f"No valid image data (url or b64_json) found in response: {image_data}")

    def generate_and_save(self, section: dict, output_dir: str, aspect_ratio: str, **kwargs) -> dict:
        """Main lifecycle block for a single section."""
        n = section["section_number"]
        img_path = os.path.join(output_dir, f"image_{n:02d}.png")

        if os.path.exists(img_path):
            print(f"  ✓ [image {n}] already exists.")
            return {**section, "image_path": img_path}

        print(f"  → [image {n}] Generating via {self.model_name}...")

        prompt = self.build_prompt(section["image_prompt"])
        size = self.get_supported_size(aspect_ratio)

        try:
            image_data = self.generate_image_data(prompt, size, **kwargs)
            self.save_image(image_data, img_path)
            print(f"  ✓ [image {n}] Saved.")
            return {**section, "image_path": img_path}
        except Exception as e:
            print(f"  ❌ [image {n}] Failed ({self.model_name}): {str(e)}")
            return {**section, "image_path": None, "error": str(e)}
