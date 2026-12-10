# Tempo Integral API — Censo Escolar (Ceará 2023–2025)

API REST desenvolvida com **FastAPI** e **MongoDB** para ingestão, persistência, consulta e análise da evolução das matrículas em **tempo integral** na educação básica do estado do **Ceará (2023 a 2025)**, utilizando os microdados oficiais do Censo Escolar (INEP).

---

## 1. Arquitetura e Estrutura do Projeto

```text
tempo-integral-api/
├── app/                        # Código principal da aplicação FastAPI
│   ├── models/                 # Modelos Pydantic (entrada, saída e validação)
│   ├── routers/                # Rotas REST (CRUD e análises)
│   ├── services/               # Regras de negócio e pipelines de agregação
│   ├── utils/                  # Tratamento de erros, ObjectId e filtros
│   ├── config.py               # Configurações e variáveis de ambiente
│   ├── database.py             # Conexão com o MongoDB e referência às coleções
│   ├── logging_config.py       # Configuração de logs estruturados
│   └── main.py                 # Instância principal da aplicação FastAPI
├── dados/                      # Arquivos .zip originais do INEP (ignorados no Git)
├── scripts/                    # Scripts de ETL, carga no banco e criação de índices
│   ├── __init__.py             # Inicializador do pacote scripts
│   ├── inep_transformacao.py   # Leitura dos .zip do INEP, filtragem (CE) e limpeza
│   ├── importar_dados.py       # Inserção em lote nas coleções do MongoDB
│   └── criar_indices.py        # Criação de índices e benchmark com explain()
├── logs/                       # Arquivos de log da API
├── .env                        # Variáveis de ambiente locais (ignorado no Git)
├── .env.example                # Modelo de variáveis de ambiente
├── .gitignore                  # Arquivos e diretórios ignorados no versionamento
├── README.md                   # Documentação do projeto
└── requirements.txt            # Dependências do projeto
```

---

## 2. Modelagem do Banco de Dados (MongoDB)

O banco de dados `tempo_integral` é organizado em **5 coleções** que representam as entidades do domínio e seus relacionamentos (`1:N` e `N:N`):

| Coleção               | Descrição                                                                                                                                    | Relacionamento                                                                                 | Volume Importado (CE) |
| :-------------------- | :------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------- | :-------------------: |
| **`escolas`**         | Cadastro das escolas ativas do Ceará (`codigo_inep`, nome, município, dependência administrativa, localização e `programas_ids`).            | Entidade central (`1:N` com matrículas, infraestrutura e acompanhamentos; `N:N` com programas) | **8.034** documentos  |
| **`infraestrutura`**  | Condições físicas e recursos tecnológicos anuais de cada escola (biblioteca, refeitório, internet, quadra, laboratório, acessibilidade PcD). | `1:N` referenciada via `escola_codigo_inep` + `ano`                                            | **23.083** documentos |
| **`matriculas`**      | Quantitativo anual de matrículas totais e em tempo integral por etapa de ensino (Infantil, Fundamental AI/AF, Médio, EJA e Profissional).    | `1:N` referenciada via `escola_codigo_inep`                                                    | **31.335** documentos |
| **`programas`**       | Políticas públicas e programas de fomento à educação em tempo integral (ex.: `ETI_MEC`, `EEEP_CE`).                                          | `N:N` via lista de IDs em `escolas.programas_ids`                                              |   **2** documentos    |
| **`acompanhamentos`** | Registros de visitas técnicas, metas pactuadas e monitoramento das escolas vinculadas aos programas.                                         | `1:N` referenciada via `escola_codigo_inep` e `programa_codigo`                                |   **20** documentos   |

---

## 3. Como Executar o Projeto

### Pré-requisitos

- **Python 3.11+**
- **MongoDB** em execução localmente (`mongodb://localhost:27017`)
- Pacotes `.zip` dos Microdados do Censo Escolar do INEP (2023, 2024 e 2025)

### Passo 1 — Clonar o repositório e configurar o ambiente virtual

```bash
git clone <URL_DO_REPOSITORIO>
cd tempo-integral-api

python -m venv .venv
# No Windows:
.venv\Scripts\activate
# No Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### Passo 2 — Configurar as variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto baseado no `.env.example`:

```env
MONGO_URI=mongodb://localhost:27017
MONGO_DB=tempo_integral
```

### Passo 3 — Preparar os dados do INEP

Coloque os arquivos `.zip` originais do Censo Escolar dentro da pasta `dados/` na raiz do projeto:

```text
dados/
├── microdados_censo_escolar_2023.zip
├── microdados_censo_escolar_2024.zip
└── microdados_censo_escolar_2025_.zip
```

_(Observação: o script `inep_transformacao.py` lê automaticamente tanto o layout `microdados_ed_basica_AAAA.csv` de 2023/2024 quanto o layout `Tabela_Escola_2025_V2.csv` introduzido pelo INEP em 2025.)_

### Passo 4 — Importar os dados e criar os índices

```bash
python scripts/importar_dados.py
python scripts/criar_indices.py
```

### Passo 5 — Iniciar a API FastAPI

```bash
uvicorn app.main:app --reload
```

Acesse a documentação interativa (Swagger UI) em: **`http://127.0.0.1:8000/docs`**

---

## 4. Otimização de Consultas com Índices (`explain`)

Para acelerar filtros territoriais e séries temporais na coleção `matriculas`, foram criados índices simples e compostos nas coleções principais:

- `escolas`: índice único em `(codigo_inep)` e índice composto em `(municipio, dependencia_administrativa)`
- `infraestrutura`: índice único composto em `(escola_codigo_inep, ano)`
- `matriculas`: índices compostos em `(escola_codigo_inep, ano, etapa)` e `(ano, codigo_municipio)`

### Benchmark executado (`ano: 2024`, `codigo_municipio: "2304400"` — Fortaleza)

| Cenário                 | Estratégia (`stage`) | Documentos Examinados | Tempo de Execução | Redução de Leituras |
| :---------------------- | :------------------: | :-------------------: | :---------------: | :-----------------: |
| **Sem índice (antes)**  |      `COLLSCAN`      |        31.335         |       56 ms       |          —          |
| **Com índice (depois)** |  `FETCH` (`IXSCAN`)  |       **2.670**       |     **31 ms**     |     **-91,5%**      |

---

## 5. Principais Endpoints da API

- **CRUD completo** (`GET`, `POST`, `PUT`, `DELETE`) para `escolas`, `matriculas`, `infraestrutura`, `programas` e `acompanhamentos`.
- **Consultas com filtros avançados:** suporte a paginação (`skip`, `limit`), ordenação, projeção de campos e operadores MongoDB (`$in`, `$gt`, `$or`, `$regex`).
- **Agregações analíticas (`/analises`):**
  - Evolução anual das matrículas totais e em tempo integral no Ceará (2023–2025);
  - Ranking e variação percentual por município;
  - Comparativo de oferta entre zonas **Urbana × Rural** e por **dependência administrativa** (federal, estadual, municipal, privada);
  - Cruzamento entre oferta de tempo integral e indicadores de infraestrutura escolar.

---

## 6. Autores

- **João Pedro Mesquita Pereira** — Sistemas de Informação (UFC – Campus Quixadá)
- **José de Arimateia Borges** — Sistemas de Informação (UFC – Campus Quixadá)
- **Izabel Brito de Melo** — Sistemas de Informação (UFC – Campus Quixadá)
