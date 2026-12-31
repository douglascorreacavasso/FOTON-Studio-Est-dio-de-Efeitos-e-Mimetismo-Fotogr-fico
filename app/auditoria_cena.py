"""Independent composition and light audit; never a photorealism certificate."""
import hashlib
import numpy as np
from .motor_semantico import validate_scene, segment_dist, coords, detect_peaks
from .emissao_discreta import avaliar_recriacao_emissiva


def _lamp_metrics(ref, candidate, lamp):
    """Evaluate warm light support on the declared axis, not object identity."""
    yy, xx = np.mgrid[:384, :384]
    u, v, length = coords(xx, yy, lamp["a"], lamp["b"])
    distance = segment_dist(xx, yy, lamp["a"], lamp["b"])
    radius = lamp["radius"]
    core = distance <= max(2, radius+2)
    ring = (distance >= radius+4) & (distance <= radius+10)
    if not core.any() or not ring.any():
        return {"status": "abstido", "motivo": "eixo ou vizinhança fora do recorte"}

    def observe(image):
        f = image.astype(np.float32)
        warm = np.minimum(f[..., 0], f[..., 1])-f[..., 2]
        baseline = float(np.median(warm[ring]))
        signal = np.maximum(warm-baseline-10, 0)*core
        mass = float(signal.sum())
        if mass == 0:
            return None
        axial = float((signal*u).sum()/mass)
        lateral = float((signal*v).sum()/mass)
        coverage = []
        for index in range(10):
            band = core & (u >= length*index/10) & (u < length*(index+1)/10)
            if band.any():
                coverage.append(float(np.mean(signal[band] > 4)) >= .08)
        return (mass, axial, lateral, float(np.mean(coverage)) if coverage else 0.)

    a, b = observe(ref), observe(candidate)
    if a is None or a[0] < max(100, core.sum()*1.0) or a[3] < .5:
        return {"status": "abstido", "motivo": "fonte quente não sustentada na referência"}
    if b is None:
        return {"status": "reprovado", "motivo": "fonte quente ausente na candidata"}
    ratio = b[0]/a[0]
    lateral = abs(a[2]-b[2])
    axial = abs(a[1]-b[1])
    gate = .25 <= ratio <= 4 and lateral <= max(2, radius*.6) and axial <= max(3, length*.12) and b[3] >= .8*a[3]
    return {
        "status": "aprovado" if gate else "reprovado",
        "energia_quente_relativa": round(ratio, 4),
        "desvio_axial_px": round(axial, 3),
        "desvio_lateral_px": round(lateral, 3),
        "cobertura_eixo_ref": a[3], "cobertura_eixo_candidata": b[3],
        "limite": "Suporte cromático e posição; não identifica lâmpada, material ou vidro.",
    }


def auditar(ref, candidate, mask, raw):
    """Report partial evidence, fail closed on a mismatched ROI or empty mask."""
    if any(not isinstance(a, np.ndarray) or a.shape != (384, 384, 3) or a.dtype != np.uint8 for a in (ref, candidate)):
        raise ValueError("auditoria exige dois recortes RGB8 384x384")
    if not isinstance(mask, np.ndarray) or mask.dtype != np.bool_ or mask.shape != ref.shape[:2] or not mask.any() or mask.all():
        raise ValueError("máscara booleana parcial e não vazia obrigatória")
    scene = validate_scene(raw, accept_semantic=True)
    if hashlib.sha256(np.ascontiguousarray(ref).tobytes()).hexdigest() != raw.get("roi_sha256_rgb"):
        raise ValueError("ROI da auditoria não corresponde à cena")
    outside = bool(np.array_equal(ref[~mask], candidate[~mask]))
    rods = []
    for src in raw["objects"]:
        if src["primitive"] != "cylinder":
            continue
        rod = next(z for z in scene["rods"] if z["id"] == src["id"])
        peaks_ref, _ = detect_peaks(ref, rod)
        peaks_candidate, _ = detect_peaks(candidate, rod)
        g = avaliar_recriacao_emissiva(ref, candidate, src["a"], src["b"], src["radius"])
        rods.append({
            "id": rod["id"], "status": "aprovado" if g["gate"] else "reprovado",
            "picos_originais_px": [z["axial_px"] for z in peaks_ref],
            "picos_recriados_px": [z["axial_px"] for z in peaks_candidate],
            "recall_picos": g["recall_picos"], "precisao_picos": g["precisao_picos"],
            "gaps_preservados": [z["preservado"] for z in g["gaps"]]
        })
    lamp = _lamp_metrics(ref, candidate, scene["lamp"])
    local = outside and len(rods)==2 and all(z["status"]=="aprovado" for z in rods) and lamp["status"]=="aprovado"
    return {
        "schema": "FOTON.auditoria_cena/1",
        "pixels_fora_mascara_preservados": outside,
        "pixels_mascara": int(mask.sum()), "bastoes": rods, "fonte_quente": lamp,
        "parede": {"status":"nao_avaliada", "motivo":"textura, relevo e material reconstruídos sem verdade de referência"},
        "gates_locais_aprovados": bool(local),
        "cena_integral_aprovada": False,
        "exportacao_experimental_exige_confirmacao": True,
        "limite": "Auditoria parcial de composição e luz; não prova recuperação óptica ou realismo."
    }
