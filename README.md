# TOTVS Copilot — Inteligência Conversacional para Vendas

Pipeline completo que utiliza IA (Llama 3 via Groq Cloud) para extrair insights acionáveis de transcrições de reuniões comerciais, identificando automaticamente **risco de churn**, **oportunidades de upsell** e **orçamentos na mesa**. Tudo apresentado em um **dashboard interativo** com Streamlit e um **chat conversacional** com os dados do banco.

## Arquitetura

O projeto segue um pipeline de 7 fases:

```
[Ingestão]        → Lê arquivos JSON de transcrições
    ↓
[SQLite]          → Salva em database/reunioes.db (sem duplicatas)
    ↓
[IA (Groq)]       → Analisa cada reunião com Llama 3 e gera insights
    ↓
[Insights]        → Salva em insights_reunioes (churn, venda, budget, sentimento)
    ↓
[Agente]          → Varre o banco e dispara alertas automáticos (regra-based)
    ↓
[Dashboard]       → Streamlit exibe métricas, tabelas e chat interativo
```

### Fases do Projeto

| Fase | Script | Descrição |
|------|--------|-----------|
| 1 | `scripts/pipeline.py` | Ingestão de JSONs → SQLite (deduplicação + move arquivos) |
| 2 | `scripts/analisador_ia.py` | IA (Llama 3/Groq) extrai produtos, churn, venda, persona, budget, sentimento |
| 3 | `scripts/relatorio_comercial.py` | Relatório executivo no terminal com métricas |
| 4 | `scripts/chat_comercial.py` | Chat conversacional via terminal com contexto dos dados |
| 5 | `scripts/agente_alerta.py` | Agente autônomo rule-based que simula disparos de alerta |
| 6 | `app.py` | Dashboard Streamlit unificando todas as fases |

## Tecnologias

- **Python 3.10+**
- **Streamlit** — Dashboard web interativo
- **SQLite** — Banco de dados local leve
- **Groq Cloud** — API de inferência (modelo `llama-3.3-70b-versatile`)
- **Pandas** — Manipulação de dados

## Instalação

### 1. Clone ou baixe o projeto

```bash
cd projeto_reunioes
```

### 2. Crie um ambiente virtual

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# ou
source venv/bin/activate       # Linux/Mac
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Configure a chave da API

Crie um arquivo `.env` na raiz do projeto:

```env
GROQ_API_KEY=sua_chave_aqui
```

Obtenha sua chave gratuita em [console.groq.com](https://console.groq.com).

## Uso

### Dashboard (recomendado)

```bash
streamlit run app.py
```

O dashboard abrirá em `http://localhost:8501` com:

- **Painel do Diretor** — Métricas, tabela de dados e resumo de sentimento
- **Agente Autônomo** — Alertas visuais de churn (vermelho) e upsell (verde)
- **TOTVS Copilot** — Chat com IA sobre seus clientes
- **Sidebar** — Upload de arquivos ou cole transcrições diretamente para análise

### Inserir nova transcrição

1. No dashboard, use a sidebar para **colar o texto** de uma reunião e clique em **"Salvar, Injetar e Analisar"**.
2. O sistema salva o arquivo, insere no banco e dispara a IA automaticamente.
3. O dashboard recarrega com os novos dados.

### Scripts individuais (terminal)

```bash
# Pipeline de ingestão (JSON → SQLite)
python scripts/pipeline.py

# Analisador IA (transcrições → insights)
python scripts/analisador_ia.py

# Relatório comercial
python scripts/relatorio_comercial.py

# Chat conversacional
python scripts/chat_comercial.py

# Agente autônomo
python scripts/agente_alerta.py
```

## Estrutura de Pastas

```
projeto_reunioes/
├── app.py                    # Dashboard Streamlit
├── .env                      # Chaves de API (não versionado)
├── requirements.txt
│
├── data/
│   ├── raw/                  # JSONs de entrada
│   └── processed/            # JSONs já processados
│
├── database/
│   └── reunioes.db           # Banco SQLite (não versionado)
│
├── scripts/
│   ├── ingestao.py           # Leitura e movimentação de arquivos
│   ├── banco.py              # Operações SQLite
│   ├── pipeline.py           # Orquestrador da Fase 1
│   ├── analisador_ia.py      # Motor de IA (Groq/Llama 3)
│   ├── relatorio_comercial.py # Relatório no terminal
│   ├── chat_comercial.py     # Chat via terminal
│   └── agente_alerta.py      # Agente autônomo de decisão
│
├── logs/
└── transcricoes/             # Transcrições coladas via dashboard
```

## Licença

MIT
