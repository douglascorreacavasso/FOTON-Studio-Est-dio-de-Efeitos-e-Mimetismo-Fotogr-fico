# FOTON — QA3148 R2 (candidata experimental)
## Evidências
- QA3147 original: 14/17 novas provas. Três falhas reais de alinhamento e mapa antigo.
- R1: 17/17. R2: 18/18 (nova referência exige confirmação explícita de alinhamento), mais smoke focal de Clonar/Editar/Limpar 7/7, todos HTTP 200 e original preservado.
- Óptica real: SSIM 0,840568; ΔE00 médio 9,093436; histogramas de 12.288 pixels por canal, bordas 0–255. Motor fallback NumPy/OpenCV. Não declarar aprovação estética.
- Lote real: duas imagens válidas com dimensões preservadas e transparente rejeitada (200,200,400); projeto antes/depois idêntico e hashes dos originais intactos.
- Reabrir restaura os pixels e parâmetros exatos, invalida mapa/histograma antigo e solicita nova análise. Perfil sRGB inválido como P3 rejeitado; conversão P3 válida não testada.
- Uma interrupção do harness R2 por repetição de nome de arquivo (sem change) ocorreu antes do processamento; corrigida apenas a fixture e obteve 18/18. Guard de geração evita resultado de par antigo (corrida não testada independentemente).
## Candidata
Overlay: `web/studio.js` SHA256 14c6ede2d6df3e85da1ca780c942f80275f1a9a2106d71149d083d74a5bffd27
Base QA3147 JS: 8dd46a8e542df7f42f2009be8459e8a9cf0e205aeef4579b9c89fb470331dbfd
Backend idêntico: 298d99ddcc363f2dc6ee05607bc97ec59bfe38fefb97a4a3ae06cb9a9615cf60.
Use cópia isolada do backend QA3146/QA3147 e assets QA3147, aplique apenas JS. Não substitua pacote estável, nem execute instalador. Entrada real testada: `python -m app.studio --no-browser`, Edge headless loopback; somente fixtures sintéticas. Nenhum acesso externo prosseguiu.
Receipts e scripts inclusos, sem imagens pessoais, credenciais, instalação ou profiles do navegador.

## Proveniência e escopo deste branch
O HEAD de base Git é 2bafbb919d19bc0ca5bde178f5cbbccb7c8e9eef, que não contém o frontend experimental QA3147. Este branch é somente arquivo de documentação/aditivo, não integração executável, release ou instalador. Predecessor ZIP QA3147 SHA256 c935172f8d2f1fcf4733955446fe6c19ffc5f6ad3786b4807c14cc0182bd889e. A diferença unificada SHA256 61ef0fb2ad822bbbbb36b710a283564270dda481903ffea81f4f609bf2fbc27c foi reconstruída localmente sobre o arquivo QA3147 com hash pinado e resulta exatamente no SHA de QA3148 R2 acima. Recibo consolidado SHA256 e4e2d07d904d52b3d3da375d29632df96c12d96783c750e2fe527dce940ac38b. Os scripts geram fixtures sintéticas e usam backend local; a pasta de trabalho deve ser uma cópia descartável do backend pinado mais frontend QA3147, com patch aplicado. Não há screenshots, mídia, pacote instalado, credenciais ou dados privados neste branch.
