# FOTON Studio — especificação das telas V1.3

**Estado:** V0.1: original/prévia, quatro ajustes, calibração por pares, biblioteca de receitas e exportação PNG; grafo adaptativo SQLite interno. Layout profissional ainda planejado.

Repositório: https://github.com/douglascorreacavasso/FOTON-Studio-Est-dio-de-Efeitos-e-Mimetismo-Fotogr-fico. Paleta: #22D3EE + #FBBF24 + #C084FC. [Padrão visual e ícones](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/23c0d7af034d31a1449f980b07d9dcd030b40118/planejamento/Marketron/PADRAO-VISUAL-E-ICONES-V1.3.md) · [Rede interna e Nerael](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/23c0d7af034d31a1449f980b07d9dcd030b40118/planejamento/Marketron/REDE-ESPECIALIZADA-NERAEL-V1.3.md).

## Mapa de telas e controles
| Tela | Posicionamento | Botões e ações | Critério de comportamento |
|---|---|---|---|
| Editor profissional | Ferramentas esquerda; canvas central; camadas direita; histórico inferior | Novo; Abrir; Salvar projeto; Selecionar; Pincel; Máscara; Desfazer; Refazer | Original imutável e revisão |
| Fotografia | Histograma, curvas, níveis e prévia | Exposição; Balanço; Curvas; LUT; Restaurar | Perfil de cor e limites |
| Efeitos | Galeria de efeitos e propriedades | Adicionar; Ajustar; Desativar; Comparar; Salvar receita | Pilha não destrutiva |
| Filtros | Lista operadores, parâmetros e prévia | Combinar; Reordenar; Testar; Guardar | Operadores permitidos |
| Mimetismo | Original/referência/reprodução; métricas | Abrir par; Alinhar; Proteger região; Calibrar; Validar | Sem alegação de efeito único |
| Laboratório | Sequência de operações, ensaios e scores | Configurar busca; Executar; Cancelar; Comparar; Promover candidato | Grafo cognitivo invisível, editor de receita não é rede neural |
| Iluminação | Canvas, máscaras e propriedades | Adicionar luz; Ajustar sombra; Brilho; Comparar | Simulação, não reconstrução 3D garantida |
| Texturas | Amostra, mapa e prévia | Extrair; Gerar tile; Aplicar; Exportar | Direitos e continuidade |
| Restauração | Antes/depois, região e ferramentas | Reduzir ruído; Clonar; Corrigir mancha; Revisar | Evitar perda de detalhe |
| Transformação | Guias e geometria | Recortar; Rotacionar; Perspectiva; Redimensionar | Preservar resolução/original |
| Receitas | Busca, versões, amostras e evidências | Aplicar; Duplicar; Validar; Exportar; Reverter | Candidato não é validado |
| Automação | Regras por contexto e prévia | Gravar ação; Testar regra; Aprovar lote | Sem sobrescrever originais |
| Processamento em massa | Lista arquivos, destino, fila e progresso | Importar pasta; Pré-validar; Iniciar; Pausar; Cancelar | Limites CPU/RAM e saídas separadas |
| Qualidade | Antes/depois e mapa de diferença | Medir; Inspecionar; Aceitar; Rejeitar | Método compatível com a referência |
| Integrações | Capacidades, contratos e jobs | Testar; Importar EffectJob; Exportar EffectResult | Autorização e hash |
| Modo Aula | Fotos de exercício e passos | Iniciar; Comparar; Repetir | Aprendizado real isolado |

## Navegação e aceite
Menu lateral por bancada, barra superior com nome/ícone e ação contextual, área central flexível, painel de propriedades quando necessário, rodapé com estado real. Abrir cada bancada com estado vazio, exemplo e operação real; validar pré-requisitos, ações, cancelamento, erro, retorno, persistência, foco e DPI. Cada botão terá teste e captura real quando implementado. Não exibir rede neural, nós ou arestas na interface. Aprendizado técnico em background, com histórico funcional e diagnóstico sem visualizar a topologia. Nenhuma captura ou botão planejado é evidência de implementação.
