from pathlib import Path
from PIL import Image,ImageFilter
root=Path(__file__).resolve().parents[2]/'source'
im=Image.open(root/'valley.png').filter(ImageFilter.GaussianBlur(1.4))
for i in range(4):
    x=i%2*1440;y=i//2*1080
    im.crop((x,y,x+1824,y+1368)).resize((1200,900)).save(root/f'field{i}-ref.png')
    (root/f'field{i}.txt').write_text('''Repaint this exact crop as a pristine crisp detailed 3D rendered game environment, a playable terrain background. Preserve the composition, geometry, camera, size and positions of the paths, plazas, circular platforms and river exactly. Keep all elements that are cut by the edge of the frame cut at exactly the same points. This is part of a larger panorama. Do not zoom or crop. Completely replace blurry textures and noise with clear hand-painted clean gorgeous surface detail and lighting. Tall pines with sculpted boughs, lush emerald grass dotted with flowers, sunlit warm mossy limestone with rich slate shadows, worn spalled edges and golden inlays, irregular paving tiles. Luminous turquoise river with foam and ripples. Dramatic light and layered atmospheric depth, high fidelity stylized fantasy AAA game. Quiet broad readable shapes with gorgeous hand painted brushwork, smooth, no dithering, no grain. No buildings, no playable characters, no units, no labels.''')
