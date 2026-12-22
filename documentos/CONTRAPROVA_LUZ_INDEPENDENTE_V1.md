# FOTON · contraprova independente da memória de luz

**Decisão: não promover nem aplicar automaticamente.** Esta branch contém apenas prova e documentação. O motor e os dados de produção permanecem inalterados. Candidata congelada: `c34672a9be2a49fd0a4e01d29cf7baceeb2d1e5c`.

## Protocolo

- Regeração do treino oficial, 64 pares em 8 famílias, com os mesmos parâmetros do candidato; banco SQLite temporário. Nenhum par novo entra na memória. Sugestões repetidas deram o mesmo resultado.
- Seis famílias sintéticas próprias, sem pessoas, geradas por um renderer separado e sem sobreposição com famílias de treino ou teste oficiais. Conferência de hashes impede reaproveitar pixels do treino. 24 casos de brilho/contraste semelhante ao escopo do ajuste (inclui seis neutros); 24 casos de estresse com gama, facho local, compressão de canal ou perda de extremos. A corrupção de reserva foi calculada separadamente, sem usar os operadores da candidata para criar os defeitos. Não é captura de câmera real.
- Mesmo acesso à entrada e ao treino para memória, melhor receita global e heurística de percentis (mediana/amplitude calibradas no treino). Nenhuma recebe a imagem de referência durante a escolha. A referência só calcula a métrica. Resultado médio: MAE RGB normalizado de 0 a 1. Piora = MAE superior ao não alterar em mais de 0,002.

| Reserva | Casos | Não alterar | Percentis | Memória | Abstenções da memória | Pioras da memória |
|---|---:|---:|---:|---:|---:|---:|
| Brilho/contraste e neutros | 24 | 0,07087 | 0,03830 | 0,03891 | 5 | 4 |
| Fora do perfil | 24 | 0,12561 | 0,07701 | 0,09834 | 6 | 6 |

O melhor global de treino coincidiu com não alterar nesta prova. A memória venceu a heurística em 12/24 casos no recorte nominal e 7/24 no estresse, sem empates. Três das quatro pioras nominais ocorreram em pares neutros (referência idêntica à entrada); no mais extremo o erro adicional foi 0,08988. No estresse, o clipping excedente médio da memória foi 0,00064 contra zero da heurística. Guardas testadas: transparência e imagem de 7 px de largura causaram abstenção. Não há validação fotográfica em câmera real, GUI, instalador, Windows ou GPU.

## Reprodução

```sh
python -m pip install -r requirements-visao.txt
python -m ferramentas.prova_luz_reserva_independente /tmp/foton-reserva.json
FOTON_EXIGIR_VISAO=1 python -m unittest discover -s tests -v
```

O benchmark registrado usou Python 3.12 e Pillow 11.3.0. Logs e métricas por caso em `experiencias/homologacao_luz_independente_v1/`. A variante experimental deve continuar consultiva, com revisão lado a lado; não substituir o ajuste anterior.
