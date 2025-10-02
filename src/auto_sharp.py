import comfy.model_management
import torch
import torch.nn.functional as F


class SmartSharp:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "image": ("IMAGE",),
            },
            "optional": {
                "use_lab_space": ("BOOLEAN", {"default": False}),
            },
        }

    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "auto_sharpen"

    CATEGORY = "image/postprocessing"

    def rgb_to_ycbcr(self, rgb: torch.Tensor) -> torch.Tensor:
        """Convert RGB to YCbCr color space.
        
        Args:
            rgb: Tensor of shape (B, C=3, H, W) with values in [0, 1]
        
        Returns:
            YCbCr tensor of shape (B, 3, H, W)
        """
        r, g, b = rgb[:, 0:1, :, :], rgb[:, 1:2, :, :], rgb[:, 2:3, :, :]
        
        y = 0.299 * r + 0.587 * g + 0.114 * b
        cb = -0.168736 * r - 0.331264 * g + 0.5 * b + 0.5
        cr = 0.5 * r - 0.418688 * g - 0.081312 * b + 0.5
        
        return torch.cat([y, cb, cr], dim=1)
    
    def ycbcr_to_rgb(self, ycbcr: torch.Tensor) -> torch.Tensor:
        """Convert YCbCr to RGB color space.
        
        Args:
            ycbcr: Tensor of shape (B, 3, H, W)
        
        Returns:
            RGB tensor of shape (B, C=3, H, W) with values in [0, 1]
        """
        y, cb, cr = ycbcr[:, 0:1, :, :], ycbcr[:, 1:2, :, :], ycbcr[:, 2:3, :, :]
        
        r = y + 1.402 * (cr - 0.5)
        g = y - 0.344136 * (cb - 0.5) - 0.714136 * (cr - 0.5)
        b = y + 1.772 * (cb - 0.5)
        
        return torch.cat([r, g, b], dim=1)

    def auto_sharpen(self, image: torch.Tensor, use_lab_space: bool = False):
        """Adaptive sharpening using unsharp mask with optional luminance processing.

        1. Optionally convert to YCbCr and sharpen only luminance channel
        2. Apply Gaussian blur to create low-pass version
        3. Subtract to get high-pass detail
        4. Add scaled detail back to original
        5. Adapt strength per-image based on image statistics
        
        Args:
            image: Input image tensor of shape (B, H, W, C)
            use_lab_space: If True, sharpen only luminance channel (prevents color artifacts)
        """
        device = comfy.model_management.get_torch_device()
        image = image.to(device)

        _, __, ___, channels = image.shape

        # Convert to (B, C, H, W) for processing
        x = image.permute(0, 3, 1, 2)
        
        # Convert to YCbCr if luminance mode is enabled
        if use_lab_space and channels == 3:
            x = self.rgb_to_ycbcr(x)
            # Only process Y channel
            y_channel = x[:, 0:1, :, :]
            process_channels = 1
        else:
            y_channel = x
            process_channels = channels

        # Create a simple 5x5 Gaussian blur kernel (normalized)
        blur_kernel = (
            torch.tensor(
                [
                    [1, 4, 6, 4, 1],
                    [4, 16, 24, 16, 4],
                    [6, 24, 36, 24, 6],
                    [4, 16, 24, 16, 4],
                    [1, 4, 6, 4, 1],
                ],
                device=device,
                dtype=y_channel.dtype,
            )
            / 256.0
        )

        # Expand kernel for processing channels (depthwise convolution)
        blur_kernel = blur_kernel.view(1, 1, 5, 5).repeat(process_channels, 1, 1, 1)

        # Apply blur with reflection padding
        blurred = F.conv2d(
            F.pad(y_channel, (2, 2, 2, 2), mode="reflect"),
            blur_kernel,
            groups=process_channels,
        )

        # High-pass detail = original - blurred
        detail = y_channel - blurred

        # Estimate image detail content using standard deviation per image
        # Images with more detail get less sharpening to avoid artifacts
        detail_magnitude = torch.std(detail, dim=(1, 2, 3), keepdim=True)

        # Adaptive sharpening strength
        # Low detail images get more sharpening, high detail images get less
        base_strength = 1.0
        adaptive_factor = torch.clamp(0.05 / (detail_magnitude + 0.01), 0.4, 1.8)
        strength = base_strength * adaptive_factor

        # Apply sharpening: original + strength * detail
        sharpened = y_channel + strength * detail

        # Reconstruct image based on mode
        if use_lab_space and channels == 3:
            # Replace Y channel with sharpened version, keep Cb and Cr unchanged
            x[:, 0:1, :, :] = sharpened
            # Convert back to RGB
            result = self.ycbcr_to_rgb(x)
        else:
            result = sharpened

        # Convert back to (B, H, W, C) and clamp to valid range
        result = result.permute(0, 2, 3, 1)
        result = torch.clamp(result, 0.0, 1.0)

        return (result.to(comfy.model_management.intermediate_device()),)

NODE_CLASS_MAPPINGS = {
    "SmartSharp": SmartSharp,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SmartSharp": "Smart Sharp",
}