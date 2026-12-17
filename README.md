# FOTON Studio

Editor de efeitos e mimetismo fotográfico — fundação V0.1.0. Python 3.10+ e Tkinter. Instale `pip install -r requirements.txt`; execute `python -m app`. Autoteste `python -m app --autoteste`; testes `python -m unittest discover -s tests -v`. Grafo interno adaptativo local, sem tela própria. Ícone gerado ao iniciar e por `python -m ferramentas.gerar_identidade`. Não há instalador homologado nem editor profissional completo. [Arquitetura e botões](documentos/ARQUITETURA.md). Autor: Douglas Corrêa Cavasso.

## V0.6 — projetos em camadas
Mesa de camadas permite salvar e reabrir composições `.foton` (ZIP raster v1), sem sobrescrever projetos existentes. [Documento mestre e plano completo](documentos/FOTON-STUDIO-DOCUMENTO-MESTRE.md). [Notas da rodada](documentos/RODADA_PROJETOS_V0.6.md). A homologação Windows e os motores externos permanecem pendentes.

## V0.7 — laboratório fotográfico
Curvas tonais, histograma RGB, mimetismo por quantis, LUT JSON, máscara elíptica/importada/inversa, mapa de diferença, PSNR e lote cancelável. Abra **Laboratório fotográfico** no editor. [Escopo e limites](documentos/RODADA_FOTOGRAFIA_V0.7.md).

## V0.8 — engenharia óptica
Adaptadores reais opcionais OpenCV e scikit-image: `pip install -r requirements-visao.txt` para habilitar filtros CLAHE/bilateral, Canny, descritores e comparação SSIM/Delta E 2000. [Escopo](documentos/RODADA_VISAO_V0.8.md). Sem as dependências, o editor clássico continua funcionando.

## V0.9 — pacote desktop candidato
`instalador.json` fixa modo Python, identidade e versão. `GERAR_INSTALADOR.bat` gera candidato local Windows; CI `Instalador Windows candidato` compila, instala, executa autoteste do binário e desinstala. Não publicar como release estável antes da homologação. [Notas](documentos/RODADA_INSTALADOR_V0.9.md).

## V0.10 — editor não destrutivo
Nova mesa de ajustes com laço, varinha contígua, pincel, histórico, projeto de ajustes e exportação ICC. Prévia de arquivos grandes com libvips opcional (`pip install -r requirements-vips.txt`), fallback Pillow. Ver [rodada 1](documentos/RODADA_1_V0.10.md).
