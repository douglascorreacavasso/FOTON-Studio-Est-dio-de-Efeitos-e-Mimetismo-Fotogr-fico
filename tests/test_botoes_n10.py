"""Testes do motor visual: sem alterar processamento ou arquivos do usuário."""
import unittest
from hashlib import sha256
from app.botoes_n10 import material, contraste, FAMILIAS, ESTADOS, FG, FG_DISABLED

def rgb(value):
    return tuple(int(value[i:i+2],16) for i in (1,3,5))

class TesteMaterial(unittest.TestCase):
    def test_estado_deterministico(self):
        for f in FAMILIAS:
            digests={}
            for e in ESTADOS:
                img=material(f,e)
                self.assertEqual(img.size,(64,36))
                self.assertEqual(img.mode,"RGBA")
                self.assertEqual(img.tobytes(),material(f,e).tobytes())
                digests[e]=sha256(img.tobytes()).hexdigest()
                # Centro extensível sem gradiente: emendas horizontais não são aceitáveis.
                self.assertEqual(img.getpixel((32,17)),img.getpixel((32,21)))
            self.assertEqual(len(set(digests.values())),4)
            self.assertNotEqual(material(f,"normal",True).tobytes(),material(f).tobytes())
        self.assertNotEqual(material("metal").tobytes(),material("vidro").tobytes())

    def test_contraste_centro_legivel(self):
        # Área de texto central; bordas ornamentais não fazem parte da tinta tipográfica.
        for f in FAMILIAS:
            for e in ESTADOS:
                img=material(f,e)
                fg=rgb(FG_DISABLED if e=="disabled" else FG)
                contrast=min(contraste(fg,img.getpixel((x,y))[:3])
                    for x in range(12,52) for y in range(12,25))
                self.assertGreaterEqual(contrast,4.5,(f,e,contrast))

    def test_foco_e_formato(self):
        img=material("vidro","normal",True)
        self.assertLess(img.getpixel((0,0))[3],128)
        self.assertEqual(img.getpixel((32,18))[3],255)
        self.assertNotEqual(img.getpixel((32,1)),material("vidro").getpixel((32,1)))
        self.assertEqual(material(escala=2).size,(128,72))
        for kw in ({"familia":"erro"},{"estado":"erro"},{"escala":float("nan")},{"escala":10}):
            with self.assertRaises(ValueError):material(**kw)
