import unittest
import numpy as np
from app.auditoria_cena import auditar
from app.motor_semantico import render_scene
from test_semantic_synthetic import fixture

class AuditScene(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref,cls.scene=fixture()
        cls.candidate,cls.mask,_=render_scene(cls.ref,cls.scene,accept_semantic=True)

    def test_identity_passes_local_not_global(self):
        report=auditar(self.ref,self.ref,self.mask,self.scene)
        self.assertTrue(report["pixels_fora_mascara_preservados"])
        self.assertEqual(report["fonte_quente"]["status"],"aprovado")
        self.assertTrue(report["gates_locais_aprovados"])
        self.assertFalse(report["cena_integral_aprovada"])
        self.assertEqual(report["parede"]["status"],"nao_avaliada")
        self.assertTrue(report["exportacao_experimental_exige_confirmacao"])

    def test_real_renderer_source_unchanged(self):
        pristine=self.ref.copy()
        report=auditar(self.ref,self.candidate,self.mask,self.scene)
        self.assertEqual(len(report["bastoes"]),2)
        self.assertTrue(report["pixels_fora_mascara_preservados"])
        self.assertFalse(report["cena_integral_aprovada"])
        self.assertTrue(np.array_equal(pristine,self.ref))

    def test_lamp_removed_not_approved(self):
        out=self.ref.copy()
        out[130:270,137:158]=[65,21,18]
        report=auditar(self.ref,out,self.mask,self.scene)
        self.assertEqual(report["fonte_quente"]["status"],"reprovado")
        self.assertFalse(report["gates_locais_aprovados"])

    def test_edit_outside_mask_rejected(self):
        y,x=np.argwhere(~self.mask)[0]
        out=self.ref.copy();out[y,x]^=1
        report=auditar(self.ref,out,self.mask,self.scene)
        self.assertFalse(report["pixels_fora_mascara_preservados"])
        self.assertFalse(report["gates_locais_aprovados"])

    def test_guards(self):
        with self.assertRaises(ValueError):
            auditar(self.ref,self.ref,np.zeros_like(self.mask),self.scene)
        with self.assertRaises(ValueError):
            auditar(self.ref,self.ref,np.ones_like(self.mask),self.scene)
        with self.assertRaises(ValueError):
            auditar(self.ref^1,self.ref,self.mask,self.scene)

if __name__=='__main__':unittest.main()
