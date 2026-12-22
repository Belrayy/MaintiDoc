import json

import torch

from maintidoc.config import resolve_device, settings

result = {
    "cuda_available": torch.cuda.is_available(),
    "device_count": torch.cuda.device_count(),
    "configured_device": settings.maintidoc_device,
    "resolved_device": resolve_device(settings.maintidoc_device),
}
if torch.cuda.is_available():
    result["gpu_name"] = torch.cuda.get_device_name(0)
print(json.dumps(result, ensure_ascii=False, indent=2))
