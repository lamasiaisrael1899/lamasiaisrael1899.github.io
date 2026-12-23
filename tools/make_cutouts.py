"""Cut each player's photo out of its background, for the top of his page (build_profile in build.py).

    python tools/make_cutouts.py [player-id ...]

Reads the first photo of every player in data/players.json, and for one that has no cut-out yet writes
assets/players/<folder>/<photo>-cut.webp and its line in data/cutouts.json. Only the background is taken away: the player's own
pixels are the photo's. A photo with no cut-out is still shown (its edges fade in the stylesheet), so this may run later.
The mask is by BiRefNet's portrait model (about 20 seconds a photo, 8 GB of memory); then the old background's colour is taken out
of the hair and the edges, so no halo is left. Look at every new cut-out before publishing: "skip": true in data/cutouts.json keeps a bad one off.
Needs: pip install onnxruntime pillow pymatting, and the model (URL below) at the path in CUTOUT_MODEL."""
import contextlib
import io
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/cutouts.json"
MODEL_URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-portrait-epoch_150.onnx"
MODEL = Path(os.environ.get("CUTOUT_MODEL", "BiRefNet-portrait-epoch_150.onnx"))


def load():
    import onnxruntime as ort
    o = ort.SessionOptions()
    o.enable_cpu_mem_arena = o.enable_mem_pattern = False   # with them on, the second photo runs out of memory
    return ort.InferenceSession(str(MODEL), o, providers=["CPUExecutionProvider"])


def mask(im, session):
    """How much of each pixel is the player (0 to 1)."""
    import numpy as np
    from PIL import Image
    x = np.asarray(im.resize((1024, 1024), Image.LANCZOS)).astype("float32") / 255
    x = ((x - [.485, .456, .406]) / [.229, .224, .225]).astype("float32").transpose(2, 0, 1)[None]
    y = 1 / (1 + np.exp(-session.run(None, {session.get_inputs()[0].name: x})[-1][0, 0]))
    return np.asarray(Image.fromarray((y * 255).astype("uint8")).resize(im.size, Image.LANCZOS)) / 255


def largest(a):
    """Only the player: bits that do not touch him (someone behind, a logo) go."""
    import cv2
    import numpy as np
    n, lab, stats, _ = cv2.connectedComponentsWithStats((a > .35).astype("uint8"), connectivity=8)
    if n < 3:
        return a
    main = 1 + int(np.argmax(stats[1:, 4]))
    near = cv2.dilate((lab == main).astype("uint8"), np.ones((15, 15), "uint8"))
    return a * near


def cut_out(im, a):
    """The player on nothing. Inside him the pixels are the photo's own; only at the edge is the background's colour taken out."""
    import numpy as np
    from PIL import Image
    from pymatting import estimate_foreground_ml
    x = np.asarray(im) / 255
    a = np.clip((largest(a) - .04) / .92, 0, 1)
    f = np.where((a > .985)[..., None], x, np.clip(estimate_foreground_ml(x, a), 0, 1))
    return Image.fromarray((np.dstack([f, a]) * 255).round().astype("uint8"), "RGBA")


def finish(cut, src):
    """Trim the empty margins, note which sides the body is cut at (they fade on the page), save, and return the photo's record."""
    import numpy as np
    a = np.asarray(cut.getchannel("A"))
    ys, xs = np.where(a > 24)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    h, w = a.shape
    tall = lambda col: (a[:, col] > 128).sum() > h * .035
    edges = ("l" if x0 <= 2 and tall(1) else "") + ("r" if x1 >= w - 2 and tall(w - 2) else "")
    cut = cut.crop((int(x0), int(y0), int(x1), int(y1)))
    dst = Path(src).with_name(Path(src).stem + "-cut.webp").as_posix()
    cut.save(ROOT / dst, "WEBP", quality=86, alpha_quality=92, method=6)
    return {"src": dst, "w": cut.width, "h": cut.height, "edges": edges}


def photos():
    """(player id, his first photo), as his page shows it."""
    src = (ROOT / "build.py").read_text(encoding="utf-8")
    ns = {"__name__": "cutouts", "__file__": str(ROOT / "build.py")}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(src[:src.rfind("\nif __name__")], "build.py", "exec"), ns)
    return [(x["id"], ns["PHOTOS"][k][0]["src"]) for x in ns["PDB"] if (k := ns["player_photo_key"](x))]


if __name__ == "__main__":
    from PIL import Image, ImageOps
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    only, session = set(sys.argv[1:]), None
    for pid, src in photos():
        if (pid not in only) if only else (src in done):
            continue
        if not MODEL.exists():
            sys.exit(f"The model is not at {MODEL}: download it from {MODEL_URL}")
        session = session or load()
        im = ImageOps.exif_transpose(Image.open(ROOT / src)).convert("RGB")
        done[src] = finish(cut_out(im, mask(im, session)), src)
        print(pid, done[src]["w"], "x", done[src]["h"])
        OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
