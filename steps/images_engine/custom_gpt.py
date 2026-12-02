from .base import BaseImageModel

class CustomGptModel(BaseImageModel):
    """
    Implementation for alternative models (gpt-image-1.5, etc.) where they act like standard
    models but have more restricted aspect ratio support, and do not accept styles.
    """
    
    def __init__(self, model_name, client):
        super().__init__(model_name, client)
        # Often custom endpoints don't need heavy real-world faces prompt 
        # or they handle it differently. We strip the extra strict instruction from base
        self.system_prompt_enhancement = ""

    def get_supported_size(self, aspect_ratio: str) -> str:
        # Custom GPT-image models typically don't support 1024x1792. Remap for 9:16 and 16:9
        if aspect_ratio == "16:9":
            return "1536x1024"
        elif aspect_ratio == "9:16":
            return "1024x1536" 
        else:
            return "1024x1024"

    def generate_image_data(self, prompt: str, size: str, **kwargs) -> object:
        
        response = self.client.images.generate(
            model=self.model_name,
            prompt=prompt,
            size=size,
            n=1
        )
        
        img_data = response.data[0]
        if not getattr(img_data, 'url', None) and not getattr(img_data, 'b64_json', None):
            raise ValueError(f"Invalid data returned by model. Response dump: {response.data}")
            
        return img_data
