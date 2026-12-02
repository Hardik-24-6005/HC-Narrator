from .base import BaseImageModel

class Dalle3Model(BaseImageModel):
    """Implementation for officially supported DALL-E 3, uses quality and style."""
    
    def get_supported_size(self, aspect_ratio: str) -> str:
        # Standard sizes for DALL-E 3
        if aspect_ratio == "16:9":
            return "1792x1024"
        elif aspect_ratio == "9:16":
            return "1024x1792"
        else:
            return "1024x1024"

    def generate_image_data(self, prompt: str, size: str, **kwargs) -> object:
        quality = kwargs.get("quality", "standard")
        
        response = self.client.images.generate(
            model=self.model_name,
            prompt=prompt,
            size=size,
            quality=quality,
            style="natural",
            n=1
        )
        
        revised = response.data[0].revised_prompt
        if revised and revised != prompt:
            print(f"    [notice] DALL-E revised prompt: {revised[:120]}...")
            
        return response.data[0]

class Dalle2Model(BaseImageModel):
    """Implementation for officially supported DALL-E 2, has strict size limitations."""
    
    def get_supported_size(self, aspect_ratio: str) -> str:
        # DALL-E 2 only supports square sizes, so we map everything to square.
        return "1024x1024"

    def generate_image_data(self, prompt: str, size: str, **kwargs) -> object:
        response = self.client.images.generate(
            model=self.model_name,
            prompt=prompt,
            size=size,
            n=1
        )
        return response.data[0]
