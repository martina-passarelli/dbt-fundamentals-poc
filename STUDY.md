# Guida di studio: dbt Fundamentals e preparazione esame

Esercizi pratici sul progetto `poc`, in ordine. Ogni esercizio ha un comando di verifica. Da eseguire dalla cartella `project/` con il venv attivo (vedi README).

Fonti dei temi: documentazione ufficiale dbt (docs blocks, node selection) e pagina della certificazione Analytics Engineer. Le domande esatte del quiz di Fundamentals non sono pubbliche: la lista copre i temi del corso (models, sources, tests, docs, deployment) e quelli dell'esame piu' avanzato.

## Avanzamento

| Blocco | Stato |
|--------|-------|
| 1. Doc blocks | fatto |
| 2. Selezione dei nodi e tag | fatto |
| 3. Materializzazioni (ephemeral, incremental) | fatto |
| 4. Seeds e analyses | seed fatto, `analyses/` da fare |
| 5. Test avanzati | fatto (test generico `is_positive`, `severity`, `where`, `store_failures`) |
| 6. Packages | fatto (`dbt_utils`, `dbt deps`) |
| 7. Stato, defer, deployment | **da fare, ripartire da qui** |
| 8. Git | da fare |

Ripasso: quiz da 10 domande sui blocchi 1-6 fatto, tutte corrette. Un secondo round piu' difficile (domande a scenario, con snapshot, contracts e `state:modified`) e' da fare dopo il blocco 7.

## 1. Doc blocks (Documentation)

Descrizioni lunghe in un file `.md`, richiamate dai `.yml`.

1. Crea `models/marts/marketing/_marketing__docs.md`:
   ```
   {% docs dim_customers_lifetime_value %}
   Somma dei pagamenti con status `success` del cliente, in dollari.
   Vale 0 per i clienti senza ordini o con soli pagamenti falliti.
   {% enddocs %}
   ```
2. In `_marketing__models.yml`, sulla colonna `lifetime_value`:
   ```yaml
   description: '{{ doc("dim_customers_lifetime_value") }}'
   ```
3. Verifica: `dbt docs generate`, poi `dbt docs serve` e apri `dim_customers`.

Regole del nome: lettere, cifre e `_`, non puo' iniziare con una cifra. Il file `.md` deve stare in una cartella gia' tra i percorsi del progetto (qui `models/`).

## 2. Selezione dei nodi (`--select`)

Argomento molto presente nell'esame. Prova e osserva l'output con `dbt ls`:

| Selettore | Significato |
|-----------|-------------|
| `dbt ls -s +dim_customers` | il model e tutti i suoi antenati |
| `dbt ls -s stg_stripe__payments+` | il model e tutti i discendenti |
| `dbt ls -s +fct_orders+` | antenati e discendenti |
| `dbt ls -s 1+fct_orders` | solo i genitori diretti |
| `dbt ls -s @stg_stripe__payments` | discendenti piu' i loro antenati |
| `dbt ls -s path:models/staging` | per cartella |
| `dbt ls -s source:stripe+` | una source e cio' che ne dipende |
| `dbt ls -s "+fct_orders,+dim_customers"` | virgola = intersezione (solo i nodi in comune) |
| `dbt ls -s "stg_jaffle_shop__orders stg_stripe__payments"` | spazio = unione |
| `dbt ls -s resource_type:test,fct_orders` | solo i test di un model |
| `dbt ls --exclude path:models/marts` | esclusione |

Nota: `dbt ls` elenca anche sources e test. Per tag e config aggiungi `tags: [nightly]` a un model (o in `dbt_project.yml`) e prova `dbt ls -s tag:nightly`.

## 3. Materializzazioni

Quattro tipi da conoscere: `view`, `table`, `ephemeral`, `incremental`.

- **ephemeral**: nessun oggetto nel database, il model diventa una CTE in chi lo usa. Prova su `int_customer_payments`:
  ```sql
  {{ config(materialized='ephemeral') }}
  ```
  Esegui `dbt build` e controlla che in `poc.duckdb` la view non esista piu' ma `dim_customers` funzioni. Poi ripristina `view`.
- **incremental**: elabora solo le righe nuove. Schema:
  ```sql
  {{ config(materialized='incremental', unique_key='payment_id') }}
  select ... from {{ source('stripe', 'payment') }}
  {% if is_incremental() %}
  where created > (select max(created_at) from {{ this }})
  {% endif %}
  ```
  Provalo su una copia di `stg_stripe__payments`, per esempio `stg_stripe__payments_inc`. Primo run: tutto. Secondo run: nessuna riga nuova. Con `dbt build --full-refresh` ricostruisce da zero.
- **Gerarchia delle config** (domanda classica): il `config()` nel file SQL vince sul file `.yml`, che vince su `dbt_project.yml`.

## 4. Seeds e analyses

- **Seed**: un CSV in `seeds/` caricato con `dbt seed` e usato con `{{ ref('nome') }}`. Esercizio: `seeds/payment_methods.csv` con `payment_method,is_card` (credit_card, coupon, bank_transfer, gift_card), poi un model che lo unisce ai pagamenti.
- **Analyses**: SQL in `analyses/` che dbt compila ma non esegue. `dbt compile -s nome_analisi` e leggi `target/compiled/`.
- Differenza da ricordare: i seed sono per dati piccoli e statici, non per caricare dati di produzione.

## 5. Test avanzati

- Test generici con configurazione: `severity: warn`, `where`, `limit`, `store_failures: true`.
- **Test generico personalizzato**: file `tests/generic/is_positive.sql` con
  ```sql
  {% test is_positive(model, column_name) %}
  select * from {{ model }} where {{ column_name }} < 0
  {% endtest %}
  ```
  poi `data_tests: [is_positive]` su `fct_orders.amount`.
- Differenza singolare/generico: il singolare e' un file in `tests/` per un caso solo, il generico e' riusabile via `.yml`.

## 6. Packages

`packages.yml` in `project/`:
```yaml
packages:
  - package: dbt-labs/dbt_utils
    version: [">=1.1.0", "<2.0.0"]
```
Poi `dbt deps`. Prova `dbt_utils.unique_combination_of_columns` come test. Se `dbt deps` fallisce, il motivo probabile e' la rete aziendale (scarica da hub.getdbt.com o GitHub), non il progetto.

## 7. Deployment, stato e CI (in locale)

Nel corso si usano ambienti e job della piattaforma dbt. In locale li simuli con i target:

1. `dbt build --target prod` crea l'ambiente di produzione.
2. Salva lo stato: copia `target/manifest.json` in `prod_state/`.
3. Modifica un model e lancia `dbt build -s state:modified+ --state prod_state`: costruisce solo cio' che e' cambiato e i suoi discendenti (e' la base della CI "slim").
4. **Defer**: `--defer --state prod_state` fa leggere a un model di dev i genitori non ricostruiti da prod.
5. **Job simulato**: un file `deploy.bat` che esegue `dbt source freshness`, `dbt build --target prod` e `dbt docs generate`.

Concetti da sapere a parole: environment (dev/prod/CI), job (comandi pianificati o su evento), artifact (`manifest.json`, `run_results.json`, `catalog.json`), differenza tra `dbt run`, `dbt test` e `dbt build`.

## 8. Git (quando versioni)

Branch per funzionalita', commit, pull request, merge su `main`. Un `git init` nella cartella `dbt-poc` basta, il `.gitignore` e' pronto.

## Ripasso a domande

Prova a rispondere senza guardare:
1. Differenza tra `ref()` e `source()`?
2. Cosa fa `dbt build` che `dbt run` non fa?
3. Quando un test singolare passa?
4. Cosa produce un model `ephemeral` nel database?
5. Cosa seleziona `+fct_orders,+dim_customers`?
6. Dove si definisce la materializzazione e quale livello vince?
7. A cosa serve `loaded_at_field`?
8. Differenza tra seed e source?
