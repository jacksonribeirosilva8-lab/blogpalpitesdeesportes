# Blog Palpites de Esportes

Site estático (sem build) que se atualiza sozinho com palpites baseados em odds reais.

## Estrutura
- `index.html` — página do blog
- `css/styles.css` — todo o CSS
- `js/app.js` — lógica do site (filtros, busca, artigo, canvas halftone, blocos de afiliado)
- `js/posts.js` — **gerado**: `POSTS`, `UPCOMING` e `SITE_UPDATED`. Não edite à mão.
- `data/posts.json` — fonte dos posts (manuais + automáticos)
- `data/upcoming.json`, `data/archive.json` — "próximos jogos" e posts já expirados
- `img/posts/` — imagens dos posts (as automáticas reaproveitam as da mesma categoria)
- `scripts/update_posts.py` — a automação
- `tests/fixture_odds.json` — jogos de mentira para testar sem gastar créditos
- `.github/workflows/atualizar-palpites.yml` — roda o script todo dia

## Como a automação funciona
1. Busca jogos das próximas 48h e as odds na **The Odds API**.
2. Converte as odds de cada casa em probabilidade, tira a margem e faz a média.
3. Escolhe o palpite de maior probabilidade (com mínimo de 3 casas e odd mínima de 1,30).
   O número "Prob. do mercado" vem desse cálculo, nunca do texto gerado.
4. Pede ao **Claude** só o texto, com a ordem de usar apenas os dados enviados
   (sem inventar lesões, escalações, forma ou estatísticas) e de não prometer ganho.
   O texto passa por uma validação (4 parágrafos, sem "garantido", "sem risco" etc.).
   Se falhar duas vezes, o jogo é pulado em vez de publicar texto ruim.
5. Grava `data/posts.json` e `js/posts.js`, atualiza "Próximos jogos" e arquiva posts
   de jogos que já começaram.

Os posts manuais (`"source": "manual"`) nunca são mexidos. Os automáticos aparecem com
a assinatura "Redação Palpite · análise automatizada".

## Rodar na sua máquina
```bash
export ODDS_API_KEY="sua_chave"
export ANTHROPIC_API_KEY="sua_chave"      # sem ela, usa um texto-modelo simples
python3 scripts/update_posts.py --dry-run # só mostra o que faria
python3 scripts/update_posts.py           # grava
python3 -m http.server 8000               # abre em http://localhost:8000
```
Teste sem chaves nem créditos:
`python3 scripts/update_posts.py --mock tests/fixture_odds.json --no-llm --dry-run`

## Automatizar todo dia (GitHub Actions)
1. Suba esta pasta para um repositório no GitHub.
2. Em *Settings → Secrets and variables → Actions*, crie `ODDS_API_KEY` e `ANTHROPIC_API_KEY`.
3. O workflow roda todo dia às 06h (Brasília) e faz commit dos arquivos novos.
   Para rodar na hora: aba *Actions → Atualizar palpites → Run workflow*.
4. Publique o repositório onde preferir (por exemplo GitHub Pages). Se o OpenBot só serve
   arquivos, rode o script e envie a pasta atualizada (principalmente `js/posts.js`, `data/` e `img/`).

## Ajustes (variáveis de ambiente)
| Variável | Padrão | O que faz |
|---|---|---|
| `HORIZON_HOURS` | 48 | janela de jogos buscados |
| `MAX_NEW` | 6 | posts novos por execução |
| `MAX_SPORTS` | 6 | esportes consultados por execução |
| `MAX_AUTO` | 12 | posts automáticos mantidos no site |
| `EXPIRE_HOURS` | 6 | quanto tempo após o início do jogo o post sai do ar |
| `MIN_BOOKS` | 3 | mínimo de casas para confiar na média |
| `MIN_ODDS` | 1.30 | evita palpite com odd baixa demais |
| `ODDS_REGIONS` | eu | regiões de casas na The Odds API |
| `ANTHROPIC_MODEL` | claude-sonnet-5-5 | modelo usado no texto |

**Custo da The Odds API:** cada esporte consultado gasta créditos (1 por mercado e por região;
aqui são 2 para futebol, basquete e NFL). Com `MAX_SPORTS=6` e uma execução por dia dá ~360
créditos por mês. Confira os limites do seu plano no site da API.

## Editar à mão
- Trocar um post manual: edite `data/posts.json` e rode `python3 scripts/update_posts.py --build-only`.
- Cores: variáveis em `:root` no `css/styles.css`.
- Textos e links de afiliado: objeto `AFFILIATE` no `js/app.js`.

## Atenção (publicidade de apostas)
O site mostra aviso de publicidade, 18+ e jogo responsável em todo artigo. Mantenha isso, não
prometa ganho e confirme com um advogado se a casa divulgada é autorizada no Brasil e se os
textos promocionais seguem as regras de publicidade de apostas.
