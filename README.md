# ComfyUI Smart Sharp

A simple, intelligent image sharpening node for ComfyUI that automatically adjusts sharpening strength based on your image content.

## What Does It Do?

**Smart Sharp** enhances image details and edges. It analyzes each image and automatically determines the optimal sharpening amount:
- Low-detail images (soft/blurry) → More sharpening
- High-detail images (already sharp) → Less sharpening to avoid artifacts

## Installation

1. Navigate to your ComfyUI `custom_nodes` folder:
   ```bash
   cd ComfyUI/custom_nodes/
   ```

2. Clone this repository:
   ```bash
   git clone https://github.com/jetjodh/comfyui_sharp.git
   ```

3. Restart ComfyUI

## How to Use

1. Search for **"Smart Sharp"** in the node menu under `image/postprocessing`
2. Connect your image output to the node's `image` input
3. That's it! The node automatically handles everything else

### Optional: Lab Space Mode

Toggle the `use_lab_space` checkbox for images with vibrant colors or fine details:

- **OFF (default):** Sharpens all color channels. Fast and works well for most images.
- **ON:** Sharpens only brightness, not colors. Prevents color fringing and artifacts on edges.

**When to enable Lab Space:**
- Images with strong color contrasts (red/blue edges, colorful graphics)
- When you have halos around edges
- Product photography or images with saturated colors

**When to keep it off:**
- Most natural photos
- Grayscale images

## Technical Details

Uses an adaptive unsharp mask technique:
- Applies Gaussian blur to detect edges
- Extracts high-frequency details
- Adds detail back with per-image adaptive strength (0.4x to 1.8x)
- Optional YCbCr color space processing for luminance-only sharpening

## License

MIT License - feel free to use and modify!

