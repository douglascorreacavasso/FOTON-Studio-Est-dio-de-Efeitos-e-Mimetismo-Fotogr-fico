import unittest, tempfile, os, sys, subprocess, json, hashlib
from pathlib import Path
from PIL import Image
from app.visual_palette import analyze,extract
class VisualPaletteTests(unittest.TestCase):
    def fixture(self):
        im=Image.new('RGBA',(80,20),(0,255,255,255))
        for x in range(40,60):
            for y in range(20):im.putpixel((x,y),(255,0,0,255))
        for x in range(60,80):
            for y in range(20):im.putpixel((x,y),(0,255,0,0))
        return im
    def test_opaque_palette_and_transparent_exclusion(self):
        im=self.fixture();before=im.tobytes();r=analyze(im,'neon_futuro')
        self.assertEqual(r['amostra_opaca'],1200)
        p={x['cor']:x['peso'] for x in r['paleta']}
        self.assertEqual(set(p),{'#FF0000','#00FFFF'})
        self.assertAlmostEqual(p['#00FFFF'],2/3)
        self.assertEqual(im.tobytes(),before)
        self.assertEqual(r,analyze(im,'neon_futuro'))
    def test_no_false_text_contrast(self):
        r=analyze(self.fixture())
        self.assertTrue(all(x['contraste'] is None for x in r['direcao']['ranking']))
    def test_transparent_abstains(self):
        with self.assertRaises(ValueError):analyze(Image.new('RGBA',(20,20)))
    def test_skinny_bounded(self):
        r,n,grid=extract(Image.new('RGB',(1,80000),'red'))
        self.assertLessEqual(n,32768);self.assertEqual(grid[0],1);self.assertEqual(r,[{'cor':'#FF0000','peso':1.0}])
    def test_actual_cli_and_profile_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);png=root/'synthetic.png';self.fixture().save(png)
            before=hashlib.sha256(png.read_bytes()).hexdigest()
            env={**os.environ,'FOTON_DADOS':str(root/'never_created'),'PYTHONUTF8':'1','PYTHONDONTWRITEBYTECODE':'1'}
            run=lambda mode:subprocess.run([sys.executable,'-m','app','--direcao-visual',str(png),mode],capture_output=True,text=True,encoding='utf8',env=env,timeout=30)
            a=run('neon_futuro');self.assertEqual(a.returncode,0,a.stderr);b=json.loads(a.stdout)
            self.assertEqual(b['amostra_opaca'],1200);self.assertEqual(b['direcao']['estilo'],'neon_futuro')
            self.assertEqual(a.stdout,run('neon_futuro').stdout)
            self.assertEqual(json.loads(run('pastel').stdout)['direcao']['estilo'],'pastel')
            self.assertNotEqual(run('invalid').returncode,0)
            self.assertEqual(before,hashlib.sha256(png.read_bytes()).hexdigest());self.assertFalse((root/'never_created').exists())
