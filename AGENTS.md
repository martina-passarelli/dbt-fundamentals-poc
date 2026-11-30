# AGENTS.md

Istruzioni per gli agenti AI che lavorano su questo repository.

## Contesto

POC locale per imparare dbt (corso Fundamentals). Non e' un progetto di produzione.

- Esecuzione attiva: venv Python `.venv/` con `dbt-duckdb` (database = file `.duckdb` in `project/`).
- Docker (`docker-compose.yml`, Postgres + `dbt-postgres`) e' predisposto ma non utilizzabile: il pull da Docker Hub e' bloccato dal proxy aziendale. Non tentare di aggirare proxy o policy di rete.

## Struttura

- `profiles/profiles.yml`: profilo `poc`, target `dev` (default, `poc.duckdb`) e `prod` (`poc_prod.duckdb`), adapter duckdb. Per produzione: `dbt build --target prod`.
- `profiles/profiles_bigquery.example.yml`: esempio non attivo, dbt non lo legge.
- `project/`: progetto dbt `poc`. I comandi dbt vanno lanciati da qui.
- `project/models/`: `staging/` (view), `intermediate/` (view), `marts/` (tabelle).
- `project/macros/`: macro Jinja. Le macro vanno qui e non in `models/`, dove dbt le tratterebbe come model.
- `project/seeds/`: CSV caricati con `dbt seed`, usati con `ref()`.
- `project/tests/`: test singolari. `tests/generic/` contiene i test generici personalizzati (`is_positive`).
- `STUDY.md`: guida agli esercizi per Fundamentals e per l'esame.
- `scripts/`: `load_raw.py` (carica i CSV in `raw.duckdb`) e `refresh_viewer.py` (copie per DBeaver).
- `docker-compose.yml`: modalita' Docker, per uso futuro.

## Comandi

L'utente lavora con il **Prompt dei comandi (cmd)** su Windows: fornisci comandi cmd, non PowerShell (niente `Activate.ps1` ne' `$env:`).

Setup della sessione, da `project/`:

```bat
..\.venv\Scripts\activate.bat
set DBT_PROFILES_DIR=..\profiles
dbt <debug|seed|run|test|build|compile|source freshness|docs generate>
```

Senza attivare il venv: `..\.venv\Scripts\dbt.exe <comando> --profiles-dir ..\profiles`.

Nella shell dell'agente (bash) usa lo stesso eseguibile con slash: `../.venv/Scripts/dbt.exe <comando> --profiles-dir ../profiles`.

DuckDB ammette un solo scrittore: se dbt riporta un errore di lock, il file `poc.duckdb` e' aperto altrove. DBeaver non deve mai aprire `project/*.duckdb`: usa le copie in `viewer/`, generate con `scripts/refresh_viewer.py` dopo ogni build. Se serve ispezionare i dati, leggi `viewer/` o chiedi all'utente di chiudere DBeaver.

## Dati raw

- CSV ufficiali del corso in `raw_data/official/`, caricati da `scripts/load_raw.py` in `project/raw.duckdb` (alias `raw` nel profilo, via `attach`).
- Tabelle disponibili: `raw.jaffle_shop.customers`, `raw.jaffle_shop.orders`, `raw.stripe.payment` (colonne `id`, `orderid`, `paymentmethod`, `status`, `amount` in centesimi, `created`).
- Non modificare `raw.duckdb` a mano: ricrealo con lo script.

## Convenzioni dbt

- Nome progetto e profilo: `poc` (devono combaciare tra `dbt_project.yml` e `profiles.yml`).
- Layer: `staging` (un model per tabella raw, prefisso `stg_<source>__<tabella>`, nessun join), `intermediate` (prefisso `int_`, join e aggregazioni di supporto), `marts` (prefissi `dim_` e `fct_`, tabelle).
- Nello staging usa `source()`, negli altri layer `ref()`. Mai nomi di tabella hardcoded.
- Ogni model ha descrizione e test (`unique`, `not_null` sulla chiave) nel file `_<cartella>__models.yml`. Le sources stanno in `_<source>__sources.yml`.
- Le conversioni centesimi/dollari passano dalla macro `cents_to_dollars`.
- Test: `unique` + `not_null` solo sulla chiave primaria del model (il grano), `relationships` sulle chiavi esterne. Esempio: in `int_payments_with_method` il grano e' `payment_id`, quindi `order_id` non e' unico.
- Configurazione di un test (`severity`, `where`, `store_failures`) va in `config:` dentro il test, allo stesso livello di `arguments:`. I `tags` di un model vanno in `config:`.
- Un `where` su un test che esclude tutte le righe rende il test sempre verde: verifica quante righe copre.
- `stg_stripe__payments_inc` e `payment_methods` sono esercizi di `STUDY.md` (incremental e seed): non rimuoverli senza chiederlo.
- `project/packages.yml` dichiara `dbt_utils`: dopo un clone o se `dbt_packages/` manca, esegui `dbt deps`. Senza, i test `dbt_utils.*` danno `'dbt_utils' is undefined`. `packages.yml` sta in `project/`, accanto a `dbt_project.yml`.
- `loaded_at_field` delle sources usa un `cast(... as timestamp)`, perche' le colonne raw sono di tipo `date`.
- SQL in minuscolo, CTE con nomi espliciti, un model per file.

## Regole

- Non fare commit ne' push: il repository non e' ancora versionato con git.
- Non scrivere credenziali reali; quelle in `docker-compose.yml` sono solo locali. Mai committare keyfile di service account.
- Dopo ogni modifica ai models esegui `dbt build` e riporta l'esito. `dbt run` non esegue i test.
- `dbt source freshness` dà `ERROR STALE` in modo atteso (dati del 2018): non e' un bug.
- Il `WARN 1` su `accepted_values` di `stg_jaffle_shop__orders` e' una prova in corso (manca `'returned'` nei valori): non correggerlo senza chiedere, l'utente lo ripristina.
- Modalita' di lavoro con l'utente: studia dbt da zero con questo progetto. Spiega il concetto, fai fare l'esercizio all'utente, poi verifica con `dbt build` e controlla i file. Se qualcosa non torna, verifica prima sui dati e non fidarti solo dell'output. Per i quiz usa `ask_user`, una domanda per volta.
- Il sito del corso `learn.getdbt.com` e' fuori servizio: l'utente studia con `STUDY.md` e con questo progetto.
- Non toccare `.venv/`, `target/`, `dbt_packages/`, `logs/`, `viewer/`, `*.duckdb` (artefatti generati).
