# From reference image to pixel sprite

<a id="fra-referanse-til-sprite"></a>

Choose three features that will remain recognizable at final size. For a microscope icon, these might be the eyepiece, arm and base. Start with the silhouette, then use color to distinguish parts. Crop the subject in an image editor if its background should disappear. The tool reads the alpha channel; an opaque background will remain part of the image.

Set a color limit appropriate to the size; start with 6–12 colors for a small icon. Keep shadows in contiguous regions. Add a small alternating light/dark pixel pattern if two color regions need a softer boundary. Inspect the icon against both light and dark backgrounds.

<a id="bevegelse"></a>
## Animation

Sketch anticipation, movement and return. Decide which parts stay fixed between frames. A walking figure might keep a baseline at the same y-coordinate; a turning pointer needs a fixed center. Use the same canvas size for each frame. Draw moving parts separately if that helps align their joints.

Review frames side by side and play the GIF. Check that spacing between key poses fits the timing and the last frame transitions naturally into the first. Repeating the first frame at the end introduces a pause.

<a id="lokale-kommandoer"></a>
## Local commands

Run these from the skill directory with Python and Pillow. `sprite` scales proportionally, centers the subject and uses opaque or transparent pixels. `sheet` places equal-sized frames from left to right. `gif` loops with an equal per-frame duration rounded to GIF's 10 ms resolution.

```sh
python scripts/pixel_art.py sprite reference.png icon.png --width 32 --height 32 --colors 8
python scripts/pixel_art.py sheet frames.png frame-1.png frame-2.png frame-3.png
python scripts/pixel_art.py gif motion.gif frame-1.png frame-2.png frame-3.png --duration-ms 120
```
