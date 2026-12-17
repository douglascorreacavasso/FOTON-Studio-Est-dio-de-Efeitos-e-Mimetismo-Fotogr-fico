# Catálogo de candidatos open source — 17/12/2026

Pesquisa de referências para reconstrução V2. P1 = prova prioritária, P2 = comparação/segunda etapa, P3 = especializada/opcional. Lista não exaustiva; links de projetos/documentação localizados ou candidatos complementares conhecidos, licença e revisão exata ainda precisam de auditoria. Nenhum download, instalação, fork ou integração é comprovado por esta lista. Verificar LICENSE/SPDX, dependências, pesos/modelos, segurança, plataforma, manutenção e termos de API antes de incorporar código ou redistribuir. Preferir CLI/API ou biblioteca compatível; licenças copyleft exigem avaliação própria. Manter núcleo local e sem IA generativa obrigatória.

| Projeto | Fonte | Aplicação | Prioridade |
|---|---|---|---|
| GIMP | https://gitlab.gnome.org/GNOME/gimp | Editor raster completo: camadas, máscaras, seleções, retoque | P1 |
| GIMP downloads | https://www.gimp.org/downloads/ | Distribuição oficial para testes comparativos; mesmo projeto GIMP | P1 |
| GEGL | https://gegl.org/ | Grafo de processamento não destrutivo; validar API e build | P1 |
| G'MIC | https://github.com/GreycLab/gmic | Motor de filtros programáveis e efeitos fotográficos | P1 |
| Krita | https://invent.kde.org/graphics/krita | Pincéis, máscaras, pintura, camadas; repositório oficial KDE | P2 |
| darktable | https://github.com/darktable-org/darktable | Pipeline RAW, luz, cor e máscaras | P1 |
| RawTherapee | https://github.com/RawTherapee/RawTherapee | Processamento RAW, correção e colorimetria | P2 |
| Graphite | https://github.com/GraphiteEditor/Graphite | Grafo procedural, edição não destrutiva | P2 |
| miniPaint | https://github.com/viliusle/miniPaint | Referência de ferramentas em canvas | P2 |
| PhotoCraft | https://github.com/storytold/photocraft | Editor Rust com proposta de compatibilidade PSD; maturidade a validar | P2 |
| OpenCV | https://github.com/opencv/opencv | Alinhamento, máscaras, segmentação clássica, geometria | P1 |
| scikit-image | https://github.com/scikit-image/scikit-image | Métricas de qualidade, histograma e filtros | P1 |
| libvips | https://github.com/libvips/libvips | Lotes e imagens grandes com baixo consumo de memória | P1 |
| ImageMagick | https://github.com/ImageMagick/ImageMagick | Conversão, composição e automatização de efeitos | P1 |
| Pillow | https://github.com/python-pillow/Pillow | Backend local já usado; compatibilidade e manipulação básica | P1 |
| OpenColorIO | https://github.com/AcademySoftwareFoundation/OpenColorIO | Gerenciamento de cor e LUT | P2 |
| LibRaw | https://github.com/LibRaw/LibRaw | Decodificação RAW; verificar licença da opção escolhida | P2 |
| psd-tools | https://github.com/psd-tools/psd-tools | Leitura de PSD; não promete round-trip integral | P2 |
| digiKam | https://www.digikam.org/ | Catalogação fotográfica e lotes | P2 |
| Inkscape | https://inkscape.org/ | Vetor e paths, tipografia e SVG | P2 |
| Hugin | https://hugin.sourceforge.io/ | Alinhamento e composição panorâmica | P3 |

## Plano de seleção e aceite
Benchmark GIMP/Krita/darktable + G'MIC; núcleo inicial OpenCV, scikit-image, Pillow, libvips. Alinhar original/referência, estimar transformações de cor, luz e textura, preservar regiões protegidas e validar resultado em fotos independentes. Testar 50 imagens em lote; não copiar ativos Photoshop. Não tratar filtro externo como integração verificada.

## Prova de integração
Registrar versão/commit, licença, interface, ambiente, entrada/saída, teste comparativo, latência, memória, falhas e rollback. Não declarar 100% sem evidência visual e funcional. Experiências de uso só entram no aprendizado quando registradas e validadas; não enviar dados privados ao repositório.
