# FOTON Studio — Piloto de botões N10

A opção **Botões N10** na barra de status da janela principal começa desativada.
Ative para comparar, sem mudar callbacks, imagens, receitas, dados ou atalhos. Os botões
Abrir imagem, Mimetizar efeito, CAIN, Biblioteca de receitas, Exportar PNG,
Aplicar ajustes, Restaurar original e Editor não destrutivo recebem a camada.
Ao abrir o editor de ajustes, seus botões de arquivo, exportação, adição, seleção e
histórico recebem o mesmo modo. Desative a opção para restaurar os estilos anteriores
em ambas as janelas, sem reiniciar. A aparência original é mantida quando o backend
ttk não consegue instalar os elementos. O perfil não fica ligado por padrão.

## Motor reutilizável

`app/botoes_n10.py` implementa material analítico **2D**, em RGB linear,
cantos arredondados, reflexo superior contínuo e borda rasante
estilizada, bevel, sombra de contato. Não é refração medida nem path tracing.
Gera imagens RGBA antisserrilhadas com PIL e elementos ttk de nove partes, para não
deformar os cantos quando o botão cresce. O trecho central é uniforme e o padding real não deriva do recorte; isso evita emendas e aumento da altura. Os 14 estados/famílias são gerados uma
vez na janela; não há renderização contínua, captura do ponteiro ou acesso à GPU.
O foco tem contorno ciano, estados desativado/pressionado/hover são distinguíveis.
O texto conserva o controle nativo ttk e contraste central mínimo 4,5:1.
Sem animação contínua; modo clássico oferece redução visual imediata.
A aplicação não instala dependências novas, não muda o tema global, não substitui
widgets por Canvas e não usa arquivos de imagens de terceiros.

Para utilizar no próprio app: `camada = CamadaN10(root)`, `camada.registrar(botao,
"vidro")` para ação principal ou `"metal"` para ação secundária, e
`camada.ativar(True/False)`. Mantenha a instância viva durante a janela.
A seleção deve ser deliberada, não ativação indiscriminada de todos os controles.
A ciência da cor é aproximada: contraste WCAG calculado no centro e foco por
teclado; validação visual do usuário ainda necessária.

## Reproduzir provas

```sh
python -m unittest discover -s tests -v
xvfb-run -a -s "-screen 0 1600x1100x24" python -m ferramentas.evidencia_botoes_n10 evidencias_botoes_n10
```

O segundo comando entra no `app.__main__.main()` original, abre um PNG sintético,
usa controles e abre a mesa de ajustes pela interface. As capturas são da janela
Tk real, não uma maquete. O roteiro verifica reversão, estados, comando via espaço,
fallback, visibilidade da última ação e dimensões dos botões, integridade SHA-256 do original e segundo editor. O relatório tem hashes
das capturas. Homologação Windows física e preferência estética de Douglas
não são inferidas de CI.
