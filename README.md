# Sudh Desi product reconciliation

The updater applies validated prices and adds compatible deliveries to existing stock. Open docs/Assignment_Documentation.pdf for the nine decisions. The supplied output is ready to inspect without installing Python.

## Run locally

Use Python 3.10+ (tested with 3.12). From the extracted project directory, in Windows Command Prompt, run

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python main.py --product "input/Product Details XL.xls" --farmer "input/Farmer Extract XL.xls" --output output
```

If Windows has only the py launcher, use py -3 instead of python to create the environment. Once installed, double-click run.bat. On macOS or Linux run the following.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
sh run.sh
```

Dependencies need a package index or local wheel cache at setup. All matching runs locally. Close open output files in Excel before replacing them. Use a new output directory to keep previous results.

```sh
python main.py --dry-run --verbose
python main.py --config config/settings.json --auto 92 --review 75 --margin 7 --output trial
python main.py --product-sheet Products --farmer-sheet "Product Orders" --output trial2
python -m pytest -v
python verify_submission.py
```

Preview files go to output/preview. Full and Partial then describe proposals. The supplied-batch verifier has fixed original hashes and expected changes, so only use it with the included inputs and default results. The regular run validates future batches automatically.

## Results and controls

814 records, nine deliveries, two full updates, one price-only update, two ambiguous rows and four unmatched rows. No invalid or conflicting delivery rows. Three alias matches give 33.3% automatic coverage. No labelled accuracy benchmark exists. Five cells changed. Palak gained 45 bundles and Raw Banana gained four pieces. Held quantities are 10.5 kg, four bundles and four pieces. The included run passed 12 checks and 41 synthetic tests. See output/Execution_Summary.json for timing and output/Processing_Manifest.json for fingerprints, cells and settings.

| Delivery | Catalogue row | Decision |
|---|---:|---|
| Palak | 89 | Palak / Spinach, 990 to 1,035 bundles. Prices already 29 and 30. |
| Raw Banana | 527 | For Curry variant, sale 25 to 21, MRP 25, stock 1 to 5. |
| Yellow Capsicum | 517 | 0.25 kg equals 250 g. Sale 69 to 55 and MRP 70 to 55. The 500 g entry stays unchanged. |
| Papaya | 522 | Withhold. A 950–1,050 g piece has no exact conversion from kg. |
| Rose Apple | 68, 69 | Withhold. Neither 500 g nor 1 kg matches 250 g. |
| Cauliflower, Lettuce Green, Mint Leaves, Beetroot Ooty | — | No reliable entry. Check the catalogue before creating or mapping anything. |

## How it works

1. workbooks.py reads typed OOXML cells through OpenPyXL. Both .xls inputs are OOXML. No xlrd conversion is needed. True binary XLS must first be saved separately as XLSX. Use standard unencrypted XLSX files with numeric target cells. Unsupported cell encodings stop publication. Formula targets stay protected. The writer replaces only individual numeric XML values and adds a batch marker in the archive comment. It leaves worksheet formatting, workbook extensions and other parts intact.
2. engine.py normalizes Unicode, punctuation, case, word order and configured synonyms. Full phrases map before individual tokens. A product ID or SKU can be mapped on both sides. A conflicting identifier, duplicate ID, variant, brand or pack blocks automatic acceptance. Category is context only because the taxonomies differ. Numeric pack data takes priority over translated child descriptions. Grams and kilograms, litres and millilitres are comparable within their dimensions.
3. RapidFuzz scores canonical names using 55% character ratio, 30% token sort and 15% token set. Canonical equality scores 100. Scores below 75 are normally unmatched. A score of 92 or above needs a seven-point lead over compatible alternatives. Hard conflicts still block. These conservative thresholds are configurable heuristics. The engine scans all products per delivery, appropriate for this catalogue. Distinct minor spellings can still need manual review.
4. Decimal arithmetic preserves valid fields independently. Blank, zero or negative prices are held. An unsafe sale/MRP pair preserves both. Zero delivered adds nothing. Negative delivery holds the record. Missing stock or delivery keeps stock unchanged. Distinct compatible deliveries aggregate. Identical normalized delivery signatures or different incoming prices for the same target hold the group.
5. main.py stages results, compares every saved value and style, checks accepted prices and stock deltas, and verifies source hashes. reports.py creates the audit and review workbooks. The log is output/execution.log. ReportLab was used for the accompanying PDF. pytest runs synthetic unit and integration tests.

## Review and reuse

Change file paths with --product and --farmer. Edit config/settings.json to map headings, or pass --product-columns or --farmer-columns with a JSON object such as `{"qty":"Delivered Quantity"}` for the latter. The first 50 rows are scanned. Use id or sku as optional shared keys. Add only verified normalized phrases to config/aliases.json. Keep distinguishing colours, sizes and varieties.

Copy output/Manual_Review_Template.xlsx to decisions.xlsx outside output. Keep the hidden batch column and source rows intact. Enter a numeric catalogue row in I, choose APPROVE, REJECT or SKIP in J and add notes in K. Blank decisions keep automatic behavior. An approval requires a compatible candidate with score at least 50. It cannot override pack, identifier, variant, stock or price controls. Correct the source or add a verified alias when needed, then regenerate the template. A rejection or skip withholds the entire source row.

```sh
python main.py --decisions decisions.xlsx --output reviewed
```

Use the original baseline for review. The default single setting applies delivered quantities directly to matching one-unit packs. Yellow Capsicum has 2 kg delivered and eight 250 g packs. Stock has no explicit basis. Only after confirmation that stock counts sellable packs, set stock_basis to packs in a copy of the configuration in config/ and rerun against the original. This divides delivery by pack size and requires a whole pack count. No weight-to-piece conversion is inferred.

A fingerprint of sorted mapped delivery rows is recorded in the output workbook comment. The same batch on that output is rejected. Repeating from the original gives equivalent values. Re-saving in Excel can erase the marker. Changed or overlapping batches may escape detection, and two genuinely identical deliveries require external confirmation. Keep original files, batch manifests and previous reports. The system has no external transaction ledger.
