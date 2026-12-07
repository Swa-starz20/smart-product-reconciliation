# Input profile

Both files contain OOXML despite their .xls suffix. Both have one sheet, headers in row 1 and no merged cells. Counts below exclude empty rows. Types use Excel cell codes n (number), s (text) and f (formula).

## Farmer Extract XL.xls / Product Orders

9 records, 0 empty rows, 10 columns.

| Column | Types | Blank | Distinct populated | Outer spaces | Negative numbers |
|---|---|---:|---:|---:|---:|
| Product name | {'s': 9} | 0 | 9 | 0 | 0 |
| Product Category | {'s': 9} | 0 | 4 | 0 | 0 |
| Ordered Quantity | {'n': 9} | 0 | 5 | 0 | 0 |
| Delivered Qnty | {'n': 9} | 0 | 5 | 0 | 0 |
| Unit | {'s': 9} | 0 | 3 | 0 | 0 |
| Cost Price | {'n': 9} | 0 | 8 | 0 | 0 |
| Pack Size | {'n': 9} | 0 | 3 | 0 | 0 |
| Count of Pack | {'f': 9} | 0 | 9 | 0 | 0 |
| Sale Price | {'n': 9} | 0 | 6 | 0 | 0 |
| MRP | {'n': 9} | 0 | 7 | 0 | 0 |

## Product Details XL.xls / Products

814 records, 3 empty rows, 14 columns.

| Column | Types | Blank | Distinct populated | Outer spaces | Negative numbers |
|---|---|---:|---:|---:|---:|
| product_id | {'s': 797, 'n': 17} | 0 | 804 | 0 | 0 |
| parent_product_name | {'s': 814} | 0 | 516 | 55 | 0 |
| child_product_name | {'s': 814} | 84 | 217 | 216 | 0 |
| item_code | {'s': 786, 'n': 28} | 0 | 813 | 0 | 0 |
| price | {'n': 814} | 0 | 207 | 0 | 0 |
| mrp_price | {'n': 814} | 0 | 157 | 0 | 0 |
| stock | {'n': 814} | 0 | 111 | 0 | 0 |
| quantity | {'n': 814} | 0 | 40 | 0 | 0 |
| unit | {'s': 814} | 0 | 8 | 0 | 0 |
| type | {'s': 814} | 0 | 2 | 0 | 0 |
| Category | {'s': 814} | 0 | 15 | 0 | 0 |
| Sub-category | {'s': 814} | 0 | 33 | 4 | 0 |
| Brand | {'s': 813} | 1 | 2 | 0 | 0 |
| Status | {'s': 814} | 0 | 1 | 0 | 0 |

## Matching implications

The 814 records end at row 815. Rows 816–818 retain formatting only. The catalogue has 804 distinct product IDs and 813 distinct item codes. Ten IDs appear twice. Parent names recur across sizes and variants. One unit reads 250gm. No reliable identifier is shared with the delivery sheet.

All nine delivery names are distinct. Sale price, MRP and delivered quantity are populated and numeric. No delivery is negative or duplicated. Count of Pack contains nine division formulas. Ordered quantity exceeds delivery for Palak and Raw Banana. Only delivered quantities enter stock.

The catalogue mixes regional names, translated labels, extra spaces and pack descriptions. Category labels differ between sources, including Yellow Capsicum under Vegetables and Salads. Use the measured pack, name and variant together. Text such as Beetroot in a drink name or Flower in Banana Flower does not establish equivalence.

## Independent verification

11,452 cells checked. Styles match throughout. The other ten workbook parts are byte-identical. Every source row appears once. Verified changes follow.

| Cell | Before | After |
|---|---:|---:|
| G89 | 990 | 1035 |
| E517 | 69 | 55 |
| F517 | 70 | 55 |
| E527 | 25 | 21 |
| G527 | 1 | 5 |