from .free import FreeImageModel


def get_image_model(model_name: str):
    """
    Return the image generator for a model name.
    "free ..." models need no key; DALL-E / gpt-image models need OPENAI_API_KEY in .env.
    """
    name = (model_name or "").lower()
    if name.startswith("free"):
        return FreeImageModel(name)

    import config
    if not config.OPENAI_API_KEY:
        raise RuntimeError(f"'{model_name}' needs OPENAI_API_KEY in .env — or choose a free image model.")
    from openai import OpenAI
    from .dalle import Dalle3Model, Dalle2Model
    from .custom_gpt import CustomGptModel
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    if "dall-e-3" in name:
        return Dalle3Model(model_name, client)
    if "dall-e-2" in name:
        return Dalle2Model(model_name, client)
    return CustomGptModel(model_name, client)
