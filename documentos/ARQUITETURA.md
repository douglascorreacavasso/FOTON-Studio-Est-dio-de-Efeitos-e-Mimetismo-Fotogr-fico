# FOTON Studio — arquitetura técnica V0.1 / desenho V1.2
Autor: Douglas Corrêa Cavasso. Editor profissional independente, sem LLM/difusão; grafo adaptativo interno, inspirado no Neural do autor. Núcleo atual: quatro operadores de ajuste, comparação original/prévia, calibração de par alinhado, receita persistente e exportação PNG. Não é Photoshop completo.
## Rede interna
Fonte consultada: LAB_Arch-Neural-v15 @ f1aef6eb6f35b3d57015b6bea22ac32302fff718, engine/01_v112_core.js (nós, arestas, persistência), shared/motor_receitas.js (primitivas e composição), engine/06_v154_aprendiz_meta.js (observação de falhas e expansão). Atribuição ao autor. Reimplementação Python especializada: não incorpora o JS original, cérebro pré-treinado nem conversas. A licença do projeto é proprietária; preservar autoria e autorização do proprietário; não redistribuir o cérebro integral. Interface futura para adaptador de grafo mediante contrato e revisão de código.
Modelo: nós operador/receita/contexto/evento; arestas composição, observação, ganho médio; experiência identificada por hashes de par e receita, idempotente. SQLite privado em LOCALAPPDATA; sem tela de grafo. Ajuste por busca limitada e avaliação do erro RGB em par alinhado; observações favoráveis e desfavoráveis. Dois originais distintos com melhoria são apenas candidato reutilizável, não validação independente. Não altera executável, não executa comandos aprendidos. A rede cresce por experiências de mimetismo registradas; aplicações manuais sem alvo não são rotuladas como sucesso. Futuro: descritores contextuais, ativação ponderada, seleção por contexto, validação separada, mecanismos de esquecimento por peso sem apagar histórico, revisão e rollback de receitas, limite de tamanho, backup e exportação de dados técnicos autorizados. 
## Layout e botões
| Região | V0.1 entregue | V1 planejado |
|---|---|---|
| Superior | Abrir imagem, Mimetizar efeito, Biblioteca de receitas, Exportar PNG | Novo projeto, Salvar projeto, Importar pasta, Desfazer/Refazer, zoom, modos de comparação |
| Esquerda | Original | ferramentas seleção, recorte, pincel, clone, máscara, transformação; biblioteca de ativos |
| Centro | Original / prévia em duas colunas | tela editável, comparação cortina, abas de documento e múltiplas vistas |
| Direita | sliders brilho, contraste, saturação, nitidez; Aplicar ajustes, Restaurar original | camadas, propriedades, máscara, mesclagem, histograma, curvas e LUT, pilha de efeitos |
| Inferior | status real e erro de calibração | histórico, fila, progresso e cancelamento, avisos |
| Biblioteca | lista de receitas, aplicar selecionada | buscar, filtrar por contexto, editar, duplicar, validar, exportar, reverter |
| Mesa de mimetismo | escolher par alinhado via diálogo | três painéis original/referência/reprodução, regiões protegidas, mapa de diferença, calibrar/validar/separar amostra |
| Modo aula | pendente | exemplos licenciados, etapas guiadas, sem gravar experiência por padrão |
## Arquitetura planejada
app/effects: operadores tipados; graph: experiência e pesos; interface desktop; futuro core de documentos/camadas, cor ICC, render por tiles, máscaras, grafo acíclico de filtros, fila e exportação, adaptadores EffectJob/EffectResult com hash e versão. Motor por biblioteca/CLI/API loopback autenticada para Criador de Conteúdo, Marketron, IMAGINE, VA, VID&A, Studio Games, PLAYER, XODÓ, ORIGAMI, ARTEZAO, MYSITE, CIS e OCROTA. Não substituir editores existentes até equivalência. UI Tkinter atual é fundação, não aparência final. 
## Distribuição e testes
Ícone exclusivo prisma e feixes ciano/dourado/violeta: SVG fonte e gerador PNG/ICO de 7 tamanhos; usado na janela, AppUserModelID único. CI Linux/Windows valida operadores, grafo e ícone; instalador único e atualização/rollback ainda pendentes. Imagens originais preservadas, PNG de saída novo, alpha mantido; limite 20 MP; não há gerenciamento de cor profissional, paralelismo ou edição em camadas nesta versão. Próximos marcos: testes visuais, interface responsiva, processamento em worker, 16 bancadas do desenho histórico, calibração multiescala e validação independente.


## Revisão V4 — combinação de motores (17/12/2026)
A especificação mais recente é complementada por [ARQUITETURA-COMBINADA-V4-20261217.md](ARQUITETURA-COMBINADA-V4-20261217.md), matriz operação→motor→contrato, integração própria/externa, bancadas e critérios de aceite. A correção de escopo de 17/12 prevalece; as funcionalidades históricas e testes anteriores permanecem. Este incremento é documental e não declara integrações implementadas.
