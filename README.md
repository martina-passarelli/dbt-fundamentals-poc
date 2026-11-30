# dbt-poc

Demo/POC locale per sperimentare con dbt (corso Fundamentals), con DuckDB come database.

Due modalita' di esecuzione:

- **Locale (attiva)**: venv Python + `dbt-duckdb`. Nessun server, i database sono file `.duckdb`.
- **Docker (in sospeso)**: Postgres + `dbt-postgres` via `docker-compose.yml`. Il pull da Docker Hub e' bloccato dalla rete aziendale (proxy), quindi non utilizzabile.

## Struttura

```
dbt-poc/
├── .venv/                       # ambiente Python (ignorato da git)
├── docker-compose.yml           # modalita' Docker, non ancora usabile
├── profiles/
│   ├── profiles.yml             # target dev e prod (duckdb)
│   └── profiles_bigquery.example.yml   # esempio non attivo
├── raw_data/official/           # CSV ufficiali del corso
├── scripts/
│   ├── load_raw.py              # carica i CSV in project/raw.duckdb
│   └── refresh_viewer.py        # copia i database in viewer/ per DBeaver
├── viewer/                      # copie per DBeaver (ignorata da git)
└── project/                     # progetto dbt "poc"
    ├── models/
    │   ├── staging/{jaffle_shop,stripe}/   # stg_*, view, con sources e test
    │   ├── intermediate/                   # int_*, view
    │   └── marts/{finance,marketing}/      # fct_orders, dim_customers, tabelle (+ doc block)
    ├── seeds/payment_methods.csv           # seed con la mappatura dei metodi di pagamento
    ├── macros/cents_to_dollars.sql
    └── tests/
        ├── assert_fct_orders_amount_is_positive.sql   # test singolare
        └── generic/is_positive.sql                    # test generico personalizzato
```

## Lineage

```
raw.jaffle_shop.customers -> stg_jaffle_shop__customers -> dim_customers
raw.jaffle_shop.orders    -> stg_jaffle_shop__orders    -> int_customer_payments -> dim_customers
raw.stripe.payment        -> stg_stripe__payments       -> int_customer_payments, fct_orders
                          -> stg_stripe__payments       -> int_payments_with_method  (+ seed payment_methods)
                          -> stg_stripe__payments_inc   (esercizio: model incrementale, nessun dipendente)
```

Il progetto contiene 8 model, 1 seed, 26 test (generici, singolari e personalizzati) e 3 sources con freshness. `stg_stripe__payments` ha il tag `nightly`.

## Uso locale

Shell di riferimento: **Prompt dei comandi (cmd)**. Dalla cartella `project/`:

```bat
cd C:\Users\EPASSAM2R\POC-study\dbt-poc\project
..\.venv\Scripts\activate.bat
set DBT_PROFILES_DIR=..\profiles

dbt build
```

Dopo `activate.bat` il prompt mostra `(.venv)`. Le impostazioni valgono solo per il terminale corrente.

Comandi utili:

| Comando | Cosa fa |
|---------|---------|
| `dbt build` | run + test di tutto, nell'ordine delle dipendenze |
| `dbt build -s +dim_customers` | un model e tutto cio' da cui dipende |
| `dbt run` | solo i model (NON esegue i test) |
| `dbt test` | solo i test (non crea i model) |
| `dbt seed` | carica i CSV di `seeds/` |
| `dbt compile -s <model>` | genera l'SQL in `target/compiled/` |
| `dbt ls -s <selettore>` | elenca i nodi selezionati senza eseguirli |
| `dbt build -s tag:nightly` | solo i nodi con un tag |
| `dbt run -s <model> --full-refresh` | ricostruisce da zero un model incrementale |
| `dbt source freshness` | controlla l'aggiornamento delle sources |
| `dbt docs generate` + `dbt docs serve` | documentazione e lineage su http://localhost:8080 |

Con DuckDB l'output di `dbt run` mostra solo `OK` per i model, senza il numero di righe: per sapere cosa e' successo confronta i conteggi o leggi `target/run/`.

Senza attivare il venv, per un singolo comando:

```bat
..\.venv\Scripts\dbt.exe build --profiles-dir ..\profiles
```

`Activate.ps1` e `$env:` sono sintassi PowerShell e in cmd non funzionano (usa `activate.bat` e `set`).

Per ricreare l'ambiente:

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install dbt-duckdb
```

## Dati raw del corso (jaffle_shop)

I CSV ufficiali del corso (bucket `dbt-tutorial-public`) sono in `raw_data/official/` e vengono caricati da `scripts/load_raw.py` nel database `project/raw.duckdb`, che il profilo collega a dbt con l'alias `raw`. Cosi' i models del corso funzionano senza modifiche:

| Tabella | Righe | Colonne |
|---------|-------|---------|
| `raw.jaffle_shop.customers` | 100 | `id`, `first_name`, `last_name` |
| `raw.jaffle_shop.orders` | 99 | `id`, `user_id`, `order_date`, `status` |
| `raw.stripe.payment` | 120 | `id`, `orderid`, `paymentmethod`, `status`, `amount`, `created` |

`amount` e' in centesimi (la macro `cents_to_dollars` lo converte nello staging). Per ricaricare i dati (da `dbt-poc/`):

```bat
.venv\Scripts\python.exe scripts\load_raw.py
```

## Ambienti dev e prod

Il profilo ha due target, ognuno con il proprio database (stessi `raw` in sola lettura):

| Target | Database | Comando |
|--------|----------|---------|
| `dev` (default) | `project/poc.duckdb` | `dbt build` |
| `prod` | `project/poc_prod.duckdb` | `dbt build --target prod` |

`dbt source freshness` restituisce `ERROR STALE` in modo atteso: i dati sono del 2018.

## DBeaver (senza lock)

DuckDB ammette un solo processo sul file: se DBeaver tiene aperto `project\poc.duckdb`, dbt fallisce con "File is already open". Per evitarlo DBeaver legge **copie** dei database, mai i file di dbt.

1. Lancia dbt (`dbt build`).
2. Aggiorna le copie (da `dbt-poc/`):
   ```bat
   .venv\Scripts\python.exe scripts\refresh_viewer.py
   ```
   Le copie finiscono in `viewer\poc.duckdb` e `viewer\raw.duckdb`.
3. In DBeaver crea una connessione DuckDB sul file `viewer\poc.duckdb` e, nei *Bootstrap queries*, aggiungi:
   ```sql
   ATTACH 'C:/Users/EPASSAM2R/POC-study/dbt-poc/viewer/raw.duckdb' AS raw (READ_ONLY);
   ```
4. Dopo un nuovo build: **Disconnect** in DBeaver, riesegui lo script del punto 2 e riconnetti.

Lo script copia solo `poc.duckdb` e `raw.duckdb`: `poc_prod.duckdb` non e' incluso. Anche `dbt docs serve` apre il database: DBeaver deve essere disconnesso.

## Uso Docker (quando la rete lo consentira')

```bash
docker compose up -d postgres
docker compose run --rm dbt debug
```

Richiede un `profiles.yml` per Postgres (host `postgres`, utente/password `dbt`, db `analytics`) al posto di quello DuckDB.

## Stato del corso

Guida agli esercizi: `STUDY.md`. Ultimo build (dev): 8 model, 1 seed, 27 test, `PASS=35 WARN=1 ERROR=0`.

- [x] Ambiente locale dbt-duckdb e profili dev/prod
- [x] Sources, staging, intermediate e marts
- [x] Test generici e test singolare
- [x] Documentazione, lineage e doc blocks (`STUDY.md` blocco 1)
- [x] Freshness delle sources
- [x] Macro `cents_to_dollars`
- [x] Selezione dei nodi e tag (blocco 2)
- [x] Materializzazioni: ephemeral e incremental (blocco 3)
- [x] Seed (blocco 4). La parte `analyses/` non e' stata fatta
- [x] Test personalizzati e configurazioni: `severity`, `where`, `store_failures` (blocco 5)
- [x] Packages: `project/packages.yml` con `dbt_utils`, installato con `dbt deps` (blocco 6)
- [x] Quiz di ripasso (10 domande) sui blocchi 1-6: tutte corrette
- [ ] Stato e deployment (blocco 7): `state:modified`, `--defer`, job simulato con `.bat`
- [ ] Versionamento con git (blocco 8, non ancora inizializzato)
- [ ] Quiz finale del corso sul sito (richiede il sito)

## Da sistemare domani

- `models/staging/jaffle_shop/_jaffle_shop__models.yml`: nel test `accepted_values` di `status` manca `'returned'` (prova per vedere il `WARN`) e il `where` e' di prova. Ripristinare `values: ['completed', 'shipped', 'returned', 'return_pending', 'placed']` per tornare a 0 avvisi.
- `project/seeds/__seeds.yml` ha due underscore: rinominare in `_seeds.yml`.
- Cartella `analyses/` ancora vuota (parte del blocco 4).
- Il test singolare `assert_fct_orders_amount_is_positive.sql` e' ridondante con `is_positive`: si puo' cancellare.

## Note sul sito del corso

`learn.getdbt.com` risulta fuori servizio (errore 521), non per la rete locale: il learning path e' bloccato. Contatto indicato per il supporto: `support@getdbt.com`. Da una ricerca web risulta una scadenza del 23 dicembre 2026 per non perdere i progressi (da verificare sul sito quando torna). Alternative nel frattempo: playlist YouTube di dbt Fundamentals e il quickstart manuale `docs.getdbt.com/guides/manual-install`.

## Prossimo passo

Blocco 7 di `STUDY.md` (stato, `--defer`, deployment). In alternativa, un secondo quiz piu' difficile con domande a scenario, includendo snapshot, contracts e `state:modified`, che non sono ancora stati fatti.
