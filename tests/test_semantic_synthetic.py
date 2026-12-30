"""Synthetic ROI fixture. No private image, geometry or metadata included."""
import hashlib,copy,json
import numpy as np
import cv2
from app.motor_semantico import render_scene,validate_scene
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).parent
def fixture():
    img=np.zeros((384,384,3),np.uint8);img[:]=[65,21,18]
    # Arbitrary test geometry, explicitly not user's scene.
    rod1=[[18,195],[355,31]]
    rod2=[[22,205],[350,356]]
    for a,b in (rod1,rod2): cv2.line(img,tuple(a),tuple(b),(82,82,100),14,cv2.LINE_AA)
    # exactly two points in each rod
    for a,b in (rod1,rod2):
        for t in (.28,.69):
            pos=tuple(np.rint(np.array(a)+(np.array(b)-a)*t).astype(int))
            cv2.circle(img,pos,5,(95,205,255),-1,cv2.LINE_AA)
    cv2.line(img,(147,147),(147,251),(255,207,66),9,cv2.LINE_AA)
    def pt(x):return [a/384 for a in x]
    raw={"schema_version":"1.0","requires_explicit_opt_in":True,"source":{"semantic_materials":"confirmado_usuario","geometry":"fixture_sintetica_nao_cliente"},"roi_sha256_rgb":hashlib.sha256(img.tobytes()).hexdigest(),"objects":[
        {"id":"lamp","primitive":"capsule","a":pt([147,147]),"b":pt([147,251]),"radius":4.5/384,"material":"metal_neon_orange","emission_rgb_linear":[1.05,.52,.10],"occlusion_order":0},
        {"id":"a","primitive":"cylinder","a":pt(rod1[0]),"b":pt(rod1[1]),"radius":7/384,"material":"cristal_plasma_azul","emission_rgb_linear":[.025,.32,.72],"phase":.3,"collars_axial":[],"occlusion_order":1},
        {"id":"b","primitive":"cylinder","a":pt(rod2[0]),"b":pt(rod2[1]),"radius":7/384,"material":"cristal_plasma_azul","emission_rgb_linear":[.025,.32,.72],"phase":1.2,"collars_axial":[],"occlusion_order":2}],
    "wall":{"material":"concreto_vermelho_indireto","seams_x":[.50,.84],"relief_segments":[[pt([20,150]),pt([35,165])]]},"intersections":[{"objects":["a","b"],"classification":"projected_overlap","depth_order":"b_front","origin":"synthetic"}]}
    return img,raw

import unittest
from app.emissao_discreta import avaliar_recriacao_emissiva
from app.interpretacao_semantica import observar,confirmar
from app.triagem_necessidade import diagnosticar
class SemanticLab(unittest.TestCase):
    def test_renderer_and_gate(self):
        img,raw=fixture();before=img.copy();out,mask,info=render_scene(img,raw,accept_semantic=True)
        self.assertEqual([len(x["peaks"]) for x in info["peak_evidence"]],[2,2])
        self.assertTrue(np.array_equal(img,before));self.assertEqual(out.shape,img.shape)
        self.assertTrue(np.array_equal(img[~mask],out[~mask]));self.assertTrue(info["no_lamp_frame"]);self.assertFalse(info["continuous_plasma"])
        with self.assertRaises(ValueError):render_scene(img,raw,accept_semantic=False)
        with self.assertRaises(ValueError):render_scene(np.bitwise_xor(img,1),raw,accept_semantic=True)
    def test_diagnostic_no_auto_apply(self):
        img,raw=fixture();before=img.copy();q=observar(img);t=diagnosticar(np.ascontiguousarray(img[...,::-1]),nominal_px=3840)
        self.assertFalse(q['reconstrucao_autorizada']);self.assertFalse(t['aplicar_automaticamente']);self.assertTrue(all(a['classe_confirmada'] is None for a in q['objetos_observados']));self.assertTrue(np.array_equal(img,before))
        with self.assertRaises(ValueError):confirmar(q,[],False)
    def test_discrete_vs_continuous(self):
        a=np.full((384,384,3),25,np.uint8);cv2.line(a,(40,180),(340,180),(90,90,90),15);b=a.copy()
        for x in [70,140,210,290]:cv2.circle(a,(x,180),8,(50,150,250),-1)
        cv2.line(b,(40,180),(340,180),(50,150,250),9);a=cv2.GaussianBlur(a,(0,0),2);b=cv2.GaussianBlur(b,(0,0),2);ax=([40/384,180/384],[340/384,180/384],10/384)
        self.assertTrue(avaliar_recriacao_emissiva(a,a,*ax)['gate']);self.assertFalse(avaliar_recriacao_emissiva(a,b,*ax)['gate'])
if __name__=='__main__':unittest.main()
