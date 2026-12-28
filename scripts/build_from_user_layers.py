import base64
import io
import math
import os
import xml.etree.ElementTree as ET
import cv2
import numpy as np
from PIL import Image

PROJECT = "/Users/tiann/Projects/superman-themes"
FIG1 = os.path.join(PROJECT, "图1")
FIG2 = os.path.join(PROJECT, "图2")
PLUGIN_ASSETS = os.path.join(PROJECT, "plugin", "assets")
LIVE_ASSETS = os.path.expanduser("~/.gemini/config/plugins/superman-themes/assets")
LIMIT_BYTES = 512 * 1024


def fbm_noise(h: int, w: int, octaves=5, seed=0, tile_x=True, scale_x=1.0, scale_y=1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for o in range(octaves):
        freq = 2 ** o
        gh = max(2, int(round(4 * freq * scale_y)))
        gw = max(2, int(round(4 * freq * scale_x)))
        grid = rng.random((gh, gw), dtype=np.float32)
        if tile_x:
            pad = np.concatenate([grid[:, -1:], grid, grid[:, :1]], axis=1)
            up = cv2.resize(pad, (w + int(round(2 * w / gw)), h), interpolation=cv2.INTER_CUBIC)
            off = int(round(w / gw))
            layer = up[:, off:off + w]
        else:
            layer = cv2.resize(grid, (w, h), interpolation=cv2.INTER_CUBIC)
        acc += layer * amp
        norm += amp
        amp *= 0.52
    acc /= max(norm, 1e-6)
    return np.clip((acc - acc.min()) / (acc.max() - acc.min() + 1e-6), 0.0, 1.0)


def jpeg_b64_pil(im: Image.Image, quality: int, subsampling: int = 0) -> str:
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=quality, subsampling=subsampling, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def webp_b64_pil(im: Image.Image, quality: int) -> str:
    buf = io.BytesIO()
    im.convert("RGBA").save(buf, format="WEBP", quality=quality, method=6)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def crop_rgba_tight(path: str, scale: float, pad: int = 4):
    im = Image.open(path).convert("RGBA")
    arr = np.asarray(im)
    ys, xs = np.where(arr[:, :, 3] > 8)
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(im.size[0], int(xs.max()) + 1 + pad)
    y1 = min(im.size[1], int(ys.max()) + 1 + pad)
    cropped = im.crop((x0, y0, x1, y1))
    if abs(scale - 1.0) > 1e-4:
        nw = max(1, int(round(cropped.size[0] * scale)))
        nh = max(1, int(round(cropped.size[1] * scale)))
        cropped = cropped.resize((nw, nh), Image.LANCZOS)
    return cropped, (x0 * scale, y0 * scale, cropped.size[0], cropped.size[1])


def clean_bottom_right_watermark(im: Image.Image) -> Image.Image:
    arr = np.asarray(im.convert("RGB")).astype(np.float32)
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wm = np.clip((xx - (w - 135)) / 50.0, 0.0, 1.0) * np.clip((yy - (h - 75)) / 32.0, 0.0, 1.0)
    mask = (wm * 0.96)[:, :, None]
    arr = arr * (1.0 - mask) + np.array([14, 14, 14], np.float32)[None, None, :] * mask
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def make_soft_dust_field(h, w, count, colors_rgb, seed, x_range=(0.0, 1.0), y_range=(0.0, 1.0),
                         size_range=(1.0, 3.8), bokeh_ratio=0.55, hot_core=0.55, stretch=1.0, angle_deg=0.0):
    """Organic delicate photographic dust, ink-embers, and shallow-DOF bokeh (NO harsh sci-fi laser lines!)."""
    rng = np.random.default_rng(seed)
    core_l = np.zeros((h, w, 3), dtype=np.float32)
    halo_l = np.zeros((h, w, 3), dtype=np.float32)
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for _ in range(count):
        cx = rng.uniform(x_range[0] * w, x_range[1] * w)
        cy = rng.uniform(y_range[0] * h, y_range[1] * h)
        r = rng.uniform(size_range[0], size_range[1])
        col = np.array(colors_rgb[rng.integers(0, len(colors_rgb))], dtype=np.float32)
        inten = rng.uniform(0.32, 0.92)
        is_bokeh = rng.random() < bokeh_ratio
        pad = int(math.ceil(r * max(stretch * 2.2, 4.5))) + 4
        x0, x1 = max(0, int(cx) - pad), min(w, int(cx) + pad + 1)
        y0, y1 = max(0, int(cy) - pad), min(h, int(cy) + pad + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx = (xx - cx) * ca + (yy - cy) * sa
        dy = -(xx - cx) * sa + (yy - cy) * ca
        if is_bokeh:
            d = np.sqrt(dx ** 2 + dy ** 2) / (r * 1.7)
            disc = np.clip(1.0 - (d ** 2.6), 0.0, 1.0)
            rim = np.exp(-((d - 0.78) / 0.18) ** 2) * 0.28
            halo_l[y0:y1, x0:x1] += ((disc * 0.55 + rim) * inten)[:, :, None] * col[None, None, :]
        else:
            st = rng.uniform(0.85, stretch)
            dc = np.sqrt((dx / max(0.7, r * st * 0.55)) ** 2 + (dy / max(0.65, r * 0.45)) ** 2)
            dh = np.sqrt((dx / max(1.5, r * st * 1.4)) ** 2 + (dy / max(1.5, r * 1.5)) ** 2)
            hot = col * (1.0 - hot_core) + np.array([255, 246, 236], np.float32) * hot_core
            core_l[y0:y1, x0:x1] += (np.exp(-(dc ** 2)) * inten)[:, :, None] * hot[None, None, :]
            halo_l[y0:y1, x0:x1] += (np.exp(-(dh ** 1.4)) * (inten * 0.48))[:, :, None] * col[None, None, :]
    return np.clip(core_l + cv2.GaussianBlur(halo_l, (0, 0), 2.1), 0, 255)


def make_fog_screen(h, w, color_rgb, seed, mask_fn, contrast=1.7, strength=0.65, scale_x=1.4, scale_y=1.0):
    n = fbm_noise(h, w, octaves=5, seed=seed, tile_x=True, scale_x=scale_x, scale_y=scale_y)
    n = np.clip((n - 0.30) * contrast, 0.0, 1.0) ** 1.3
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    m = np.clip(n * mask_fn(xx / w, yy / h) * strength, 0.0, 1.0)
    return np.clip(m[:, :, None] * np.array(color_rgb, np.float32)[None, None, :], 0, 255)


def make_radial_mask_defs(cx, cy, cw, ch, direction="left", n_strips=6, prefix="cw"):
    """Build mathematically seamless tent-partition feathered strips (partition of unity!)
    along the cape's exact drape axis so a traveling wave ripples softly from collar -> hem
    with ZERO extra image bytes (reusing a single <image> via <use>)!
    direction='left': collar is upper-right of cape box, hem billows lower-left (图1).
    direction='right': collar is upper-left of cape box, hem rips rightward-down (图2).
    """
    # Coordinate endpoints along drape axis
    if direction == "left":
        x1, y1, x2, y2 = cx + cw, cy, cx, cy + ch * 0.85
        ax, ay = cx + cw * 0.82, cy + ch * 0.06  # exact shoulder origin
    else:
        x1, y1, x2, y2 = cx, cy + ch * 0.16, cx + cw, cy + ch * 0.62
        ax, ay = cx + cw * 0.02, cy + ch * 0.19  # exact shoulder origin

    # Slight overlap expansion for clean CSS transforms without clipping edges
    mx, my, mw, mh = cx - 40, cy - 40, cw + 80, ch + 80

    # Partition centers from 0.0 (collar) to 1.0 (hem)
    cs = [i / (n_strips - 1) for i in range(n_strips)]
    masks_xml = []
    for i in range(n_strips):
        stops = []
        if i == 0:
            stops.append(f'<stop offset="0%" stop-color="#FFFFFF"/>')
            stops.append(f'<stop offset="{(cs[0]+0.08)*100:.1f}%" stop-color="#FFFFFF"/>')
            stops.append(f'<stop offset="{min(1.0, cs[1]+0.08)*100:.1f}%" stop-color="#000000"/>')
        elif i == n_strips - 1:
            stops.append(f'<stop offset="{max(0.0, cs[i-1]-0.08)*100:.1f}%" stop-color="#000000"/>')
            stops.append(f'<stop offset="{(cs[i]-0.08)*100:.1f}%" stop-color="#FFFFFF"/>')
            stops.append(f'<stop offset="100%" stop-color="#FFFFFF"/>')
        else:
            stops.append(f'<stop offset="{max(0.0, cs[i-1]-0.08)*100:.1f}%" stop-color="#000000"/>')
            stops.append(f'<stop offset="{max(0.0, cs[i]-0.06)*100:.1f}%" stop-color="#FFFFFF"/>')
            stops.append(f'<stop offset="{min(1.0, cs[i]+0.06)*100:.1f}%" stop-color="#FFFFFF"/>')
            stops.append(f'<stop offset="{min(1.0, cs[i+1]+0.08)*100:.1f}%" stop-color="#000000"/>')
        masks_xml.append(
            f'<linearGradient id="{prefix}g{i}" gradientUnits="userSpaceOnUse" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}">'
            f'{"".join(stops)}</linearGradient>'
            f'<mask id="{prefix}m{i}" maskUnits="userSpaceOnUse" x="{mx:.1f}" y="{my:.1f}" width="{mw:.1f}" height="{mh:.1f}">'
            f'<rect x="{mx:.1f}" y="{my:.1f}" width="{mw:.1f}" height="{mh:.1f}" fill="url(#{prefix}g{i})"/></mask>'
        )
    return "\n    ".join(masks_xml), (ax, ay)


def save_both(name: str, svg: str):
    raw = svg.encode("utf-8")
    assert len(raw) <= LIMIT_BYTES, f"{name}.svg too large: {len(raw)/1024:.1f} KB > 512 KB"
    ET.fromstring(svg)
    open(os.path.join(PLUGIN_ASSETS, f"{name}.svg"), "wb").write(raw)
    open(os.path.join(LIVE_ASSETS, f"{name}.svg"), "wb").write(raw)
    print(f"OK SVG: {name}.svg | {len(raw)/1024:.1f} KB (limit 512 KB)")


def build_fig1():
    print("Building 图1 (velvet cloth traveling wave + harmonized prism light) ...")
    bg_orig = Image.open(os.path.join(FIG1, "Gemini_Generated_Image_b55a2c5d.jpeg")).convert("RGB")
    orig_w, orig_h = bg_orig.size  # 2688x1512

    # Soft heavenly backlit crown glow right behind Superman's head/shoulders (no harsh cutting line!)
    hh, ww = 216, 384
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    xn, yn = xx / ww, yy / hh
    halo = np.exp(-(((xn - 0.50) / 0.14) ** 2 + ((yn - 0.25) / 0.20) ** 2)) * 0.62
    halo_rgb = halo[:, :, None] * np.array([255, 244, 224], np.float32)[None, None, :]
    # Subtle soft blue-gold-red ambient optical sheen breathing gently in the prism curtains
    warp = (fbm_noise(hh, ww, octaves=4, seed=21, tile_x=False, scale_x=0.9, scale_y=1.5) - 0.5) * 0.05
    aurora = np.zeros((hh, ww, 3), dtype=np.float32)
    for cx_b, sx_b, col, amp in [
        (0.28, 0.085, (45, 140, 255), 0.42),
        (0.39, 0.070, (75, 210, 255), 0.45),
        (0.59, 0.068, (255, 205, 102), 0.46),
        (0.67, 0.085, (238, 56, 82), 0.48),
    ]:
        gx = np.exp(-((xn + warp - cx_b) / sx_b) ** 2)
        gy = np.clip((yn + 0.04) / 0.16, 0.0, 1.0) * np.clip((0.82 - yn) / 0.30, 0.0, 1.0)
        aurora += (gx * gy * amp)[:, :, None] * np.array(col, np.float32)[None, None, :]
    aurora_b64 = jpeg_b64_pil(Image.fromarray(np.clip(aurora + halo_rgb, 0, 255).astype(np.uint8)), 72, 2)

    # Soft harmonious prism dust & shallow-DOF bokeh drifting gently UP & LEFT (matching the wind billowing the cape!)
    pal = [(255, 244, 222), (125, 212, 255), (255, 208, 128), (242, 102, 122)]
    dust_far_b64 = jpeg_b64_pil(Image.fromarray(np.clip(make_soft_dust_field(
        324, 576, 46, pal, seed=311, x_range=(0.14, 0.86), y_range=(0.10, 0.94),
        size_range=(1.0, 2.4), bokeh_ratio=0.45, hot_core=0.58, stretch=1.2
    ), 0, 255).astype(np.uint8)), 74, 2)
    dust_near_b64 = jpeg_b64_pil(Image.fromarray(np.clip(make_soft_dust_field(
        324, 576, 20, pal, seed=312, x_range=(0.16, 0.84), y_range=(0.18, 0.96),
        size_range=(2.8, 6.2), bokeh_ratio=0.90, hot_core=0.40, stretch=1.0
    ), 0, 255).astype(np.uint8)), 70, 2)

    # Subtle billowing crimson silk rim haze pulsing along the fluttering cape's edge
    cape_glow = np.exp(-(((xn - 0.43) / 0.11) ** 2 + ((yn - 0.39) / 0.14) ** 2)) * 0.40
    cglow_rgb = cape_glow[:, :, None] * np.array([255, 58, 78], np.float32)[None, None, :]
    cglow_b64 = jpeg_b64_pil(Image.fromarray(np.clip(cglow_rgb, 0, 255).astype(np.uint8)), 70, 2)

    W, H = orig_w, orig_h
    bg_b64 = jpeg_b64_pil(bg_orig, 92, 0)
    cape_im, (cx, cy, cw, ch) = crop_rgba_tight(os.path.join(FIG1, "Gemini_Generated_Image_de255727.png"), 1.0)
    body_im, (bx, by, bw, bh) = crop_rgba_tight(os.path.join(FIG1, "Gemini_Generated_Image_fc98521b.png"), 1.0)
    cape_b64 = webp_b64_pil(cape_im, 90)
    body_b64 = webp_b64_pil(body_im, 90)

    # Build single crisp cape silhouette alpha mask so the traveling silk-fold light/shadow wave stays 100% INSIDE the cape (ZERO GHOSTING!)
    cape_alpha_img = Image.fromarray(np.asarray(cape_im)[:, :, 3], mode="L")
    buf_m = io.BytesIO()
    cape_alpha_img.save(buf_m, format="WEBP", quality=82, method=6)
    cape_mask_b64 = base64.b64encode(buf_m.getvalue()).decode("ascii")

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">
  <defs>
    <style>
      @keyframes heroFloat {{
        0%, 100% {{ transform: translate3d(0px, -16px, 0px) rotate(-0.45deg); }}
        50% {{ transform: translate3d(0px, 16px, 0px) rotate(0.45deg); }}
      }}
      @keyframes capeSilkSway {{
        0%, 100% {{ transform: rotate(-1.5deg) skewY(-1.8deg) scaleX(0.985); }}
        36% {{ transform: rotate(1.8deg) skewY(1.9deg) scaleX(1.045); }}
        68% {{ transform: rotate(-0.5deg) skewY(0.8deg) scaleX(1.015); }}
      }}
      @keyframes foldWave1 {{
        0% {{ transform: translate3d({cw*0.55:.0f}px, {-ch*0.42:.0f}px, 0px); opacity: 0; }}
        25% {{ opacity: 0.42; }}
        70% {{ opacity: 0.34; }}
        100% {{ transform: translate3d({-cw*0.82:.0f}px, {ch*0.55:.0f}px, 0px); opacity: 0; }}
      }}
      @keyframes auroraBreath {{
        0%, 100% {{ opacity: 0.24; transform: translate3d(-18px, 10px, 0px) scale(1.03); }}
        50% {{ opacity: 0.70; transform: translate3d(18px, -10px, 0px) scale(1.07); }}
      }}
      @keyframes capeRimGlow {{
        0%, 100% {{ opacity: 0.14; }}
        50% {{ opacity: 0.50; }}
      }}
      @keyframes dustWindFar {{
        0% {{ opacity: 0; transform: translate3d(36px, 190px, 0px); }}
        20% {{ opacity: 0.85; }}
        80% {{ opacity: 0.68; }}
        100% {{ opacity: 0; transform: translate3d(-72px, -240px, 0px); }}
      }}
      @keyframes dustWindNear {{
        0% {{ opacity: 0; transform: translate3d(48px, 160px, 0px); }}
        22% {{ opacity: 0.58; }}
        78% {{ opacity: 0.42; }}
        100% {{ opacity: 0; transform: translate3d(-96px, -220px, 0px); }}
      }}
      .hero-float {{ transform-origin: 1344px 580px; animation: heroFloat 5.6s ease-in-out infinite; }}
      .cape-single {{ transform-origin: 1322px 396px; animation: capeSilkSway 3.8s ease-in-out infinite; }}
      .fw1 {{ animation: foldWave1 2.9s cubic-bezier(0.37, 0, 0.63, 1) infinite; }}
      .fw2 {{ animation: foldWave1 2.9s cubic-bezier(0.37, 0, 0.63, 1) -1.45s infinite; }}
      .aurora {{ transform-box: fill-box; transform-origin: center top; animation: auroraBreath 6.4s ease-in-out infinite; }}
      .cglow {{ animation: capeRimGlow 3.6s ease-in-out -0.8s infinite; }}
      .df1 {{ animation: dustWindFar 11s linear infinite; }}
      .df2 {{ animation: dustWindFar 11s linear -5.5s infinite; }}
      .dn1 {{ animation: dustWindNear 14s linear infinite; }}
      .dn2 {{ animation: dustWindNear 14s linear -7s infinite; }}
      @media (prefers-reduced-motion: reduce) {{
        .hero-float, .cape-single, .fw1, .fw2, .aurora, .cglow, .df1, .df2, .dn1, .dn2 {{ animation: none; }}
      }}
    </style>
    <linearGradient id="c1fold" x1="1" y1="0" x2="0" y2="0.8">
      <stop offset="0%" stop-color="#FF5A6E" stop-opacity="0"/>
      <stop offset="32%" stop-color="#1A0205" stop-opacity="0.58"/>
      <stop offset="52%" stop-color="#FF6878" stop-opacity="0.72"/>
      <stop offset="70%" stop-color="#1A0205" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#FF5A6E" stop-opacity="0"/>
    </linearGradient>
    <mask id="c1sil" maskUnits="userSpaceOnUse" x="{cx:.1f}" y="{cy:.1f}" width="{cw}" height="{ch}">
      <image href="data:image/webp;base64,{cape_mask_b64}" x="{cx:.1f}" y="{cy:.1f}" width="{cw}" height="{ch}"/>
    </mask>
  </defs>

  <!-- 1. Spotless 2.7K BG + harmonious backlit aurora & crown halo -->
  <image href="data:image/jpeg;base64,{bg_b64}"     x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice"/>
  <image href="data:image/jpeg;base64,{aurora_b64}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="aurora" style="mix-blend-mode:screen;"/>

  <!-- 2. Floating Hero + SINGLE ZERO-GHOST velvet cape with traveling silk-fold sheen wave! -->
  <g class="hero-float">
    <image href="data:image/jpeg;base64,{cglow_b64}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="cglow" style="mix-blend-mode:screen;"/>
    <g class="cape-single">
      <image href="data:image/webp;base64,{cape_b64}" x="{cx:.1f}" y="{cy:.1f}" width="{cw}" height="{ch}"/>
      <g mask="url(#c1sil)" style="mix-blend-mode:overlay;">
        <rect x="{cx - cw:.1f}" y="{cy - ch:.1f}" width="{cw*3}" height="{ch*3}" fill="url(#c1fold)" class="fw1"/>
        <rect x="{cx - cw:.1f}" y="{cy - ch:.1f}" width="{cw*3}" height="{ch*3}" fill="url(#c1fold)" class="fw2"/>
      </g>
    </g>
    <image href="data:image/webp;base64,{body_b64}" x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{bh}"/>
  </g>

  <!-- 3. Harmonized wind-swept dust & soft shallow-DOF bokeh matching cape direction -->
  <image href="data:image/jpeg;base64,{dust_far_b64}"  x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="df1" style="mix-blend-mode:screen;"/>
  <image href="data:image/jpeg;base64,{dust_far_b64}"  x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="df2" style="mix-blend-mode:screen;"/>
  <image href="data:image/jpeg;base64,{dust_near_b64}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="dn1" style="mix-blend-mode:screen;"/>
  <image href="data:image/jpeg;base64,{dust_near_b64}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="dn2" style="mix-blend-mode:screen;"/>
</svg>'''
    save_both("prism-cinema-dark-home", svg)


def build_fig2():
    print("Building 图2 (sumi-ink silk traveling wave + harmonized ink embers & mist) ...")
    bg_orig = clean_bottom_right_watermark(Image.open(os.path.join(FIG2, "Gemini_Generated_Image_0097c89c.jpeg")))
    orig_w, orig_h = bg_orig.size  # 2688x1512
    scale = 1600 / 2688
    W, H = int(round(orig_w * scale)), int(round(orig_h * scale))

    bg_im = bg_orig.resize((W, H), Image.LANCZOS)
    bg_b64 = jpeg_b64_pil(bg_im, 88, 2)
    cape_im, (cx, cy, cw, ch) = crop_rgba_tight(os.path.join(FIG2, "Gemini_Generated_Image_32228b5c.png"), scale, pad=0)
    body_im, (bx, by, bw, bh) = crop_rgba_tight(os.path.join(FIG2, "Gemini_Generated_Image_9fa0a654.png"), scale, pad=2)
    cape_b64 = webp_b64_pil(cape_im, 82)
    body_b64 = webp_b64_pil(body_im, 92)

    # 1. Harmonized rolling cold silver-grey chasm mist BEHIND hero (echoes monochrome sumi-ink canyon!)
    chasm_b64 = jpeg_b64_pil(Image.fromarray(np.clip(make_fog_screen(
        216, 384, (215, 220, 226), seed=551,
        mask_fn=lambda x, y: np.exp(-(((x + 0.34 * (y - 0.35)) - 0.50) / 0.14) ** 2) * np.clip(1.0 - (y - 0.10) / 0.72, 0.0, 1.0),
        contrast=1.95, strength=0.58, scale_x=1.5, scale_y=1.1
    ), 0, 255).astype(np.uint8)), 66, 2)

    # 2. Harmonized deep blood-crimson ink-mist glow breathing strictly behind the sweeping red cape tail!
    red_mist_b64 = jpeg_b64_pil(Image.fromarray(np.clip(make_fog_screen(
        216, 384, (205, 22, 30), seed=558,
        mask_fn=lambda x, y: np.exp(-(((y - (0.28 + (x - 0.44) * 0.42)) / 0.18) ** 2)) * np.clip((x - 0.50) / 0.22, 0.0, 1.0),
        contrast=1.75, strength=0.58, scale_x=1.7, scale_y=1.3
    ), 0, 255).astype(np.uint8)), 68, 2)

    # 3. Harmonized fine drifting crimson ink-flecks & warm dull-ember ash peeling directly off the cape's frayed edge!
    # ZERO neon sci-fi orange lasers! Authentic muted blood-red, charcoal-rose, and delicate warm cinder specks!
    ink_pal = [(210, 24, 34), (175, 18, 28), (232, 62, 56), (255, 132, 92)]
    flecks_far_b64 = jpeg_b64_pil(Image.fromarray(np.clip(make_soft_dust_field(
        324, 576, 58, ink_pal, seed=571, x_range=(0.50, 0.99), y_range=(0.14, 0.88),
        size_range=(0.8, 1.9), bokeh_ratio=0.22, hot_core=0.35, stretch=1.8, angle_deg=16.0
    ), 0, 255).astype(np.uint8)), 72, 2)
    ash_near_b64 = jpeg_b64_pil(Image.fromarray(np.clip(make_soft_dust_field(
        324, 576, 20, [(190, 20, 28), (225, 48, 42), (160, 16, 24)], seed=572,
        x_range=(0.54, 0.99), y_range=(0.18, 0.92), size_range=(2.2, 4.8), bokeh_ratio=0.86, hot_core=0.20, stretch=1.2
    ), 0, 255).astype(np.uint8)), 66, 2)

    # Single crisp ink-cape silhouette alpha mask so the traveling crimson-fold sheen stays 100% INSIDE the cape (ZERO GHOSTING!)
    cape_alpha_img = Image.fromarray(np.asarray(cape_im)[:, :, 3], mode="L")
    buf_m = io.BytesIO()
    cape_alpha_img.save(buf_m, format="WEBP", quality=76, method=6)
    cape_mask_b64 = base64.b64encode(buf_m.getvalue()).decode("ascii")

    anc_x, anc_y = 1192 * scale, 282 * scale
    h_ox, h_oy = 1208 * scale, 420 * scale
    float_px = 10 * scale

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">
  <defs>
    <style>
      @keyframes heroDrift {{
        0%, 100% {{ transform: translate3d(0px, {-float_px:.1f}px, 0px) rotate(-0.35deg); }}
        50% {{ transform: translate3d(0px, {float_px:.1f}px, 0px) rotate(0.35deg); }}
      }}
      @keyframes inkCapeSway {{
        0%, 100% {{ transform: rotate(-1.0deg) skewY(-1.1deg) scaleX(1.015); }}
        38% {{ transform: rotate(1.3deg) skewY(1.3deg) scaleX(1.05); }}
        70% {{ transform: rotate(-0.2deg) skewY(0.5deg) scaleX(1.03); }}
      }}
      @keyframes inkFoldWave {{
        0% {{ transform: translate3d({-cw*0.52:.0f}px, {-ch*0.24:.0f}px, 0px); opacity: 0; }}
        22% {{ opacity: 0.46; }}
        72% {{ opacity: 0.36; }}
        100% {{ transform: translate3d({cw*0.62:.0f}px, {ch*0.28:.0f}px, 0px); opacity: 0; }}
      }}
      @keyframes chasmMist {{
        0%, 100% {{ opacity: 0.16; transform: translate3d(-26px, -10px, 0px) scale(1.05); }}
        50% {{ opacity: 0.52; transform: translate3d(26px, 12px, 0px) scale(1.10); }}
      }}
      @keyframes redMistFlow {{
        0% {{ opacity: 0; transform: translate3d(-28px, -12px, 0px) scale(1.02); }}
        30% {{ opacity: 0.56; }}
        75% {{ opacity: 0.42; }}
        100% {{ opacity: 0; transform: translate3d(42px, 18px, 0px) scale(1.08); }}
      }}
      @keyframes fleckDrift {{
        0% {{ opacity: 0; transform: translate3d(-34px, -14px, 0px); }}
        20% {{ opacity: 0.92; }}
        78% {{ opacity: 0.68; }}
        100% {{ opacity: 0; transform: translate3d(78px, 32px, 0px); }}
      }}
      @keyframes ashDrift {{
        0% {{ opacity: 0; transform: translate3d(-24px, -10px, 0px) scale(0.96); }}
        22% {{ opacity: 0.62; }}
        76% {{ opacity: 0.42; }}
        100% {{ opacity: 0; transform: translate3d(68px, 28px, 0px) scale(1.08); }}
      }}
      .hero-float {{ transform-origin: {h_ox:.1f}px {h_oy:.1f}px; animation: heroDrift 5.8s ease-in-out infinite; }}
      .cape-single {{ transform-origin: {anc_x:.1f}px {anc_y:.1f}px; animation: inkCapeSway 3.9s ease-in-out infinite; }}
      .ifw1 {{ animation: inkFoldWave 3.2s cubic-bezier(0.37, 0, 0.63, 1) infinite; }}
      .ifw2 {{ animation: inkFoldWave 3.2s cubic-bezier(0.37, 0, 0.63, 1) -1.6s infinite; }}
      .cm {{ animation: chasmMist 10.5s ease-in-out infinite; }}
      .rm1 {{ animation: redMistFlow 7.6s ease-in-out infinite; }}
      .rm2 {{ animation: redMistFlow 7.6s ease-in-out -3.8s infinite; }}
      .fl1 {{ animation: fleckDrift 6.4s linear infinite; }}
      .fl2 {{ animation: fleckDrift 6.4s linear -3.2s infinite; }}
      .an1 {{ animation: ashDrift 9.2s linear infinite; }}
      .an2 {{ animation: ashDrift 9.2s linear -4.6s infinite; }}
      @media (prefers-reduced-motion: reduce) {{
        .hero-float, .cape-single, .ifw1, .ifw2, .cm, .rm1, .rm2, .fl1, .fl2, .an1, .an2 {{ animation: none; }}
      }}
    </style>
    <linearGradient id="c2fold" x1="0" y1="0.1" x2="1" y2="0.5">
      <stop offset="0%" stop-color="#D91E2A" stop-opacity="0"/>
      <stop offset="32%" stop-color="#120204" stop-opacity="0.62"/>
      <stop offset="52%" stop-color="#FF3D4E" stop-opacity="0.72"/>
      <stop offset="72%" stop-color="#120204" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#D91E2A" stop-opacity="0"/>
    </linearGradient>
    <mask id="c2sil" maskUnits="userSpaceOnUse" x="{cx:.1f}" y="{cy:.1f}" width="{cw}" height="{ch}">
      <image href="data:image/webp;base64,{cape_mask_b64}" x="{cx:.1f}" y="{cy:.1f}" width="{cw}" height="{ch}"/>
    </mask>
  </defs>

  <!-- 1. Spotless 19° sumi-ink canyon + quiet rolling cold silver mist + deep red tail mist behind hero -->
  <image href="data:image/jpeg;base64,{bg_b64}"    x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice"/>
  <image href="data:image/jpeg;base64,{chasm_b64}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="cm" style="mix-blend-mode:screen;"/>
  <image href="data:image/jpeg;base64,{red_mist_b64}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="rm1" style="mix-blend-mode:screen;"/>
  <image href="data:image/jpeg;base64,{red_mist_b64}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="rm2" style="mix-blend-mode:screen;"/>

  <!-- 2. Floating Hero + SINGLE ZERO-GHOST ink cape with traveling crimson fold-light wave! -->
  <g class="hero-float">
    <image href="data:image/webp;base64,{body_b64}" x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{bh}"/>
    <g class="cape-single">
      <image href="data:image/webp;base64,{cape_b64}" x="{cx:.1f}" y="{cy:.1f}" width="{cw}" height="{ch}"/>
      <g mask="url(#c2sil)" style="mix-blend-mode:overlay;">
        <rect x="{cx - cw:.1f}" y="{cy - ch:.1f}" width="{cw*3}" height="{ch*3}" fill="url(#c2fold)" class="ifw1"/>
        <rect x="{cx - cw:.1f}" y="{cy - ch:.1f}" width="{cw*3}" height="{ch*3}" fill="url(#c2fold)" class="ifw2"/>
      </g>
    </g>
  </g>

  <!-- 3. Harmonized blood-crimson ink flecks & soft ember ash peeling along cape flow -->
  <image href="data:image/jpeg;base64,{flecks_far_b64}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="fl1" style="mix-blend-mode:screen;"/>
  <image href="data:image/jpeg;base64,{flecks_far_b64}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="fl2" style="mix-blend-mode:screen;"/>
  <image href="data:image/jpeg;base64,{ash_near_b64}"   x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="an1" style="mix-blend-mode:screen;"/>
  <image href="data:image/jpeg;base64,{ash_near_b64}"   x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" class="an2" style="mix-blend-mode:screen;"/>
</svg>'''
    save_both("rift-cinema-dark-home", svg)


if __name__ == "__main__":
    build_fig1()
    build_fig2()
    print("DONE BUILDING FLUID CLOTH-WAVE + HARMONIZED FX HOMES!")
