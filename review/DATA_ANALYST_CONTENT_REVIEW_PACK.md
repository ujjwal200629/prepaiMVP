# PrepAI — Data Analyst Content Review Pack (`DRAFT` Pending Approval)

> **Review Policy:** Every item below ships as `DRAFT`. In production (`APP_ENV=production`), PrepAI serves `APPROVED` items only. To approve reviewed items via the migrator-only gate, run `backend/scripts/approve_content.py` with your name (`--reviewer`) and review date (`--date YYYY-MM-DD`). Any subsequent content edit automatically reverts the item back to `DRAFT`.

- **Skills:** 48
- **Diagnostic Questions:** 24
- **Stage 2 Skill Check Items:** 96
- **Curated Official Resources:** 28

---

## 1. Curated Skills (`skills_v1.json`)

### 1.1 Spreadsheet Data Types & Formatting (`excel_data_types`)
- **Pillar:** `spreadsheets` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `15` | **Status:** `DRAFT`
- **Prerequisites:** _None (root skill)_
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.2 Text Cleaning (TRIM, CLEAN, SPLIT) (`excel_cleaning_trim`)
- **Pillar:** `spreadsheets` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `excel_data_types` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.3 Core Aggregations (SUM, AVERAGE, COUNTIFS) (`excel_basic_formulas`)
- **Pillar:** `spreadsheets` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `excel_data_types` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.4 Conditional Logic (IF, IFS, AND/OR) (`excel_conditional_logic`)
- **Pillar:** `spreadsheets` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `excel_basic_formulas` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.5 Lookups (XLOOKUP & INDEX/MATCH) (`excel_lookup_xlookup`)
- **Pillar:** `spreadsheets` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `excel_basic_formulas` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.6 Date & Time Calculations (`excel_date_time_calc`)
- **Pillar:** `spreadsheets` | **Difficulty:** `2` | **Core:** `False` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `excel_data_types` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.7 Input Validation & Error Guards (IFERROR) (`excel_data_validation`)
- **Pillar:** `spreadsheets` | **Difficulty:** `2` | **Core:** `False` | **Est. Mins:** `15` | **Status:** `DRAFT`
- **Prerequisites:** `excel_conditional_logic` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.8 PivotTables & Slicers (`excel_pivot_tables`)
- **Pillar:** `spreadsheets` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `excel_cleaning_trim` (must_have), `excel_basic_formulas` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.9 Descriptive Statistics in Sheets (`excel_descriptive_stats`)
- **Pillar:** `spreadsheets` | **Difficulty:** `2` | **Core:** `False` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `excel_basic_formulas` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.10 Structured KPI Summary Sheets (`excel_kpi_sheets`)
- **Pillar:** `spreadsheets` | **Difficulty:** `3` | **Core:** `False` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `excel_lookup_xlookup` (must_have), `excel_pivot_tables` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.11 SELECT, Filtering & Logical Predicates (`sql_select_where`)
- **Pillar:** `sql` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** _None (root skill)_
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.12 Sorting, Pagination & DISTINCT (`sql_order_limit`)
- **Pillar:** `sql` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `15` | **Status:** `DRAFT`
- **Prerequisites:** `sql_select_where` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.13 NULL Semantics, IS NULL & COALESCE (`sql_null_handling`)
- **Pillar:** `sql` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `sql_select_where` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.14 SQL Aggregates (COUNT, SUM, AVG, MIN/MAX) (`sql_aggregate_count_sum`)
- **Pillar:** `sql` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `sql_null_handling` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.15 Grouping & Filtering Groups (GROUP BY / HAVING) (`sql_group_by_having`)
- **Pillar:** `sql` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `sql_aggregate_count_sum` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.16 Conditional Bucketing with CASE WHEN (`sql_case_when`)
- **Pillar:** `sql` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `sql_group_by_having` (recommended)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.17 SQL String & Date Manipulation (`sql_string_date_funcs`)
- **Pillar:** `sql` | **Difficulty:** `2` | **Core:** `False` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `sql_select_where` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.18 INNER JOIN & Relational Keys (`sql_inner_join`)
- **Pillar:** `sql` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `sql_group_by_having` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.19 LEFT JOIN & Missing-Match (Anti-Join) Patterns (`sql_left_join_anti`)
- **Pillar:** `sql` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `sql_inner_join` (must_have), `sql_null_handling` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.20 Multi-Table Joins & Grain Preservation (`sql_multi_table_joins`)
- **Pillar:** `sql` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `sql_left_join_anti` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.21 Subqueries, IN & Correlated EXISTS (`sql_subqueries_in_exists`)
- **Pillar:** `sql` | **Difficulty:** `2` | **Core:** `False` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `sql_left_join_anti` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.22 Readable Query Pipelines with CTEs (WITH) (`sql_cte_with`)
- **Pillar:** `sql` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `sql_multi_table_joins` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.23 Window Functions: ROW_NUMBER & Top-N per Group (`sql_window_row_number`)
- **Pillar:** `sql` | **Difficulty:** `3` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `sql_cte_with` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.24 Window Ranking: RANK vs DENSE_RANK (`sql_window_rank_dense`)
- **Pillar:** `sql` | **Difficulty:** `3` | **Core:** `False` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `sql_window_row_number` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.25 Period-over-Period Analysis (LAG / LEAD) (`sql_window_lag_lead`)
- **Pillar:** `sql` | **Difficulty:** `3` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `sql_window_row_number` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.26 Running Totals & Moving Window Frames (`sql_window_running_totals`)
- **Pillar:** `sql` | **Difficulty:** `3` | **Core:** `False` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `sql_window_lag_lead` (recommended)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.27 Safe Deduplication Without Data Loss (`sql_dedup_patterns`)
- **Pillar:** `sql` | **Difficulty:** `3` | **Core:** `False` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `sql_window_row_number` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.28 SQL Grain Bugs & Result Validation (`sql_query_debugging`)
- **Pillar:** `sql` | **Difficulty:** `3` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `sql_multi_table_joins` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.29 Python Variables, Strings & Numeric Types (`py_variables_types`)
- **Pillar:** `python_basics` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `15` | **Status:** `DRAFT`
- **Prerequisites:** _None (root skill)_
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.30 Lists, Dictionaries & Sets (`py_lists_dicts`)
- **Pillar:** `python_basics` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `py_variables_types` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.31 Control Flow, Loops & Comprehensions (`py_loops_comprehensions`)
- **Pillar:** `python_basics` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `py_lists_dicts` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.32 Reusable Functions & Defensive Handling (`py_functions_scope`)
- **Pillar:** `python_basics` | **Difficulty:** `2` | **Core:** `False` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `py_loops_comprehensions` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.33 pandas Series, DataFrames & CSV Loading (`py_pandas_series_df`)
- **Pillar:** `python_basics` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `py_lists_dicts` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.34 Boolean Indexing, loc & iloc (`py_pandas_filtering`)
- **Pillar:** `python_basics` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `py_pandas_series_df` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.35 Missing Values & Type Conversion in pandas (`py_pandas_missing_values`)
- **Pillar:** `python_basics` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `py_pandas_filtering` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.36 pandas GroupBy & Named Aggregations (`py_pandas_groupby`)
- **Pillar:** `python_basics` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `py_pandas_missing_values` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.37 Merging & Reshaping DataFrames (`py_pandas_merge_join`)
- **Pillar:** `python_basics` | **Difficulty:** `3` | **Core:** `False` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `py_pandas_groupby` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.38 Exploratory Data Analysis Workflow (`py_eda_summary`)
- **Pillar:** `python_basics` | **Difficulty:** `3` | **Core:** `False` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `py_pandas_groupby` (must_have), `excel_descriptive_stats` (recommended)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.39 Defining Clear Business Metrics & Numerators (`bi_metric_definitions`)
- **Pillar:** `bi_storytelling` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** _None (root skill)_
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.40 Choosing the Right Visual for the Question (`bi_chart_selection`)
- **Pillar:** `bi_storytelling` | **Difficulty:** `1` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `bi_metric_definitions` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.41 Distributions, Mean vs Median & Outliers (`bi_distribution_outliers`)
- **Pillar:** `bi_storytelling` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `bi_chart_selection` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.42 Time-Series Trends & Seasonality Traps (`bi_time_series_trends`)
- **Pillar:** `bi_storytelling` | **Difficulty:** `2` | **Core:** `False` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `bi_chart_selection` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.43 Conversion Funnel & Drop-Off Diagnostics (`bi_funnel_analysis`)
- **Pillar:** `bi_storytelling` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `bi_metric_definitions` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.44 Cohort Retention Analysis (`bi_cohort_retention`)
- **Pillar:** `bi_storytelling` | **Difficulty:** `3` | **Core:** `False` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `bi_funnel_analysis` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.45 Executive Dashboard Layout & Filtering (`bi_dashboard_hierarchy`)
- **Pillar:** `bi_storytelling` | **Difficulty:** `2` | **Core:** `False` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `bi_chart_selection` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.46 Segment Drilldowns & Simpson's Paradox Awareness (`bi_root_cause_breakdown`)
- **Pillar:** `bi_storytelling` | **Difficulty:** `3` | **Core:** `True` | **Est. Mins:** `25` | **Status:** `DRAFT`
- **Prerequisites:** `bi_distribution_outliers` (must_have), `bi_funnel_analysis` (recommended)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.47 Actionable Recommendation Writing (`bi_executive_summary`)
- **Pillar:** `bi_storytelling` | **Difficulty:** `2` | **Core:** `True` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `bi_dashboard_hierarchy` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 1.48 Sampling Bias, Missingness & Metric Gaming (`bi_data_ethics_bias`)
- **Pillar:** `bi_storytelling` | **Difficulty:** `2` | **Core:** `False` | **Est. Mins:** `20` | **Status:** `DRAFT`
- **Prerequisites:** `bi_distribution_outliers` (must_have)
- **Author Note:** Original PrepAI Data Analyst node (DRAFT pending review).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

---

## 2. Baseline Diagnostic Questions (`diagnostic_questions_v1.json`)

### 2.1 `q_sql_where_and_or` (Pillar: `sql` | Difficulty: `1` | Status: `DRAFT`)
- **Tagged Skills:** `sql_select_where`
- **Verification:** _SQLite + PostgreSQL verified SQL example included_
- **Prompt:** Table `orders(id, city, amount)`: rows (1,'Pune',500), (2,'Delhi',200), (3,'Pune',100). What does `SELECT COUNT(*) FROM orders WHERE city = 'Pune' AND amount >= 200;` return?
- **Options:**
  - `a)` 1 **(CORRECT)**
  - `b)` 2
  - `c)` 3
  - `d)` 0
- **Correct Answer:** `a`
- **Explanation:** Only order 1 matches both city='Pune' and amount >= 200; order 3 has amount 100.
- **Source / Author Note:** Original PrepAI Phase 2 SQL item verified by SQLite+PG execution (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.2 `q_sql_null_count` (Pillar: `sql` | Difficulty: `1` | Status: `DRAFT`)
- **Tagged Skills:** `sql_null_handling`, `sql_aggregate_count_sum`
- **Verification:** _SQLite + PostgreSQL verified SQL example included_
- **Prompt:** Table `leads(id, phone)`: rows (1,'999'), (2,NULL), (3,'888'), (4,NULL). What does `SELECT COUNT(*), COUNT(phone) FROM leads;` return?
- **Options:**
  - `a)` 4 and 2 **(CORRECT)**
  - `b)` 4 and 4
  - `c)` 2 and 2
  - `d)` 2 and 4
- **Correct Answer:** `a`
- **Explanation:** COUNT(*) counts all 4 rows including NULLs, whereas COUNT(phone) skips NULL values and returns 2.
- **Source / Author Note:** Original PrepAI Phase 2 SQL item verified by SQLite+PG execution (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.3 `q_sql_coalesce_avg` (Pillar: `sql` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `sql_null_handling`
- **Verification:** _SQLite + PostgreSQL verified SQL example included_
- **Prompt:** Table `scores(id, pts)`: rows (1,10), (2,NULL), (3,20). What does `SELECT AVG(COALESCE(pts, 0)) FROM scores;` evaluate to?
- **Options:**
  - `a)` 15
  - `b)` 10 **(CORRECT)**
  - `c)` 30
  - `d)` NULL
- **Correct Answer:** `b`
- **Explanation:** COALESCE replaces NULL with 0 so all 3 rows contribute (10 + 0 + 20) / 3 = 10.
- **Source / Author Note:** Original PrepAI Phase 2 SQL item verified by SQLite+PG execution (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.4 `q_sql_having_filter` (Pillar: `sql` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `sql_group_by_having`
- **Verification:** _SQLite + PostgreSQL verified SQL example included_
- **Prompt:** Table `sales(rep, rev)`: rows ('A',40),('A',70),('B',90),('C',60),('C',60). How many reps return from `SELECT rep FROM sales GROUP BY rep HAVING SUM(rev) > 100;`?
- **Options:**
  - `a)` 1 (C only)
  - `b)` 2 (A and C) **(CORRECT)**
  - `c)` 3 (A, B, and C)
  - `d)` 0
- **Correct Answer:** `b`
- **Explanation:** Rep A sums to 110 and Rep C sums to 120; Rep B sums to 90 which fails HAVING SUM(rev) > 100.
- **Source / Author Note:** Original PrepAI Phase 2 SQL item verified by SQLite+PG execution (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.5 `q_sql_case_sum` (Pillar: `sql` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `sql_case_when`
- **Verification:** _SQLite + PostgreSQL verified SQL example included_
- **Prompt:** Table `tickets(id, status)`: (1,'open'),(2,'closed'),(3,'open'),(4,'pending'). What does `SELECT SUM(CASE WHEN status = 'open' THEN 1 ELSE 0 END) FROM tickets;` return?
- **Options:**
  - `a)` 2 **(CORRECT)**
  - `b)` 4
  - `c)` 1
  - `d)` 3
- **Correct Answer:** `a`
- **Explanation:** Conditional aggregation maps 'open' rows to 1 and non-open rows to 0, summing to 2.
- **Source / Author Note:** Original PrepAI Phase 2 SQL item verified by SQLite+PG execution (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.6 `q_sql_left_anti_join` (Pillar: `sql` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `sql_left_join_anti`
- **Verification:** _SQLite + PostgreSQL verified SQL example included_
- **Prompt:** Table `users(id)`: (1),(2),(3). Table `orders(id, user_id)`: (10,1),(11,1). What does `SELECT u.id FROM users u LEFT JOIN orders o ON o.user_id = u.id WHERE o.id IS NULL ORDER BY u.id;` return?
- **Options:**
  - `a)` Rows 2 and 3 **(CORRECT)**
  - `b)` Row 1 only
  - `c)` Rows 1, 2, and 3
  - `d)` Empty result
- **Correct Answer:** `a`
- **Explanation:** LEFT JOIN keeps unmatched users 2 and 3 with NULL order columns; filtering WHERE o.id IS NULL returns users with zero orders.
- **Source / Author Note:** Original PrepAI Phase 2 SQL item verified by SQLite+PG execution (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.7 `q_sql_join_fanout` (Pillar: `sql` | Difficulty: `3` | Status: `DRAFT`)
- **Tagged Skills:** `sql_multi_table_joins`, `sql_query_debugging`
- **Verification:** _SQLite + PostgreSQL verified SQL example included_
- **Prompt:** Order 1 has header amount=100 in `orders(id, amount)` and two rows in `order_items(id, order_id)`: (1,1),(2,1). What does `SELECT SUM(o.amount) FROM orders o JOIN order_items i ON i.order_id = o.id;` return?
- **Options:**
  - `a)` 100
  - `b)` 200 (duplicated across two line items) **(CORRECT)**
  - `c)` 50
  - `d)` 0
- **Correct Answer:** `b`
- **Explanation:** Joining a 1-row order header with 2 child line items duplicates the parent header row before SUM(), inflating 100 into 200.
- **Source / Author Note:** Original PrepAI Phase 2 SQL item verified by SQLite+PG execution (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.8 `q_sql_window_row_number` (Pillar: `sql` | Difficulty: `3` | Status: `DRAFT`)
- **Tagged Skills:** `sql_window_row_number`, `sql_cte_with`
- **Verification:** _SQLite + PostgreSQL verified SQL example included_
- **Prompt:** Table `tx(cust, amt)`: ('A',30),('A',80),('B',50). With `ROW_NUMBER() OVER (PARTITION BY cust ORDER BY amt DESC)`, which `amt` values keep `rn = 1`?
- **Options:**
  - `a)` 80 for A and 50 for B **(CORRECT)**
  - `b)` 30 for A and 50 for B
  - `c)` Only 80 for A
  - `d)` 80, 30, and 50
- **Correct Answer:** `a`
- **Explanation:** Partitioning by cust assigns rn=1 independently to the highest amount within each customer partition.
- **Source / Author Note:** Original PrepAI Phase 2 SQL item verified by SQLite+PG execution (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.9 `q_sql_rank_vs_dense_rank` (Pillar: `sql` | Difficulty: `3` | Status: `DRAFT`)
- **Tagged Skills:** `sql_window_rank_dense`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** Given descending scores [100, 90, 90, 80], what ranks does `DENSE_RANK()` assign compared to `RANK()` for score 80?
- **Options:**
  - `a)` DENSE_RANK assigns 3 while RANK assigns 4 **(CORRECT)**
  - `b)` Both assign 4
  - `c)` DENSE_RANK assigns 4 while RANK assigns 3
  - `d)` Both assign 3
- **Correct Answer:** `a`
- **Explanation:** After a tie at rank 2 (90, 90), RANK() leaves a gap and skips to 4, while DENSE_RANK() produces consecutive integers and assigns 3.
- **Source / Author Note:** Original PrepAI Phase 2 conceptual SQL item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.10 `q_xl_countifs` (Pillar: `spreadsheets` | Difficulty: `1` | Status: `DRAFT`)
- **Tagged Skills:** `excel_basic_formulas`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** Which Excel formula counts rows where Region (A2:A50) equals "West" AND Amount (B2:B50) is greater than 1000?
- **Options:**
  - `a)` =COUNTIFS(A2:A50, "West", B2:B50, ">1000") **(CORRECT)**
  - `b)` =COUNTIF(A2:A50, "West", B2:B50, >1000)
  - `c)` =SUMIFS(A2:A50, "West", B2:B50, ">1000")
  - `d)` =COUNTA(A2:A50="West")
- **Correct Answer:** `a`
- **Explanation:** COUNTIFS supports multiple criteria ranges with quoted comparison operators such as ">1000".
- **Source / Author Note:** Original PrepAI Phase 2 spreadsheet item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.11 `q_xl_text_types` (Pillar: `spreadsheets` | Difficulty: `1` | Status: `DRAFT`)
- **Tagged Skills:** `excel_data_types`, `excel_cleaning_trim`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** Imported IDs in column A contain trailing spaces causing lookup mismatches. Which function strips leading, trailing, and repeated internal spaces?
- **Options:**
  - `a)` =TRIM(A2) **(CORRECT)**
  - `b)` =LEFT(A2, 5)
  - `c)` =LEN(A2)
  - `d)` =ROUND(A2, 0)
- **Correct Answer:** `a`
- **Explanation:** TRIM removes leading/trailing spaces and collapses extra internal spaces between words.
- **Source / Author Note:** Original PrepAI Phase 2 spreadsheet item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.12 `q_xl_if_nested` (Pillar: `spreadsheets` | Difficulty: `1` | Status: `DRAFT`)
- **Tagged Skills:** `excel_conditional_logic`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** If cell C2 is 75, what does `=IF(C2>=80, "Pass", IF(C2>=60, "Borderline", "Retry"))` return?
- **Options:**
  - `a)` Borderline **(CORRECT)**
  - `b)` Pass
  - `c)` Retry
  - `d)` TRUE
- **Correct Answer:** `a`
- **Explanation:** 75 fails >=80 so Excel evaluates the inner IF, where 75 >= 60 returns "Borderline".
- **Source / Author Note:** Original PrepAI Phase 2 spreadsheet item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.13 `q_xl_xlookup_advantage` (Pillar: `spreadsheets` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `excel_lookup_xlookup`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** Why does `XLOOKUP` avoid a common `VLOOKUP` breakage when a new column is inserted inside the table?
- **Options:**
  - `a)` XLOOKUP references separate lookup and return ranges instead of a hard-coded column index number **(CORRECT)**
  - `b)` XLOOKUP always sorts the lookup column alphabetically before matching
  - `c)` XLOOKUP can only return numeric values
  - `d)` VLOOKUP automatically skips exact matches unless range_lookup is omitted
- **Correct Answer:** `a`
- **Explanation:** VLOOKUP relies on a positional column index number (e.g., 3), which breaks if columns shift, whereas XLOOKUP binds explicitly to the return range.
- **Source / Author Note:** Original PrepAI Phase 2 spreadsheet item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.14 `q_xl_pivot_granularity` (Pillar: `spreadsheets` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `excel_pivot_tables`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** In a PivotTable showing average order discount per store, why can placing a raw pre-computed "%" column inside AVERAGE mislead analysts across stores of different sizes?
- **Options:**
  - `a)` An unweighted average of percentages ignores order volume weights; weighted total discount / total gross sales is needed **(CORRECT)**
  - `b)` PivotTables cannot compute averages on columns formatted as percentages
  - `c)` Slicers erase negative rows during AVERAGE calculation
  - `d)` PivotTables automatically apply MEDIAN instead of AVERAGE
- **Correct Answer:** `a`
- **Explanation:** Averaging ratios across rows gives tiny and huge orders equal weight; calculated fields summing numerator and denominator preserve true rate weights.
- **Source / Author Note:** Original PrepAI Phase 2 spreadsheet item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.15 `q_py_dict_lookup` (Pillar: `python_basics` | Difficulty: `1` | Status: `DRAFT`)
- **Tagged Skills:** `py_lists_dicts`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** Given `counts = {"sql": 4}`, which call safely returns `0` instead of raising `KeyError` when looking up `"excel"`?
- **Options:**
  - `a)` counts.get("excel", 0) **(CORRECT)**
  - `b)` counts["excel"]
  - `c)` counts.pop("excel")
  - `d)` counts.index("excel")
- **Correct Answer:** `a`
- **Explanation:** dict.get(key, default) returns the fallback default when the key is missing without mutating or raising KeyError.
- **Source / Author Note:** Original PrepAI Phase 2 Python item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.16 `q_py_list_comp` (Pillar: `python_basics` | Difficulty: `1` | Status: `DRAFT`)
- **Tagged Skills:** `py_loops_comprehensions`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** What does `[x * 2 for x in [1, 2, 3] if x > 1]` evaluate to in Python?
- **Options:**
  - `a)` [4, 6] **(CORRECT)**
  - `b)` [2, 4, 6]
  - `c)` [2, 3]
  - `d)` [1, 4, 6]
- **Correct Answer:** `a`
- **Explanation:** The filter `if x > 1` keeps 2 and 3, then `x * 2` transforms them to [4, 6].
- **Source / Author Note:** Original PrepAI Phase 2 Python item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.17 `q_py_pandas_filter` (Pillar: `python_basics` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `py_pandas_series_df`, `py_pandas_filtering`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** Which pandas expression filters DataFrame `df` for rows where `city == "Mumbai"` AND `revenue >= 500`?
- **Options:**
  - `a)` df[(df["city"] == "Mumbai") & (df["revenue"] >= 500)] **(CORRECT)**
  - `b)` df[df["city"] == "Mumbai" and df["revenue"] >= 500]
  - `c)` df.where("city = Mumbai", "revenue >= 500")
  - `d)` df.iloc["Mumbai", 500]
- **Correct Answer:** `a`
- **Explanation:** Elementwise boolean Series conditions in pandas must use `&` with parentheses around each comparison, not Python's scalar `and`.
- **Source / Author Note:** Original PrepAI Phase 2 Python/pandas item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.18 `q_py_pandas_missing` (Pillar: `python_basics` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `py_pandas_missing_values`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** Why should an analyst avoid blindly calling `df.dropna()` across an entire wide table before inspecting missingness per column?
- **Options:**
  - `a)` One sparse optional column can cause dropna() to discard most valid rows across unrelated metrics **(CORRECT)**
  - `b)` dropna() converts all numeric columns into strings
  - `c)` dropna() raises an error whenever fewer than 50% of rows contain NaN
  - `d)` dropna() replaces NaN values with 0 silently
- **Correct Answer:** `a`
- **Explanation:** By default df.dropna() drops any row containing at least one NaN in any column, which can wipe out valid records and introduce selection bias.
- **Source / Author Note:** Original PrepAI Phase 2 Python/pandas item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.19 `q_py_pandas_groupby` (Pillar: `python_basics` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `py_pandas_groupby`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** What does `df.groupby("dept")["salary"].agg(["count", "median"])` compute?
- **Options:**
  - `a)` Non-null salary count and median salary for each distinct department **(CORRECT)**
  - `b)` Total sum of all columns regardless of department
  - `c)` A sorted list of employee names per department
  - `d)` Pairwise correlations between dept and salary
- **Correct Answer:** `a`
- **Explanation:** groupby("dept") partitions rows by dept and computes both count and median of salary per partition.
- **Source / Author Note:** Original PrepAI Phase 2 Python/pandas item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.20 `q_bi_chart_choice` (Pillar: `bi_storytelling` | Difficulty: `1` | Status: `DRAFT`)
- **Tagged Skills:** `bi_chart_selection`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** You need to compare monthly churn rate across 12 sequential months for two subscription tiers. Which visual choice communicates the trend cleanest?
- **Options:**
  - `a)` A two-series line chart with Month on the x-axis and Churn % starting at 0% on the y-axis **(CORRECT)**
  - `b)` 12 separate pie charts side by side
  - `c)` A 3D stacked area chart
  - `d)` An unsorted scatter plot of Month names
- **Correct Answer:** `a`
- **Explanation:** Multi-series line charts over ordered time axes make slope changes and cross-tier trend comparisons clear without pie/3D distortion.
- **Source / Author Note:** Original PrepAI Phase 2 BI item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.21 `q_bi_median_skew` (Pillar: `bi_storytelling` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `bi_distribution_outliers`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** Most delivery times sit between 25–35 minutes, but 2% of orders took 300+ minutes due to storms. Which summary metric best represents a typical customer's wait?
- **Options:**
  - `a)` Median (and p90/p95 reported separately for tail delays) **(CORRECT)**
  - `b)` Arithmetic mean alone without spread
  - `c)` Maximum value
  - `d)` Sum of all wait minutes
- **Correct Answer:** `a`
- **Explanation:** Extreme right-tail outliers pull the mean upward; pairing median with tail percentiles represents both typical and outlier experience.
- **Source / Author Note:** Original PrepAI Phase 2 BI item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.22 `q_bi_metric_denominator` (Pillar: `bi_storytelling` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `bi_metric_definitions`, `bi_funnel_analysis`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** A checkout team reports "Signup -> Payment" conversion jumped from 20% to 40%, while paid orders stayed flat. What denominator change explains this?
- **Options:**
  - `a)` Top-of-funnel signups dropped by half while existing high-intent buyers kept paying **(CORRECT)**
  - `b)` Payment processing latency increased by 40%
  - `c)` Average order value doubled without changing conversion
  - `d)` Pie charts rounded 20% up to 40%
- **Correct Answer:** `a`
- **Explanation:** A shrinking funnel denominator boosts a step-to-step conversion ratio even when absolute successful conversions remain unchanged.
- **Source / Author Note:** Original PrepAI Phase 2 BI item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.23 `q_bi_simpsons_paradox` (Pillar: `bi_storytelling` | Difficulty: `3` | Status: `DRAFT`)
- **Tagged Skills:** `bi_root_cause_breakdown`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** Both City A and City B improved retention quarter-over-quarter, yet overall company retention dropped. What most plausibly caused the drop?
- **Options:**
  - `a)` Traffic mix shifted heavily toward the lower-retention city (Simpson's Paradox / mix shift) **(CORRECT)**
  - `b)` SQL SUM() rounded percentages downward
  - `c)` Both cities actually had negative growth
  - `d)` Median retention always diverges from sum retention
- **Correct Answer:** `a`
- **Explanation:** When segment proportions shift substantially toward a lower-baseline segment, overall weighted averages can decline even as every individual segment improves.
- **Source / Author Note:** Original PrepAI Phase 2 BI item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 2.24 `q_bi_privacy_bias` (Pillar: `bi_storytelling` | Difficulty: `2` | Status: `DRAFT`)
- **Tagged Skills:** `bi_data_ethics_bias`, `bi_executive_summary`
- **Verification:** _Conceptual / analytical MCQ_
- **Prompt:** An optional user satisfaction survey gets replies mainly from angry callers and ultra-loyal promoters. Why shouldn't an analyst extrapolate the score as representative of all users?
- **Options:**
  - `a)` Voluntary response / self-selection bias over-represents extreme opinions and misses silent typical users **(CORRECT)**
  - `b)` Percentages over 100 responses require a 3D bar chart
  - `c)` Text comments cannot be stored in spreadsheets
  - `d)` Mean scores are always identical to median scores in surveys
- **Correct Answer:** `a`
- **Explanation:** Self-selected survey samples systematically exclude silent middle users, biasing average satisfaction estimates.
- **Source / Author Note:** Original PrepAI Phase 2 BI item (DRAFT).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

---

## 3. Stage 2 Comprehension Check Items (`skill_check_items_v1.json`)

### 3.1 `chk_excel_data_types_1` (Skill: `excel_data_types` — Spreadsheet Data Types & Formatting | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** A numeric ID column displays a small green triangle with values left-aligned in Excel. What usually causes SUM() on this range to return 0?
- **Options:**
  - `a)` The numbers are stored as text strings rather than numeric values **(CORRECT)**
  - `b)` The column width is too narrow for the font size
  - `c)` SUM() ignores integers above 100
  - `d)` Freeze Panes locks numeric cells
- **Correct Answer:** `a`
- **Explanation:** SUM() skips text-formatted strings inside ranges, so text-stored numbers evaluate to 0 until coerced back to numbers.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.2 `chk_excel_data_types_2` (Skill: `excel_data_types` — Spreadsheet Data Types & Formatting | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Why does importing leading-zero postal codes like '011001' as general numbers break downstream matching?
- **Options:**
  - `a)` General number parsing drops leading zeros, turning '011001' into 11001 **(CORRECT)**
  - `b)` Excel encrypts six-digit postal codes
  - `c)` Leading zeros cannot be stored as text in spreadsheets
  - `d)` PivotTables automatically round six-digit codes
- **Correct Answer:** `a`
- **Explanation:** Identifiers with meaningful leading zeros should be stored as text so spreadsheets preserve all characters cleanly.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.3 `chk_excel_cleaning_trim_1` (Skill: `excel_cleaning_trim` — Text Cleaning (TRIM, CLEAN, SPLIT) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Which Excel function specifically removes non-printing ASCII control characters (codes 0 to 31) from pasted text?
- **Options:**
  - `a)` CLEAN() **(CORRECT)**
  - `b)` ROUND()
  - `c)` COUNTIF()
  - `d)` LEN()
- **Correct Answer:** `a`
- **Explanation:** CLEAN() removes non-printable control characters, whereas TRIM() strips extra spaces.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.4 `chk_excel_cleaning_trim_2` (Skill: `excel_cleaning_trim` — Text Cleaning (TRIM, CLEAN, SPLIT) | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** After running TRIM("  Data   Ops  "), how many characters remain in the cleaned string?
- **Options:**
  - `a)` 8 **(CORRECT)**
  - `b)` 7
  - `c)` 10
  - `d)` 12
- **Correct Answer:** `a`
- **Explanation:** TRIM converts "  Data   Ops  " into "Data Ops" (4 + 1 + 3 = 8 characters), keeping a single space between words.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.5 `chk_excel_basic_formulas_1` (Skill: `excel_basic_formulas` — Core Aggregations (SUM, AVERAGE, COUNTIFS) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** When using SUMIFS(sum_range, criteria_range1, criteria1), which rule must all range arguments obey?
- **Options:**
  - `a)` Every criteria_range must have the exact same row/column dimensions as sum_range **(CORRECT)**
  - `b)` All criteria must be numeric only
  - `c)` The sum_range argument comes last
  - `d)` Blank rows inside criteria_range cause an immediate #REF! error
- **Correct Answer:** `a`
- **Explanation:** Mismatched dimensions between sum_range and criteria ranges produce #VALUE! in SUMIFS.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.6 `chk_excel_basic_formulas_2` (Skill: `excel_basic_formulas` — Core Aggregations (SUM, AVERAGE, COUNTIFS) | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** How does AVERAGE(A2:A5) differ from SUM(A2:A5)/4 when one of the four cells in A2:A5 is empty?
- **Options:**
  - `a)` AVERAGE divides only by the 3 non-empty numeric cells; dividing SUM by 4 treats the empty cell as 0 **(CORRECT)**
  - `b)` Both produce identical values in all cases
  - `c)` AVERAGE skips rows containing negative numbers
  - `d)` SUM/4 omits positive values over 100
- **Correct Answer:** `a`
- **Explanation:** Empty cells are excluded from the denominator in AVERAGE(), whereas hardcoding /4 effectively counts blanks as zero.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.7 `chk_excel_conditional_logic_1` (Skill: `excel_conditional_logic` — Conditional Logic (IF, IFS, AND/OR) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What does =AND(10>5, 3>8) return in Excel?
- **Options:**
  - `a)` FALSE **(CORRECT)**
  - `b)` TRUE
  - `c)` 1
  - `d)` #NAME?
- **Correct Answer:** `a`
- **Explanation:** AND returns TRUE only when every condition evaluates to TRUE; since 3>8 is FALSE, the result is FALSE.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.8 `chk_excel_conditional_logic_2` (Skill: `excel_conditional_logic` — Conditional Logic (IF, IFS, AND/OR) | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** When writing a tiered bonus formula with IFS(), why should threshold rules be ordered carefully from highest to lowest (or lowest to highest without gaps)?
- **Options:**
  - `a)` IFS evaluates tests sequentially and returns the result for the very first condition that matches TRUE **(CORRECT)**
  - `b)` IFS returns the average of all matching branches
  - `c)` IFS ignores decimal values unless sorted alphabetically
  - `d)` IFS evaluates only the last condition in the argument list
- **Correct Answer:** `a`
- **Explanation:** Because IFS stops at the first TRUE condition, an overly broad lower threshold placed first would swallow higher tiers.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.9 `chk_excel_lookup_xlookup_1` (Skill: `excel_lookup_xlookup` — Lookups (XLOOKUP & INDEX/MATCH) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** In XLOOKUP(lookup_value, lookup_array, return_array, [if_not_found]), what does setting the fourth argument to "Unmapped" achieve?
- **Options:**
  - `a)` Returns "Unmapped" gracefully instead of #N/A when the key is missing **(CORRECT)**
  - `b)` Sorts return_array alphabetically
  - `c)` Forces an approximate wildcard search
  - `d)` Locks lookup_array against edits
- **Correct Answer:** `a`
- **Explanation:** XLOOKUP has a built-in if_not_found parameter, replacing noisy nested IFERROR wrappers.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.10 `chk_excel_lookup_xlookup_2` (Skill: `excel_lookup_xlookup` — Lookups (XLOOKUP & INDEX/MATCH) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Can XLOOKUP look up a key in Column D and return a matching label stored to the left in Column A?
- **Options:**
  - `a)` Yes, because lookup_array and return_array are passed independently **(CORRECT)**
  - `b)` No, return_array must always lie to the right of lookup_array
  - `c)` Only if the workbook is saved as CSV
  - `d)` Only when lookup_array is sorted ascending
- **Correct Answer:** `a`
- **Explanation:** Unlike VLOOKUP, XLOOKUP decouples lookup_array and return_array so leftward lookups work naturally.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.11 `chk_excel_date_time_calc_1` (Skill: `excel_date_time_calc` — Date & Time Calculations | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** If cell A2 holds the Excel date 2026-03-01 and B2 holds 2026-03-11, what does =B2-A2 compute?
- **Options:**
  - `a)` 10 (the elapsed day count between the two serial dates) **(CORRECT)**
  - `b)` A #VALUE! error unless DATEDIF is used
  - `c)` 10 hours
  - `d)` 0.10 months
- **Correct Answer:** `a`
- **Explanation:** Excel stores calendar dates as whole serial day numbers, so subtracting two valid dates yields exact day differences.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.12 `chk_excel_date_time_calc_2` (Skill: `excel_date_time_calc` — Date & Time Calculations | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Which Excel function returns the last calendar day of the month N months away from start_date?
- **Options:**
  - `a)` EOMONTH(start_date, months) **(CORRECT)**
  - `b)` WEEKDAY(start_date)
  - `c)` NETWORKDAYS(start_date, months)
  - `d)` TRIM(start_date)
- **Correct Answer:** `a`
- **Explanation:** EOMONTH(date, 0) gives the end of the current month cleanly across 28-, 29-, 30-, and 31-day months.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.13 `chk_excel_data_validation_1` (Skill: `excel_data_validation` — Input Validation & Error Guards (IFERROR) | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why can wrapping a critical model formula blindly in IFERROR(formula, 0) hide real analytical bugs?
- **Options:**
  - `a)` It masks structural errors like #REF! or #NAME? as valid zeros **(CORRECT)**
  - `b)` IFERROR slows file saving by encrypting every cell
  - `c)` IFERROR only intercepts negative numbers
  - `d)` IFERROR changes date columns to text automatically
- **Correct Answer:** `a`
- **Explanation:** Blanket IFERROR(..., 0) turns broken references or typos into believable-looking zeros instead of surfacing alerts.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.14 `chk_excel_data_validation_2` (Skill: `excel_data_validation` — Input Validation & Error Guards (IFERROR) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What does applying a List Data Validation rule to an input column enforce?
- **Options:**
  - `a)` Users pick from controlled allowed values, reducing typo drift across categories **(CORRECT)**
  - `b)` Formulas calculate twice per edit
  - `c)` Blank rows are deleted on workbook open
  - `d)` Numeric formatting automatically switches to currency
- **Correct Answer:** `a`
- **Explanation:** Controlled drop-down lists prevent free-text category variations like 'Bengaluru' vs 'Bangalore' from splitting totals.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.15 `chk_excel_pivot_tables_1` (Skill: `excel_pivot_tables` — PivotTables & Slicers | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** When source rows are appended below a PivotTable's raw data range, what updates the PivotTable reliably?
- **Options:**
  - `a)` Converting the source into a structured Excel Table before creating the PivotTable, then choosing Refresh **(CORRECT)**
  - `b)` Changing cell font colors in the raw tab
  - `c)` Closing and reopening without refreshing or resizing range
  - `d)` Copying subtotal rows manually inside the raw sheet
- **Correct Answer:** `a`
- **Explanation:** Structured Tables expand their bounds automatically when new rows are added, ensuring Refresh captures them.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.16 `chk_excel_pivot_tables_2` (Skill: `excel_pivot_tables` — PivotTables & Slicers | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** In a PivotTable, how should you compute an accurate Gross Margin % across categories?
- **Options:**
  - `a)` Use a Calculated Field summing Profit divided by summed Revenue rather than averaging row-level % values **(CORRECT)**
  - `b)` Drag row-level Margin % into Values and pick Max
  - `c)` Use Count of Revenue divided by 100
  - `d)` Place Revenue in Filters and Profit in Columns
- **Correct Answer:** `a`
- **Explanation:** Ratios must aggregate numerator and denominator totals separately (weighted ratio) via a Calculated Field.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.17 `chk_excel_descriptive_stats_1` (Skill: `excel_descriptive_stats` — Descriptive Statistics in Sheets | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Which Excel function computes the 90th percentile of a continuous latency range A2:A100?
- **Options:**
  - `a)` =PERCENTILE.INC(A2:A100, 0.9) **(CORRECT)**
  - `b)` =STDEV.S(A2:A100, 90)
  - `c)` =MODE.SNGL(A2:A100)
  - `d)` =COUNTIF(A2:A100, 0.9)
- **Correct Answer:** `a`
- **Explanation:** PERCENTILE.INC takes k in [0, 1], so 0.9 computes the 90th percentile.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.18 `chk_excel_descriptive_stats_2` (Skill: `excel_descriptive_stats` — Descriptive Statistics in Sheets | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** When comparing spread across a sample subset vs the full census population, which standard deviation pair applies?
- **Options:**
  - `a)` STDEV.S for a sample; STDEV.P when every member of the population is present **(CORRECT)**
  - `b)` STDEV.P for small samples; MEDIAN for population spread
  - `c)` VAR.P gives standard deviation directly
  - `d)` IQR and MAX always equal STDEV.S
- **Correct Answer:** `a`
- **Explanation:** STDEV.S uses Bessel's correction (n-1 denominator) for sample estimation, whereas STDEV.P divides by N.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.19 `chk_excel_kpi_sheets_1` (Skill: `excel_kpi_sheets` — Structured KPI Summary Sheets | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Why should a monthly KPI workbook separate the 'Raw Data' tab, 'Assumptions' tab, and 'KPI Summary' tab?
- **Options:**
  - `a)` To keep raw exports immutable, centralize editable thresholds, and avoid hardcoding inputs inside summary formulas **(CORRECT)**
  - `b)` Excel forbids formulas inside tabs holding more than 50 rows
  - `c)` Multiple tabs reduce file compatibility with PivotTables
  - `d)` Separating tabs converts all formulas to static values
- **Correct Answer:** `a`
- **Explanation:** Separating raw inputs, parameters, and summary presentation keeps workbooks auditable and prevents broken ad-hoc edits.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.20 `chk_excel_kpi_sheets_2` (Skill: `excel_kpi_sheets` — Structured KPI Summary Sheets | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** What single check row belongs at the bottom of a regional revenue KPI summary table?
- **Options:**
  - `a)` A reconciliation formula comparing the sum of regional summary rows minus the Raw Data total (expecting 0.00) **(CORRECT)**
  - `b)` A random text note hiding rounding variance
  - `c)` A duplicated subtotal formatted in bold white text
  - `d)` A volatile NOW() timestamp
- **Correct Answer:** `a`
- **Explanation:** An explicit tie-out check row immediately reveals unmapped categories, filter bugs, or missing rows.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.21 `chk_sql_select_where_1` (Skill: `sql_select_where` — SELECT, Filtering & Logical Predicates | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Which WHERE clause reliably filters orders from 'Pune' or 'Delhi' whose amount exceeds 500?
- **Options:**
  - `a)` WHERE (city = 'Pune' OR city = 'Delhi') AND amount > 500 **(CORRECT)**
  - `b)` WHERE city = 'Pune' OR city = 'Delhi' AND amount > 500
  - `c)` WHERE city IN ('Pune' AND 'Delhi') AND amount > 500
  - `d)` WHERE city = 'Pune' AND city = 'Delhi' AND amount > 500
- **Correct Answer:** `a`
- **Explanation:** AND binds tighter than OR in SQL, so parentheses around OR conditions are essential to avoid letting cheap 'Pune' rows pass.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.22 `chk_sql_select_where_2` (Skill: `sql_select_where` — SELECT, Filtering & Logical Predicates | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** In logical SQL query processing order, does the SELECT alias created in SELECT amount * 1.18 AS gross work inside the WHERE clause of the same query?
- **Options:**
  - `a)` No, because WHERE runs before SELECT projections are evaluated **(CORRECT)**
  - `b)` Yes, WHERE runs after SELECT and ORDER BY
  - `c)` Yes, whenever amount is an integer
  - `d)` Only if LIMIT 10 is omitted
- **Correct Answer:** `a`
- **Explanation:** Logical evaluation goes FROM -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY, so WHERE cannot reference SELECT aliases directly.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.23 `chk_sql_order_limit_1` (Skill: `sql_order_limit` — Sorting, Pagination & DISTINCT | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Why should LIMIT N almost always be paired with a deterministic ORDER BY (including a unique tiebreaker like id)?
- **Options:**
  - `a)` Without ORDER BY or tiebreakers, tied or unsorted rows can return in arbitrary order across executions **(CORRECT)**
  - `b)` LIMIT fails with a syntax error unless ORDER BY includes two columns
  - `c)` ORDER BY executes before WHERE filtering
  - `d)` LIMIT removes duplicate rows automatically
- **Correct Answer:** `a`
- **Explanation:** Tables have no guaranteed storage order; a tiebreaker column ensures repeatable top-N slices and pagination.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.24 `chk_sql_order_limit_2` (Skill: `sql_order_limit` — Sorting, Pagination & DISTINCT | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What happens when you write SELECT DISTINCT city, country FROM customers?
- **Options:**
  - `a)` It deduplicates unique (city, country) combinations across both columns together **(CORRECT)**
  - `b)` It keeps only one row per country regardless of city
  - `c)` It drops NULL city rows before sorting
  - `d)` It returns counts per city automatically
- **Correct Answer:** `a`
- **Explanation:** DISTINCT applies to the entire projected column tuple, not just the first column.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.25 `chk_sql_null_handling_1` (Skill: `sql_null_handling` — NULL Semantics, IS NULL & COALESCE | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Why does WHERE phone != '999' fail to return rows where phone is NULL?
- **Options:**
  - `a)` Comparing NULL with != yields UNKNOWN, which WHERE filters out **(CORRECT)**
  - `b)` NULL equals empty string '' only in INNER JOIN
  - `c)` != only works on numeric columns
  - `d)` PostgreSQL throws a runtime division error on NULL
- **Correct Answer:** `a`
- **Explanation:** SQL three-valued logic treats NULL comparisons as UNKNOWN, so use IS NULL / IS NOT DISTINCT FROM to include NULL rows.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.26 `chk_sql_null_handling_2` (Skill: `sql_null_handling` — NULL Semantics, IS NULL & COALESCE | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What does COALESCE(NULL, discount, 0) return when discount is NULL vs when discount is 15?
- **Options:**
  - `a)` 0 when discount is NULL, and 15 when discount is 15 **(CORRECT)**
  - `b)` Always NULL because the first argument is NULL
  - `c)` 15 in both cases
  - `d)` An error if three arguments are passed
- **Correct Answer:** `a`
- **Explanation:** COALESCE returns the first non-NULL expression from left to right.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.27 `chk_sql_aggregate_count_sum_1` (Skill: `sql_aggregate_count_sum` — SQL Aggregates (COUNT, SUM, AVG, MIN/MAX) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Table t(val) has rows (10), (NULL), (20). What does AVG(val) return without COALESCE?
- **Options:**
  - `a)` 15 (ignores NULL, computes (10 + 20) / 2) **(CORRECT)**
  - `b)` 10 (treats NULL as 0, computes 30 / 3)
  - `c)` NULL
  - `d)` 30
- **Correct Answer:** `a`
- **Explanation:** SQL AVG ignores NULLs in both the sum and the count divisor.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.28 `chk_sql_aggregate_count_sum_2` (Skill: `sql_aggregate_count_sum` — SQL Aggregates (COUNT, SUM, AVG, MIN/MAX) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** How do you count distinct active buyers from an orders table containing multiple orders per buyer?
- **Options:**
  - `a)` SELECT COUNT(DISTINCT customer_id) FROM orders **(CORRECT)**
  - `b)` SELECT DISTINCT COUNT(customer_id) FROM orders
  - `c)` SELECT SUM(customer_id) FROM orders
  - `d)` SELECT COUNT(*) FROM orders
- **Correct Answer:** `a`
- **Explanation:** COUNT(DISTINCT col) counts unique non-NULL values rather than total order lines.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.29 `chk_sql_group_by_having_1` (Skill: `sql_group_by_having` — Grouping & Filtering Groups (GROUP BY / HAVING) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What is the key difference between WHERE and HAVING in a grouped query?
- **Options:**
  - `a)` WHERE filters individual rows before grouping; HAVING filters aggregated groups after GROUP BY **(CORRECT)**
  - `b)` HAVING runs before FROM joins
  - `c)` WHERE can reference SUM(amount) while HAVING cannot
  - `d)` They execute identically and are interchangeable
- **Correct Answer:** `a`
- **Explanation:** Row-level conditions should sit in WHERE so irrelevant rows never enter aggregation, leaving aggregate conditions for HAVING.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.30 `chk_sql_group_by_having_2` (Skill: `sql_group_by_having` — Grouping & Filtering Groups (GROUP BY / HAVING) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Why does `SELECT city, amount FROM orders GROUP BY city;` throw an error in standard SQL?
- **Options:**
  - `a)` amount is neither wrapped in an aggregate function nor included in GROUP BY **(CORRECT)**
  - `b)` city must appear last in SELECT
  - `c)` GROUP BY requires an ORDER BY clause
  - `d)` Single-column GROUP BY is forbidden
- **Correct Answer:** `a`
- **Explanation:** Every non-aggregated column in SELECT must appear in GROUP BY so each group resolves unambiguously.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.31 `chk_sql_case_when_1` (Skill: `sql_case_when` — Conditional Bucketing with CASE WHEN | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What does `CASE WHEN amt >= 100 THEN 'High' WHEN amt >= 50 THEN 'Mid' ELSE 'Low' END` return when amt = 120?
- **Options:**
  - `a)` 'High' (stops at the first matching WHEN branch) **(CORRECT)**
  - `b)` 'Mid' (evaluates all conditions and returns the last match)
  - `c)` 'Low'
  - `d)` NULL
- **Correct Answer:** `a`
- **Explanation:** CASE short-circuits on the first true WHEN clause, so order matters when ranges overlap.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.32 `chk_sql_case_when_2` (Skill: `sql_case_when` — Conditional Bucketing with CASE WHEN | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why does `COUNT(CASE WHEN status = 'paid' THEN 1 ELSE 0 END)` count unpaid rows too?
- **Options:**
  - `a)` COUNT counts both 1 and 0 because 0 is non-NULL; omitting ELSE (or using SUM) fixes it **(CORRECT)**
  - `b)` COUNT only works on text columns
  - `c)` CASE expressions always evaluate ELSE first
  - `d)` paid strings match empty values automatically
- **Correct Answer:** `a`
- **Explanation:** COUNT counts any non-NULL value including 0. Use SUM(CASE WHEN ... THEN 1 ELSE 0 END) or COUNT(CASE WHEN ... THEN 1 END).
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.33 `chk_sql_string_date_funcs_1` (Skill: `sql_string_date_funcs` — SQL String & Date Manipulation | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** In PostgreSQL, what does DATE_TRUNC('month', TIMESTAMPTZ '2026-08-19 14:35:00+00') return?
- **Options:**
  - `a)` The start timestamp of that month: '2026-08-01 00:00:00+00' **(CORRECT)**
  - `b)` Only the integer 8
  - `c)` The last day of August ('2026-08-31')
  - `d)` It strips the year and leaves '08-19'
- **Correct Answer:** `a`
- **Explanation:** DATE_TRUNC keeps the full chronological timestamp boundary aligned to the start of the requested unit for safe multi-year grouping.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.34 `chk_sql_string_date_funcs_2` (Skill: `sql_string_date_funcs` — SQL String & Date Manipulation | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why is GROUP BY EXTRACT(MONTH FROM created_at) risky across datasets spanning more than one year?
- **Options:**
  - `a)` It merges January 2025 and January 2026 together into a single '1' bucket **(CORRECT)**
  - `b)` EXTRACT returns negative numbers for December
  - `c)` PostgreSQL disallows EXTRACT inside GROUP BY
  - `d)` EXTRACT alters the underlying timestamps
- **Correct Answer:** `a`
- **Explanation:** EXTRACT(MONTH ...) drops the year, collapsing seasonal months across multiple years; use DATE_TRUNC('month', ...) for timelines.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.35 `chk_sql_inner_join_1` (Skill: `sql_inner_join` — INNER JOIN & Relational Keys | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What happens to a customer row in `customers` that has zero matching rows in `orders` during `customers INNER JOIN orders ON orders.customer_id = customers.id`?
- **Options:**
  - `a)` That customer is excluded from the result set **(CORRECT)**
  - `b)` That customer appears once with NULL order columns
  - `c)` SQL raises a foreign-key violation error
  - `d)` That customer duplicates for every other customer's order
- **Correct Answer:** `a`
- **Explanation:** INNER JOIN retains only rows where the join predicate matches on both sides.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.36 `chk_sql_inner_join_2` (Skill: `sql_inner_join` — INNER JOIN & Relational Keys | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Why is qualifying columns (`o.id` vs `u.id`) essential in joins across normalized tables?
- **Options:**
  - `a)` Shared column names like `id` or `created_at` trigger ambiguous column errors when unqualified **(CORRECT)**
  - `b)` Aliases double query memory unless tables are renamed
  - `c)` SQL ignores ON predicates without aliases
  - `d)` Unqualified names automatically convert INNER JOIN into CROSS JOIN
- **Correct Answer:** `a`
- **Explanation:** Explicit table aliases eliminate column ambiguity and clarify which entity owns each attribute.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.37 `chk_sql_left_join_anti_1` (Skill: `sql_left_join_anti` — LEFT JOIN & Missing-Match (Anti-Join) Patterns | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** In `SELECT u.id, COUNT(o.id) FROM users u LEFT JOIN orders o ON o.user_id = u.id AND o.status = 'paid' GROUP BY u.id`, why is `o.status = 'paid'` placed in `ON` rather than `WHERE`?
- **Options:**
  - `a)` Placing `o.status = 'paid'` in WHERE filters out users who had no paid orders (where `o.status` is NULL), turning the LEFT JOIN into an INNER JOIN **(CORRECT)**
  - `b)` WHERE does not allow string literals after LEFT JOIN
  - `c)` ON executes after GROUP BY
  - `d)` AND inside ON sorts rows ascending
- **Correct Answer:** `a`
- **Explanation:** Filtering right-table non-NULL attributes in WHERE removes unmatched NULL-padded left rows; keep non-anti predicates inside ON.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.38 `chk_sql_left_join_anti_2` (Skill: `sql_left_join_anti` — LEFT JOIN & Missing-Match (Anti-Join) Patterns | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** For a user with zero orders joined via `LEFT JOIN orders o`, what does `COUNT(*)` return vs `COUNT(o.id)`?
- **Options:**
  - `a)` COUNT(*) returns 1 (counting the padded row), whereas COUNT(o.id) returns 0 (skipping NULL) **(CORRECT)**
  - `b)` Both return 0
  - `c)` Both return 1
  - `d)` COUNT(o.id) throws a NULL division error
- **Correct Answer:** `a`
- **Explanation:** Always count the right table's primary key (`COUNT(o.id)`), never `COUNT(*)`, when counting matches after a LEFT JOIN.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.39 `chk_sql_multi_table_joins_1` (Skill: `sql_multi_table_joins` — Multi-Table Joins & Grain Preservation | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** When joining `campaigns` -> `leads` -> `orders` cleanly without inflating campaign budgets, how should budget sums be computed?
- **Options:**
  - `a)` Pre-aggregate orders to the lead or campaign grain first (or aggregate budgets at campaign grain) before joining **(CORRECT)**
  - `b)` Join all three tables raw and divide SUM(budget) by 3
  - `c)` Replace INNER JOIN with CROSS JOIN
  - `d)` Use DISTINCT inside ORDER BY
- **Correct Answer:** `a`
- **Explanation:** Pre-aggregating 1-to-many child tables before joining prevents multiplicative fanout across parent measures.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.40 `chk_sql_multi_table_joins_2` (Skill: `sql_multi_table_joins` — Multi-Table Joins & Grain Preservation | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Suppose Table A (grain: 1 row/customer) joins Table B (2 rows/customer) and Table C (3 payments/customer) directly on `customer_id`. At most how many rows per customer appear?
- **Options:**
  - `a)` 6 (2 x 3 Cartesian expansion within that customer) **(CORRECT)**
  - `b)` 5 (2 + 3)
  - `c)` 3
  - `d)` 1
- **Correct Answer:** `a`
- **Explanation:** Joining two independent 1-to-many child tables on the same parent creates a chasm trap with M x N rows per parent.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.41 `chk_sql_subqueries_in_exists_1` (Skill: `sql_subqueries_in_exists` — Subqueries, IN & Correlated EXISTS | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** What danger arises with `WHERE id NOT IN (SELECT referrer_id FROM users)` if any `referrer_id` is NULL?
- **Options:**
  - `a)` NOT IN returns zero rows because `id != NULL` evaluates to UNKNOWN **(CORRECT)**
  - `b)` SQL ignores NULLs cleanly inside NOT IN
  - `c)` NOT IN converts NULL into 0 automatically
  - `d)` Only numeric IDs fail; text IDs ignore NULL
- **Correct Answer:** `a`
- **Explanation:** NOT IN fails when the subquery produces any NULL; prefer NOT EXISTS or filter `WHERE col IS NOT NULL`.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.42 `chk_sql_subqueries_in_exists_2` (Skill: `sql_subqueries_in_exists` — Subqueries, IN & Correlated EXISTS | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why is EXISTS often safer/faster than IN when checking whether a user has at least one qualifying order?
- **Options:**
  - `a)` EXISTS short-circuits at the first matching child row and is immune to NULL trap issues **(CORRECT)**
  - `b)` EXISTS sorts the entire orders table automatically
  - `c)` EXISTS returns the maximum order amount
  - `d)` EXISTS modifies parent rows
- **Correct Answer:** `a`
- **Explanation:** Correlated EXISTS stops scanning as soon as one match is found and evaluates cleanly even with NULLs.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.43 `chk_sql_cte_with_1` (Skill: `sql_cte_with` — Readable Query Pipelines with CTEs (WITH) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What is a primary analytical benefit of structuring multi-step aggregations with CTEs (`WITH step1 AS (...), step2 AS (...)`)?
- **Options:**
  - `a)` Each CTE establishes a named, testable grain step before subsequent joins or rankings **(CORRECT)**
  - `b)` CTEs persist permanent tables onto disk automatically
  - `c)` CTEs bypass tenant isolation policies
  - `d)` CTEs allow omitting FROM clauses
- **Correct Answer:** `a`
- **Explanation:** CTEs let analysts read top-down, verify intermediate table grain cleanly, and isolate complex logic into modular steps.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.44 `chk_sql_cte_with_2` (Skill: `sql_cte_with` — Readable Query Pipelines with CTEs (WITH) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Can `step2` inside a single `WITH step1 AS (...), step2 AS (...)` block query `step1`?
- **Options:**
  - `a)` Yes, later CTEs in the same WITH clause can reference earlier CTEs **(CORRECT)**
  - `b)` No, CTEs cannot read other CTEs
  - `c)` Only if RECURSIVE keyword is specified
  - `d)` Only when UNION ALL is used
- **Correct Answer:** `a`
- **Explanation:** Sequential CTE chaining allows step-by-step data pipelines within a single query.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.45 `chk_sql_window_row_number_1` (Skill: `sql_window_row_number` — Window Functions: ROW_NUMBER & Top-N per Group | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** How does a window function (`SUM(rev) OVER (...)`) preserve output rows compared to `GROUP BY`?
- **Options:**
  - `a)` It retains every input row while computing over its partition window rather than collapsing groups into one row **(CORRECT)**
  - `b)` It deletes ties automatically
  - `c)` It collapses the entire table into a single grand total row
  - `d)` It runs before WHERE filtering
- **Correct Answer:** `a`
- **Explanation:** Window functions append partition/frame calculations alongside each row without collapsing granularity.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.46 `chk_sql_window_row_number_2` (Skill: `sql_window_row_number` — Window Functions: ROW_NUMBER & Top-N per Group | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why can't you filter `WHERE ROW_NUMBER() OVER (...) = 1` directly in the same SELECT block?
- **Options:**
  - `a)` Window functions execute after WHERE; wrap the query in a CTE/subquery first, then filter `WHERE rn = 1` **(CORRECT)**
  - `b)` ROW_NUMBER returns text rather than integers
  - `c)` WHERE does not support `=` operator
  - `d)` ROW_NUMBER requires a HAVING clause
- **Correct Answer:** `a`
- **Explanation:** Window evaluation occurs in the SELECT phase after WHERE/GROUP BY/HAVING, so filtering on window results needs an outer query/CTE.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.47 `chk_sql_window_rank_dense_1` (Skill: `sql_window_rank_dense` — Window Ranking: RANK vs DENSE_RANK | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Given scores [50, 50, 40] ordered DESC, what sequence does `ROW_NUMBER()` return vs `RANK()` vs `DENSE_RANK()`?
- **Options:**
  - `a)` ROW_NUMBER: 1,2,3 | RANK: 1,1,3 | DENSE_RANK: 1,1,2 **(CORRECT)**
  - `b)` ROW_NUMBER: 1,1,2 | RANK: 1,2,3 | DENSE_RANK: 1,1,3
  - `c)` All three always return 1,1,2
  - `d)` DENSE_RANK: 1,1,3 | RANK: 1,1,2 | ROW_NUMBER: 1,2,3
- **Correct Answer:** `a`
- **Explanation:** ROW_NUMBER assigns distinct sequential numbers; RANK leaves a gap after ties; DENSE_RANK increments without gaps.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.48 `chk_sql_window_rank_dense_2` (Skill: `sql_window_rank_dense` — Window Ranking: RANK vs DENSE_RANK | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** If a stakeholder asks for 'all products tied within the top 3 distinct price tiers', which ranking function selects all tied items cleanly?
- **Options:**
  - `a)` DENSE_RANK() <= 3 **(CORRECT)**
  - `b)` ROW_NUMBER() = 1
  - `c)` LAG(price) <= 3
  - `d)` COUNT(*) OVER () <= 3
- **Correct Answer:** `a`
- **Explanation:** DENSE_RANK ranks distinct ordered values consecutively (1, 2, 3) without skipping tier 2 on ties.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.49 `chk_sql_window_lag_lead_1` (Skill: `sql_window_lag_lead` — Period-over-Period Analysis (LAG / LEAD) | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** With `LAG(revenue) OVER (PARTITION BY region ORDER BY month)`, what does the very first chronological month for each region return?
- **Options:**
  - `a)` NULL (unless a 3rd default argument like 0 is provided) **(CORRECT)**
  - `b)` The last month of the previous region
  - `c)` Automatically 0
  - `d)` A query error
- **Correct Answer:** `a`
- **Explanation:** At partition start there is no prior row, so LAG defaults to NULL while PARTITION BY isolates each region cleanly.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.50 `chk_sql_window_lag_lead_2` (Skill: `sql_window_lag_lead` — Period-over-Period Analysis (LAG / LEAD) | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why can omitting an explicit `PARTITION BY store_id` in `LAG(sales) OVER (ORDER BY day)` silently corrupt Store B's day-over-day delta?
- **Options:**
  - `a)` Store B's first day pulls the last day's sales from Store A across store boundaries **(CORRECT)**
  - `b)` SQL converts Store B sales to negative integers
  - `c)` ORDER BY day automatically removes ties
  - `d)` LAG forbids single-column OVER clauses
- **Correct Answer:** `a`
- **Explanation:** Without PARTITION BY, all stores share one global window, bleeding the previous entity's final row into the next entity's first row.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.51 `chk_sql_window_running_totals_1` (Skill: `sql_window_running_totals` — Running Totals & Moving Window Frames | Difficulty: `3` | Status: `DRAFT`)
- **Prompt:** When computing a running cumulative sum across dates that contain ties (two orders on the same date), how do ROWS vs RANGE frames differ?
- **Options:**
  - `a)` RANGE (the default with ORDER BY) pools all peer tied rows together at each date; ROWS steps strictly row-by-row **(CORRECT)**
  - `b)` ROWS ignores ORDER BY completely
  - `c)` RANGE drops duplicate dates from the output
  - `d)` Both always produce identical values on ties
- **Correct Answer:** `a`
- **Explanation:** With ORDER BY date, PostgreSQL defaults to RANGE UNBOUNDED PRECEDING, including all peer rows having equal ORDER BY keys unless ROWS BETWEEN is specified.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.52 `chk_sql_window_running_totals_2` (Skill: `sql_window_running_totals` — Running Totals & Moving Window Frames | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Which window frame calculates a 7-row trailing moving sum including the current row and the 6 preceding rows?
- **Options:**
  - `a)` ROWS BETWEEN 6 PRECEDING AND CURRENT ROW **(CORRECT)**
  - `b)` ROWS BETWEEN 7 PRECEDING AND 7 FOLLOWING
  - `c)` RANGE BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING
  - `d)` ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
- **Correct Answer:** `a`
- **Explanation:** 6 preceding rows + 1 current row equals a 7-row trailing window.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.53 `chk_sql_dedup_patterns_1` (Skill: `sql_dedup_patterns` — Safe Deduplication Without Data Loss | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** How do you keep strictly the latest status event per `user_id` safely even if two events have identical `updated_at` timestamps?
- **Options:**
  - `a)` Use ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY updated_at DESC, event_id DESC) = 1 **(CORRECT)**
  - `b)` Use SELECT DISTINCT user_id, updated_at FROM events
  - `c)` Use RANK() OVER (PARTITION BY user_id ORDER BY updated_at DESC) = 1
  - `d)` Use GROUP BY updated_at
- **Correct Answer:** `a`
- **Explanation:** ROW_NUMBER() paired with a deterministic tiebreaker (`event_id DESC`) guarantees at most 1 surviving row per user.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.54 `chk_sql_dedup_patterns_2` (Skill: `sql_dedup_patterns` — Safe Deduplication Without Data Loss | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why does blindly applying `SELECT DISTINCT` fail to fix duplicate joins when an order has two distinct item IDs?
- **Options:**
  - `a)` When distinct attributes differ across joined child rows, SELECT DISTINCT still preserves multiple rows and inflates parent amounts **(CORRECT)**
  - `b)` SELECT DISTINCT removes primary keys only
  - `c)` SELECT DISTINCT ignores integer columns
  - `d)` DISTINCT cannot run alongside INNER JOIN
- **Correct Answer:** `a`
- **Explanation:** DISTINCT only hides identical full tuples; fixing join grain before joining is the real solution.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.55 `chk_sql_query_debugging_1` (Skill: `sql_query_debugging` — SQL Grain Bugs & Result Validation | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Your joined dashboard query shows total revenue 3x higher than the `orders` ledger table. What is the first diagnostic check?
- **Options:**
  - `a)` Compare `COUNT(*)` vs `COUNT(DISTINCT orders.id)` to spot unintended 1-to-many join fanout **(CORRECT)**
  - `b)` Remove GROUP BY from all summary queries
  - `c)` Switch all COALESCE values to NULL
  - `d)` Sort results descending by revenue
- **Correct Answer:** `a`
- **Explanation:** If total row count exceeds `COUNT(DISTINCT orders.id)`, a join multiplied order header rows.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.56 `chk_sql_query_debugging_2` (Skill: `sql_query_debugging` — SQL Grain Bugs & Result Validation | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Before shipping a complex SQL metric query, why should you validate totals against the source table's raw count or sum?
- **Options:**
  - `a)` Ledger reconciliation immediately catches silent drops from INNER JOINs, NULL predicates, or fanout inflation **(CORRECT)**
  - `b)` PostgreSQL discards queries without two totals
  - `c)` Reconciliation boosts CPU clock speeds
  - `d)` It eliminates the need for WHERE filters
- **Correct Answer:** `a`
- **Explanation:** Comparing row grain and invariant totals catches both accidental exclusions and double-counting early.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.57 `chk_py_variables_types_1` (Skill: `py_variables_types` — Python Variables, Strings & Numeric Types | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** In Python 3, what type and value does `"12" + "8"` produce vs `int("12") + int("8")`?
- **Options:**
  - `a)` "128" (string concatenation) vs 20 (integer addition) **(CORRECT)**
  - `b)` 20 in both cases
  - `c)` TypeError in both cases
  - `d)` "128" in both cases
- **Correct Answer:** `a`
- **Explanation:** `+` concatenates strings cleanly, so numeric strings parsed from text files must be cast with int()/float() before math.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.58 `chk_py_variables_types_2` (Skill: `py_variables_types` — Python Variables, Strings & Numeric Types | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What does `7 // 2` evaluate to in Python 3 compared to `7 / 2`?
- **Options:**
  - `a)` 3 (floor integer division) vs 3.5 (float division) **(CORRECT)**
  - `b)` 3.5 vs 3
  - `c)` 1 vs 3.5
  - `d)` 4 vs 3.5
- **Correct Answer:** `a`
- **Explanation:** `//` returns floor division whereas single `/` always performs true floating-point division in Python 3.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.59 `chk_py_lists_dicts_1` (Skill: `py_lists_dicts` — Lists, Dictionaries & Sets | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Which built-in Python collection eliminates duplicate values automatically and supports fast `x in items` membership checks?
- **Options:**
  - `a)` set (`{"sql", "excel"}`) **(CORRECT)**
  - `b)` list (`["sql", "excel"]`)
  - `c)` tuple (`("sql", "excel")`)
  - `d)` str (`"sql,excel"`)
- **Correct Answer:** `a`
- **Explanation:** Sets hash their unique elements cleanly, giving O(1) average lookup and automatic deduplication.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.60 `chk_py_lists_dicts_2` (Skill: `py_lists_dicts` — Lists, Dictionaries & Sets | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What is the key mutability difference between a Python list and a Python tuple?
- **Options:**
  - `a)` Lists can be modified in place (append/replace), whereas tuples are immutable once created **(CORRECT)**
  - `b)` Tuples can only hold integers
  - `c)` Lists do not support indexing
  - `d)` Tuples reject duplicate items
- **Correct Answer:** `a`
- **Explanation:** Tuples are immutable sequences suitable for fixed records or dict keys; lists are mutable collections.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.61 `chk_py_loops_comprehensions_1` (Skill: `py_loops_comprehensions` — Control Flow, Loops & Comprehensions | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What does `{k: v for k, v in [("a", 10), ("b", 5)] if v >= 10}` create?
- **Options:**
  - `a)` {"a": 10} **(CORRECT)**
  - `b)` {"a": 10, "b": 5}
  - `c)` ["a"]
  - `d)` SyntaxError
- **Correct Answer:** `a`
- **Explanation:** Dict comprehensions filter pairs cleanly with `if`, keeping only `("a", 10)` here.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.62 `chk_py_loops_comprehensions_2` (Skill: `py_loops_comprehensions` — Control Flow, Loops & Comprehensions | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** When iterating over `scores = [80, 90]`, what does `for idx, val in enumerate(scores, start=1):` yield on the first pass?
- **Options:**
  - `a)` idx = 1, val = 80 **(CORRECT)**
  - `b)` idx = 0, val = 80
  - `c)` idx = 80, val = 1
  - `d)` idx = 1, val = 90
- **Correct Answer:** `a`
- **Explanation:** `enumerate(..., start=1)` yields `(index, value)` pairs starting index at 1 instead of managing manual counters.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.63 `chk_py_functions_scope_1` (Skill: `py_functions_scope` — Reusable Functions & Defensive Handling | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why is using a mutable list as a Python default argument (`def add_row(row, items=[]):`) considered a common bug?
- **Options:**
  - `a)` The default list object is created once at function definition time and shared across every subsequent call **(CORRECT)**
  - `b)` Python forbids lists inside function parameters
  - `c)` The list resets to None inside loops
  - `d)` Default arguments only accept integers
- **Correct Answer:** `a`
- **Explanation:** Use `items: list | None = None` and initialize `if items is None: items = []` inside the function body.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.64 `chk_py_functions_scope_2` (Skill: `py_functions_scope` — Reusable Functions & Defensive Handling | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** What happens if a Python function ends execution cleanly without reaching a `return` statement?
- **Options:**
  - `a)` It implicitly returns `None` **(CORRECT)**
  - `b)` It raises ValueError
  - `c)` It returns the last local variable automatically
  - `d)` It returns `0`
- **Correct Answer:** `a`
- **Explanation:** Omitting `return` returns `None`, which breaks chained expressions if the caller expects a list or number.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.65 `chk_py_pandas_series_df_1` (Skill: `py_pandas_series_df` — pandas Series, DataFrames & CSV Loading | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** In pandas, what does `df.shape` return immediately after loading a CSV with `pd.read_csv()`?
- **Options:**
  - `a)` A tuple `(num_rows, num_columns)` **(CORRECT)**
  - `b)` Only the column data types
  - `c)` Mean and standard deviation for every column
  - `d)` The first 5 rows
- **Correct Answer:** `a`
- **Explanation:** `df.shape` quickly checks row and column counts before downstream cleaning.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.66 `chk_py_pandas_series_df_2` (Skill: `py_pandas_series_df` — pandas Series, DataFrames & CSV Loading | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Why does `df.info()` help immediately after importing a raw CSV dataset?
- **Options:**
  - `a)` It exposes non-null counts and inferred column dtypes (e.g., numbers accidentally read as `object` text) **(CORRECT)**
  - `b)` It exports clean charts to PNG automatically
  - `c)` It automatically drops duplicate rows
  - `d)` It creates SQL tables in PostgreSQL
- **Correct Answer:** `a`
- **Explanation:** Inspecting `df.info()` shows missingness and dtype mismatches (such as dates or currency stored as `object`).
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.67 `chk_py_pandas_filtering_1` (Skill: `py_pandas_filtering` — Boolean Indexing, loc & iloc | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why does pandas recommend `df.loc[mask, "price"] = 0` instead of chained indexing `df[mask]["price"] = 0`?
- **Options:**
  - `a)` Chained indexing may mutate a temporary copy instead of `df` and triggers SettingWithCopyWarning / CoW issues **(CORRECT)**
  - `b)` `df.loc` works only on string columns
  - `c)` Chained indexing reverses row order
  - `d)` `df.loc` deletes empty columns
- **Correct Answer:** `a`
- **Explanation:** Single-step `.loc[rows, cols]` guarantees unambiguous assignment onto the DataFrame.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.68 `chk_py_pandas_filtering_2` (Skill: `py_pandas_filtering` — Boolean Indexing, loc & iloc | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** How do label-based `.loc[0:2]` and position-based `.iloc[0:2]` slicing differ on a zero-indexed RangeIndex?
- **Options:**
  - `a)` `.loc` includes both endpoints (0, 1, 2 -> 3 rows), whereas `.iloc` excludes the stop index (0, 1 -> 2 rows) **(CORRECT)**
  - `b)` Both return 2 rows
  - `c)` `.iloc` returns column names instead of rows
  - `d)` `.loc` only works with negative numbers
- **Correct Answer:** `a`
- **Explanation:** Label slicing in `.loc` is inclusive of the stop label; positional `.iloc` follows standard half-open Python slicing.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.69 `chk_py_pandas_missing_values_1` (Skill: `py_pandas_missing_values` — Missing Values & Type Conversion in pandas | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** In pandas, what does `pd.to_numeric(df["amount"], errors="coerce")` do to non-numeric string entries like `"N/A"`?
- **Options:**
  - `a)` Converts invalid tokens safely to `NaN` rather than crashing with ValueError **(CORRECT)**
  - `b)` Replaces `"N/A"` with integer `999`
  - `c)` Deletes the entire column
  - `d)` Leaves `"N/A"` as a literal string inside a float column
- **Correct Answer:** `a`
- **Explanation:** `errors='coerce'` turns malformed values into explicit `NaN` so you can count and handle them systematically.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.70 `chk_py_pandas_missing_values_2` (Skill: `py_pandas_missing_values` — Missing Values & Type Conversion in pandas | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Why does comparing `df["score"] == None` fail in pandas missingness checks?
- **Options:**
  - `a)` Missing numeric values are `NaN`, and `NaN == NaN` is False; use `df["score"].isna()` instead **(CORRECT)**
  - `b)` `== None` drops rows immediately
  - `c)` `.isna()` throws a TypeError on floats
  - `d)` Pandas only uses empty string for missing numbers
- **Correct Answer:** `a`
- **Explanation:** Always use `.isna()` / `.notna()` to detect `NaN`, `None`, and `NaT` reliably in pandas.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.71 `chk_py_pandas_groupby_1` (Skill: `py_pandas_groupby` — pandas GroupBy & Named Aggregations | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** If `city` contains `NaN` values, what does `df.groupby("city", dropna=False)["orders"].sum()` ensure?
- **Options:**
  - `a)` Missing-city rows remain visible as their own `NaN` group instead of being silently dropped from totals **(CORRECT)**
  - `b)` All NaN rows are deleted from the original DataFrame
  - `c)` Orders are summed twice
  - `d)` Returns a boolean Series
- **Correct Answer:** `a`
- **Explanation:** By default pandas groupby drops `NA` group keys (`dropna=True`); passing `dropna=False` keeps unmapped records auditable.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.72 `chk_py_pandas_groupby_2` (Skill: `py_pandas_groupby` — pandas GroupBy & Named Aggregations | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** What advantage does named aggregation `df.groupby("tier", as_index=False).agg(orders=("id", "count"), rev=("amt", "sum"))` provide?
- **Options:**
  - `a)` Produces a flat DataFrame with explicit clean column names directly ready for joining or exporting **(CORRECT)**
  - `b)` Automatically generates MultiIndex column headers
  - `c)` Skips grouping entirely
  - `d)` Only works on 1-column DataFrames
- **Correct Answer:** `a`
- **Explanation:** Named `.agg(...)` with `as_index=False` avoids messy MultiIndex tuple columns.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.73 `chk_py_pandas_merge_join_1` (Skill: `py_pandas_merge_join` — Merging & Reshaping DataFrames | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** In `pd.merge(orders, customers, on="customer_id", how="left", validate="many_to_one")`, what does `validate="many_to_one"` protect against?
- **Options:**
  - `a)` Raises an error if `customers` accidentally contains duplicate `customer_id` rows that would cause fanout **(CORRECT)**
  - `b)` Forces an outer join automatically
  - `c)` Converts `customer_id` to integers
  - `d)` Deduplicates orders randomly
- **Correct Answer:** `a`
- **Explanation:** `validate='many_to_one'` catches broken uniqueness keys in dimension tables immediately before silent row inflation.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.74 `chk_py_pandas_merge_join_2` (Skill: `py_pandas_merge_join` — Merging & Reshaping DataFrames | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** What does adding `indicator=True` to `pd.merge(left_df, right_df, ..., how="outer")` append?
- **Options:**
  - `a)` A `_merge` column (`left_only`, `right_only`, `both`) making unmatched keys effortless to audit **(CORRECT)**
  - `b)` A row-level correlation score
  - `c)` Automatic SQL generation
  - `d)` It drops unmatched keys immediately
- **Correct Answer:** `a`
- **Explanation:** `indicator=True` surfaces orphan records on either side cleanly during data reconciliation.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.75 `chk_py_eda_summary_1` (Skill: `py_eda_summary` — Exploratory Data Analysis Workflow | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** During initial EDA, why check BOTH `df.duplicated(subset=["order_id"]).sum()` and `df.isna().sum()` before modeling?
- **Options:**
  - `a)` Duplicate entity IDs inflate metrics while unexpected missingness flags broken upstream ingestion **(CORRECT)**
  - `b)` Pandas forbids plotting until zero duplicates exist
  - `c)` Calling `.duplicated()` converts strings to datetime
  - `d)` Missing values automatically fail CSV export
- **Correct Answer:** `a`
- **Explanation:** Validating primary key uniqueness and column missingness prevents building insights on corrupted grain or missing feeds.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.76 `chk_py_eda_summary_2` (Skill: `py_eda_summary` — Exploratory Data Analysis Workflow | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** When exporting a cleaned summary DataFrame for Excel users with `clean_df.to_csv("out.csv", index=False)`, why set `index=False`?
- **Options:**
  - `a)` To omit the unnamed synthetic 0..N DataFrame row index column from the CSV **(CORRECT)**
  - `b)` To delete the column header row
  - `c)` To reverse row order
  - `d)` To disable UTF-8 encoding
- **Correct Answer:** `a`
- **Explanation:** `index=False` keeps exported CSV headers aligned cleanly with actual domain columns.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.77 `chk_bi_metric_definitions_1` (Skill: `bi_metric_definitions` — Defining Clear Business Metrics & Numerators | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** If Engineering calculates 'Active Users' using unique `account_id` while Marketing uses `session_cookie_id`, what fails first?
- **Options:**
  - `a)` Metric definitions diverge across dashboards, causing teams to report conflicting numbers for the same KPI name **(CORRECT)**
  - `b)` SQL refuses to store cookies
  - `c)` Line charts cannot display cookies
  - `d)` Both produce identical numbers automatically
- **Correct Answer:** `a`
- **Explanation:** Clear numerator, denominator, entity grain, and filter rules must be written explicitly before dashboarding.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.78 `chk_bi_metric_definitions_2` (Skill: `bi_metric_definitions` — Defining Clear Business Metrics & Numerators | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** A team measures 'Support Resolution Rate = Resolved Tickets / Created Tickets this week'. What edge case allows it to exceed 100%?
- **Options:**
  - `a)` Tickets created in prior weeks get resolved this week, decoupling the numerator cohort from the denominator **(CORRECT)**
  - `b)` Counting only closed tickets
  - `c)` Using integers in SQL
  - `d)` Sorting dates ascending
- **Correct Answer:** `a`
- **Explanation:** Flow ratios can exceed 100% when backlog clears; cohort-aligned completion rates use a fixed denominator cohort.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.79 `chk_bi_chart_selection_1` (Skill: `bi_chart_selection` — Choosing the Right Visual for the Question | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** You want to inspect whether increasing ad spend correlates with weekly leads across 50 campaigns. Which chart fits best?
- **Options:**
  - `a)` Scatter plot (Spend on X, Leads on Y) **(CORRECT)**
  - `b)` Pie chart with 50 slices
  - `c)` Single KPI card
  - `d)` 3D stacked funnel
- **Correct Answer:** `a`
- **Explanation:** Scatter plots reveal relationship strength, clusters, and outliers between two continuous numeric variables cleanly.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.80 `chk_bi_chart_selection_2` (Skill: `bi_chart_selection` — Choosing the Right Visual for the Question | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Why should bar charts comparing revenue across product categories almost always start the value axis at zero?
- **Options:**
  - `a)` Bar lengths encode magnitude proportionally, so truncating the axis visually exaggerates small differences **(CORRECT)**
  - `b)` Negative revenue is mathematically impossible
  - `c)` Zero baselines compress dates
  - `d)` Bar charts cannot display decimals
- **Correct Answer:** `a`
- **Explanation:** Since viewers read bar area/length relative to baseline, non-zero axes distort perceived ratios visually.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.81 `chk_bi_distribution_outliers_1` (Skill: `bi_distribution_outliers` — Distributions, Mean vs Median & Outliers | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** When ticket handling times are heavily right-skewed (mean = 42m, median = 11m, p95 = 180m), why show BOTH median and p95?
- **Options:**
  - `a)` Median shows the typical ticket while p95 exposes the long-tail delay experience without distorting the typical baseline **(CORRECT)**
  - `b)` Because median + p95 always equals mean
  - `c)` p95 removes all skewness mathematically
  - `d)` Medians ignore 95% of rows
- **Correct Answer:** `a`
- **Explanation:** Pairing p50 (typical) and p90/p95 (tail SLA pain) conveys both central tendency and extreme-wait risk clearly.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.82 `chk_bi_distribution_outliers_2` (Skill: `bi_distribution_outliers` — Distributions, Mean vs Median & Outliers | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** When should an extreme outlier record NOT be silently deleted from a dataset before reporting?
- **Options:**
  - `a)` When it reflects a real high-value event (e.g., an enterprise contract or outage spike) rather than corrupted instrumentation **(CORRECT)**
  - `b)` Whenever its value sits more than 1 unit above mean
  - `c)` Deletion is always required before making histograms
  - `d)` Only if median is lower than mode
- **Correct Answer:** `a`
- **Explanation:** Never discard real signal without investigation; inspect root cause first and document any exclusion rules explicitly.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.83 `chk_bi_time_series_trends_1` (Skill: `bi_time_series_trends` — Time-Series Trends & Seasonality Traps | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Food delivery orders jumped 22% from Thursday to Saturday. Why is claiming 'our Thursday UI launch caused a 22% growth surge' flawed?
- **Options:**
  - `a)` Weekend day-of-week seasonality naturally lifts Saturday food demand; compare Saturday vs prior Saturdays **(CORRECT)**
  - `b)` Line charts cannot render Saturdays
  - `c)` Thursday always has 31 days
  - `d)` Daily totals are unmeasurable
- **Correct Answer:** `a`
- **Explanation:** Strong weekly cycles make adjacent-day comparisons misleading; use week-over-week or trailing 7-day baselines.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.84 `chk_bi_time_series_trends_2` (Skill: `bi_time_series_trends` — Time-Series Trends & Seasonality Traps | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** When comparing month-to-month SaaS billings, why can comparing a 28-day February against a 31-day March look artificial?
- **Options:**
  - `a)` 31 days contains ~10.7% more billing days than 28; normalize by average daily billings or same-day pace **(CORRECT)**
  - `b)` February orders are rounded to zero
  - `c)` Calendar months ignore timezones
  - `d)` BI tools automatically divide March by 2
- **Correct Answer:** `a`
- **Explanation:** Calendar length differences inject fake ~10% swings into raw monthly totals; per-day normalization isolates true rate changes.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.85 `chk_bi_funnel_analysis_1` (Skill: `bi_funnel_analysis` — Conversion Funnel & Drop-Off Diagnostics | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** In a 3-step onboarding funnel (1,000 Visits -> 400 Signups -> 100 Verified), what is the step-to-step conversion from Signup to Verified vs overall conversion?
- **Options:**
  - `a)` Step conversion = 25% (100/400); Overall = 10% (100/1000) **(CORRECT)**
  - `b)` Both are 10%
  - `c)` Step conversion = 40%; Overall = 25%
  - `d)` Step conversion = 100%; Overall = 40%
- **Correct Answer:** `a`
- **Explanation:** Distinguishing adjacent step rates from cumulative top-of-funnel conversion identifies exact drop-off bottlenecks.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.86 `chk_bi_funnel_analysis_2` (Skill: `bi_funnel_analysis` — Conversion Funnel & Drop-Off Diagnostics | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why should a sequential activation funnel count distinct users reaching Step 2 *after* Step 1 within a defined window rather than independent daily event counts?
- **Options:**
  - `a)` Event totals mix repeat retries and cross-period visitors, potentially showing >100% step conversion **(CORRECT)**
  - `b)` Event counts cannot be summed in SQL
  - `c)` User IDs delete prior events automatically
  - `d)` Windowed counts double drop-off artificially
- **Correct Answer:** `a`
- **Explanation:** Ordered user-level funnels prevent retried Step-2 events or older cohorts from inflating current funnel percentages.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.87 `chk_bi_cohort_retention_1` (Skill: `bi_cohort_retention` — Cohort Retention Analysis | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why does an aggregate active-user chart hide silent churn that a signup-month cohort table exposes immediately?
- **Options:**
  - `a)` Heavy new-user acquisition masks collapsing Week-4 retention of earlier signup cohorts in blended totals **(CORRECT)**
  - `b)` Cohort tables skip counting Week-0 users
  - `c)` Blended MAU omits mobile sessions
  - `d)` Cohorts assume zero growth
- **Correct Answer:** `a`
- **Explanation:** New signups refill the bucket in aggregate totals; cohort curves isolate whether newer cohorts stick better or worse over age.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.88 `chk_bi_cohort_retention_2` (Skill: `bi_cohort_retention` — Cohort Retention Analysis | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** Why should Month-3 retention NOT be displayed yet for users who signed up only 3 weeks ago?
- **Options:**
  - `a)` Those users haven't matured to Month 3 (right-censoring), which makes incomplete cohorts look like 0% retention **(CORRECT)**
  - `b)` 3 weeks equals 3 billing months
  - `c)` Right-censoring increases retention past 100%
  - `d)` Month-0 users lack timestamps
- **Correct Answer:** `a`
- **Explanation:** Always restrict each horizon cell `(cohort_size, active_at_period_k)` to cohorts old enough to have completed period k.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.89 `chk_bi_dashboard_hierarchy_1` (Skill: `bi_dashboard_hierarchy` — Executive Dashboard Layout & Filtering | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** On a single-screen executive dashboard, what belongs in the top-left / top band?
- **Options:**
  - `a)` Primary headline KPI cards with target/prior-period context before detailed breakdown tables below **(CORRECT)**
  - `b)` A 50-column raw transaction table
  - `c)` 3D decorative pie charts without labels
  - `d)` Database audit hashes
- **Correct Answer:** `a`
- **Explanation:** Following a summary-to-detail visual hierarchy lets decision-makers grasp overall status in seconds before drilling down.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.90 `chk_bi_dashboard_hierarchy_2` (Skill: `bi_dashboard_hierarchy` — Executive Dashboard Layout & Filtering | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Why does showing a standalone metric like 'Orders: 4,120' without comparison context limit executive action?
- **Options:**
  - `a)` Without target, prior period, or rate benchmark, viewers cannot tell if 4,120 is healthy growth or an acute miss **(CORRECT)**
  - `b)` Numbers above 1,000 require pie charts
  - `c)` Filters fail when comparisons are absent
  - `d)` Dashboards cannot render whole integers
- **Correct Answer:** `a`
- **Explanation:** Pairing absolute KPIs with explicit `% vs last period` or `% vs plan` anchors judgment immediately.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.91 `chk_bi_root_cause_breakdown_1` (Skill: `bi_root_cause_breakdown` — Segment Drilldowns & Simpson's Paradox Awareness | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Overall average checkout latency rose from 200ms to 320ms. Splitting by region shows EU stayed 190ms while India rose from 210ms to 520ms. What next?
- **Options:**
  - `a)` Inspect India-scoped sub-segments (payment gateway, carrier, app version) rather than shipping global changes **(CORRECT)**
  - `b)` Revert EU servers immediately
  - `c)` Hide India rows to restore 200ms overall mean
  - `d)` Stop measuring latency completely
- **Correct Answer:** `a`
- **Explanation:** Structured dimension drilldowns isolate where variance originates before taking targeted action.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.92 `chk_bi_root_cause_breakdown_2` (Skill: `bi_root_cause_breakdown` — Segment Drilldowns & Simpson's Paradox Awareness | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** In root-cause variance analysis (`Total Revenue = Traffic x Conversion x Avg Order Value`), what does a multiplicative KPI tree help prove?
- **Options:**
  - `a)` Which specific lever (Traffic vs Conversion vs AOV) moved most and explains the revenue gap **(CORRECT)**
  - `b)` That Correlation proves universal causation automatically
  - `c)` That AOV and Traffic are always independent
  - `d)` That percentages add linearly without weighting
- **Correct Answer:** `a`
- **Explanation:** Decomposing composite KPIs into driver equations localizes which operational metric drove the shift.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.93 `chk_bi_executive_summary_1` (Skill: `bi_executive_summary` — Actionable Recommendation Writing | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Which headline communicates an analytical finding most effectively to a busy stakeholder?
- **Options:**
  - `a)` "UPI payment failures drove 68% of Monday's checkout drop; fallback routing recovers ~140 orders/week" **(CORRECT)**
  - `b)` "Here is Query #4 exported to CSV on tab 3"
  - `c)` "We ran GROUP BY gateway and made a bar chart"
  - `d)` "Data was messy so we removed some rows"
- **Correct Answer:** `a`
- **Explanation:** Actionable headlines lead with quantified impact, root driver, and concrete recommended decision.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.94 `chk_bi_executive_summary_2` (Skill: `bi_executive_summary` — Actionable Recommendation Writing | Difficulty: `1` | Status: `DRAFT`)
- **Prompt:** Why should an executive brief clearly note caveats (e.g., partial tracking outage or small sample n=18) alongside the recommendation?
- **Options:**
  - `a)` Calibrated confidence prevents leaders from over-committing budget on noisy or incomplete evidence **(CORRECT)**
  - `b)` Caveats replace the need for clean data
  - `c)` Stakeholders prefer long SQL listings over recommendations
  - `d)` Mentioning small n hides bias automatically
- **Correct Answer:** `a`
- **Explanation:** Credible recommendations quantify uncertainty and key assumptions candidly without hiding limits.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.95 `chk_bi_data_ethics_bias_1` (Skill: `bi_data_ethics_bias` — Sampling Bias, Missingness & Metric Gaming | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** A placement dashboard publishes exact completion rates for a 3-student specialized minor alongside the 100-student college total. What privacy flaw occurs?
- **Options:**
  - `a)` Small cell publication (n < 5) risks re-identifying individual students, especially via complement subtraction **(CORRECT)**
  - `b)` Rates above 50% violate SQL typing
  - `c)` A 3-student group makes pie charts spin slowly
  - `d)` No flaw exists if names are replaced with codes
- **Correct Answer:** `a`
- **Explanation:** Small-cell (<5) and complementary differencing protection prevents individual outcomes from being deduced from institutional tables.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 3.96 `chk_bi_data_ethics_bias_2` (Skill: `bi_data_ethics_bias` — Sampling Bias, Missingness & Metric Gaming | Difficulty: `2` | Status: `DRAFT`)
- **Prompt:** If a support bonus rewards agents solely on shortest average call duration, what unintended risk ('Goodhart's Law') emerges?
- **Options:**
  - `a)` Agents may rush or prematurely hang up on complex issues, inflating repeat tickets while the KPI looks improved **(CORRECT)**
  - `b)` Average call duration stops being numeric
  - `c)` SQL indexes slow down
  - `d)` Repeat callers guarantee higher customer trust
- **Correct Answer:** `a`
- **Explanation:** Single-metric targets without guardrail metrics (like 7-day repeat contact rate or resolution CSAT) incentivize metric gaming.
- **Source / Author Note:** Original Stage 2 comprehension check authored by PrepAI team.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

---

## 4. Curated Official Resources (`curated_resources_v1.json`)

| # | Slug | Title | URL | Skill | Level | Duration | Status | Reviewer Verdict |
| :---: | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| 1 | `res_excel_trim` | Microsoft Support: TRIM function | https://support.microsoft.com/en-us/office/trim-function-410388fa-c5df-49c6-b16c-9e5630b479f9 | `excel_cleaning_trim` | L1 | 10m | `DRAFT` | |
| 2 | `res_excel_countifs` | Microsoft Support: COUNTIFS function | https://support.microsoft.com/en-us/office/countifs-function-dda3dc6e-f74e-4aee-88bc-aa8c2a866842 | `excel_basic_formulas` | L1 | 12m | `DRAFT` | |
| 3 | `res_excel_if` | Microsoft Support: IF function | https://support.microsoft.com/en-us/office/if-function-69aed7c9-4e8a-4755-a9bc-aa8bbff73be2 | `excel_conditional_logic` | L1 | 10m | `DRAFT` | |
| 4 | `res_excel_xlookup` | Microsoft Support: XLOOKUP function | https://support.microsoft.com/en-us/office/xlookup-function-b7fd680e-6d10-43e6-84f9-88eae8bf5929 | `excel_lookup_xlookup` | L2 | 15m | `DRAFT` | |
| 5 | `res_excel_pivots` | Microsoft Support: Create a PivotTable to analyze worksheet data | https://support.microsoft.com/en-us/office/create-a-pivottable-to-analyze-worksheet-data-a9a84538-bfe9-40a9-a8e9-f99134456576 | `excel_pivot_tables` | L2 | 18m | `DRAFT` | |
| 6 | `res_excel_iferror` | Microsoft Support: Apply data validation to cells | https://support.microsoft.com/en-us/office/apply-data-validation-to-cells-29fecbcc-d1b9-42c1-9d76-eff3ce5f7249 | `excel_data_validation` | L2 | 12m | `DRAFT` | |
| 7 | `res_sql_select_where` | PostgreSQL Documentation: Queries Overview (SELECT & WHERE) | https://www.postgresql.org/docs/current/queries-overview.html | `sql_select_where` | L1 | 12m | `DRAFT` | |
| 8 | `res_sql_order_limit` | PostgreSQL Documentation: Sorting Rows and LIMIT/OFFSET | https://www.postgresql.org/docs/current/queries-limit.html | `sql_order_limit` | L1 | 10m | `DRAFT` | |
| 9 | `res_sql_nulls` | PostgreSQL Documentation: Conditional Expressions (COALESCE & NULLIF) | https://www.postgresql.org/docs/current/functions-conditional.html | `sql_null_handling` | L1 | 15m | `DRAFT` | |
| 10 | `res_sql_aggregates` | PostgreSQL Documentation: Aggregate Functions | https://www.postgresql.org/docs/current/functions-aggregate.html | `sql_aggregate_count_sum` | L1 | 15m | `DRAFT` | |
| 11 | `res_sql_groupby` | PostgreSQL Documentation: Grouping Sets, GROUP BY and HAVING | https://www.postgresql.org/docs/current/queries-table-expressions.html#QUERIES-GROUP | `sql_group_by_having` | L2 | 18m | `DRAFT` | |
| 12 | `res_sql_case_when` | PostgreSQL Documentation: CASE Conditional Expressions | https://www.postgresql.org/docs/current/functions-conditional.html#FUNCTIONS-CASE | `sql_case_when` | L2 | 12m | `DRAFT` | |
| 13 | `res_sql_inner_join` | PostgreSQL Documentation: Joined Tables | https://www.postgresql.org/docs/current/queries-table-expressions.html#QUERIES-JOIN | `sql_inner_join` | L2 | 15m | `DRAFT` | |
| 14 | `res_sql_left_anti` | PostgreSQL Documentation: Tutorial on Joins Across Tables | https://www.postgresql.org/docs/current/tutorial-join.html | `sql_left_join_anti` | L2 | 15m | `DRAFT` | |
| 15 | `res_sql_subqueries` | PostgreSQL Documentation: Subquery Expressions (EXISTS & IN) | https://www.postgresql.org/docs/current/functions-subquery.html | `sql_subqueries_in_exists` | L2 | 18m | `DRAFT` | |
| 16 | `res_sql_cte` | PostgreSQL Documentation: WITH Queries (Common Table Expressions) | https://www.postgresql.org/docs/current/queries-with.html | `sql_cte_with` | L2 | 18m | `DRAFT` | |
| 17 | `res_sql_windows` | PostgreSQL Documentation: Window Functions Tutorial | https://www.postgresql.org/docs/current/tutorial-window.html | `sql_window_row_number` | L3 | 20m | `DRAFT` | |
| 18 | `res_sql_window_funcs_ref` | PostgreSQL Documentation: Window Functions Reference (LAG, LEAD, DENSE_RANK) | https://www.postgresql.org/docs/current/functions-window.html | `sql_window_lag_lead` | L3 | 20m | `DRAFT` | |
| 19 | `res_py_vars` | Python Official Tutorial: Informal Introduction to Python | https://docs.python.org/3/tutorial/introduction.html | `py_variables_types` | L1 | 15m | `DRAFT` | |
| 20 | `res_py_structs` | Python Official Tutorial: Data Structures (Lists, Sets, Dicts) | https://docs.python.org/3/tutorial/datastructures.html | `py_lists_dicts` | L1 | 18m | `DRAFT` | |
| 21 | `res_py_controlflow` | Python Official Tutorial: More Control Flow Tools | https://docs.python.org/3/tutorial/controlflow.html | `py_loops_comprehensions` | L1 | 15m | `DRAFT` | |
| 22 | `res_pd_intro` | pandas Official Docs: 10 Minutes to pandas | https://pandas.pydata.org/docs/user_guide/10min.html | `py_pandas_series_df` | L1 | 15m | `DRAFT` | |
| 23 | `res_pd_indexing` | pandas Official Docs: Indexing and Selecting Data | https://pandas.pydata.org/docs/user_guide/indexing.html | `py_pandas_filtering` | L2 | 18m | `DRAFT` | |
| 24 | `res_pd_missing` | pandas Official Docs: Working with Missing Data | https://pandas.pydata.org/docs/user_guide/missing_data.html | `py_pandas_missing_values` | L2 | 15m | `DRAFT` | |
| 25 | `res_pd_groupby` | pandas Official Docs: Group by (split-apply-combine) | https://pandas.pydata.org/docs/user_guide/groupby.html | `py_pandas_groupby` | L2 | 20m | `DRAFT` | |
| 26 | `res_bi_charts` | Microsoft Learn: Visualization types in Power BI | https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-types-for-reports-and-q-and-a | `bi_chart_selection` | L1 | 15m | `DRAFT` | |
| 27 | `res_bi_matplotlib_dist` | Seaborn Official Tutorial: Visualizing Distributions of Data | https://seaborn.pydata.org/tutorial/distributions.html | `bi_distribution_outliers` | L2 | 15m | `DRAFT` | |
| 28 | `res_bi_dashboard_design` | Microsoft Learn: Tips for designing a great Power BI dashboard | https://learn.microsoft.com/en-us/power-bi/create-reports/service-dashboards-design-tips | `bi_dashboard_hierarchy` | L2 | 15m | `DRAFT` | |

### 4.1 Microsoft Support: TRIM function (`res_excel_trim`)
- **Skill:** `excel_cleaning_trim` (Text Cleaning (TRIM, CLEAN, SPLIT)) | **Level:** `L1` | **Duration:** `10m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://support.microsoft.com/en-us/office/trim-function-410388fa-c5df-49c6-b16c-9e5630b479f9
- **Metadata Note:** Official Excel reference on whitespace normalization for messy imports.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.2 Microsoft Support: COUNTIFS function (`res_excel_countifs`)
- **Skill:** `excel_basic_formulas` (Core Aggregations (SUM, AVERAGE, COUNTIFS)) | **Level:** `L1` | **Duration:** `12m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://support.microsoft.com/en-us/office/countifs-function-dda3dc6e-f74e-4aee-88bc-aa8c2a866842
- **Metadata Note:** Official syntax and criteria rules for multi-condition spreadsheet counts.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.3 Microsoft Support: IF function (`res_excel_if`)
- **Skill:** `excel_conditional_logic` (Conditional Logic (IF, IFS, AND/OR)) | **Level:** `L1` | **Duration:** `10m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://support.microsoft.com/en-us/office/if-function-69aed7c9-4e8a-4755-a9bc-aa8bbff73be2
- **Metadata Note:** Official guide on conditional branching formulas in Excel.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.4 Microsoft Support: XLOOKUP function (`res_excel_xlookup`)
- **Skill:** `excel_lookup_xlookup` (Lookups (XLOOKUP & INDEX/MATCH)) | **Level:** `L2` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://support.microsoft.com/en-us/office/xlookup-function-b7fd680e-6d10-43e6-84f9-88eae8bf5929
- **Metadata Note:** Official guide covering exact match, not-found defaults, and reverse lookups.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.5 Microsoft Support: Create a PivotTable to analyze worksheet data (`res_excel_pivots`)
- **Skill:** `excel_pivot_tables` (PivotTables & Slicers) | **Level:** `L2` | **Duration:** `18m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://support.microsoft.com/en-us/office/create-a-pivottable-to-analyze-worksheet-data-a9a84538-bfe9-40a9-a8e9-f99134456576
- **Metadata Note:** Step-by-step official documentation on PivotTable grouping and summarization.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.6 Microsoft Support: Apply data validation to cells (`res_excel_iferror`)
- **Skill:** `excel_data_validation` (Input Validation & Error Guards (IFERROR)) | **Level:** `L2` | **Duration:** `12m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://support.microsoft.com/en-us/office/apply-data-validation-to-cells-29fecbcc-d1b9-42c1-9d76-eff3ce5f7249
- **Metadata Note:** Official reference for guarding spreadsheet inputs cleanly.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.7 PostgreSQL Documentation: Queries Overview (SELECT & WHERE) (`res_sql_select_where`)
- **Skill:** `sql_select_where` (SELECT, Filtering & Logical Predicates) | **Level:** `L1` | **Duration:** `12m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/queries-overview.html
- **Metadata Note:** Official PostgreSQL reference on query table expressions and filtering.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.8 PostgreSQL Documentation: Sorting Rows and LIMIT/OFFSET (`res_sql_order_limit`)
- **Skill:** `sql_order_limit` (Sorting, Pagination & DISTINCT) | **Level:** `L1` | **Duration:** `10m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/queries-limit.html
- **Metadata Note:** Official docs covering deterministic ORDER BY pairing with LIMIT.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.9 PostgreSQL Documentation: Conditional Expressions (COALESCE & NULLIF) (`res_sql_nulls`)
- **Skill:** `sql_null_handling` (NULL Semantics, IS NULL & COALESCE) | **Level:** `L1` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/functions-conditional.html
- **Metadata Note:** Official guide on three-valued NULL logic, CASE, and COALESCE.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.10 PostgreSQL Documentation: Aggregate Functions (`res_sql_aggregates`)
- **Skill:** `sql_aggregate_count_sum` (SQL Aggregates (COUNT, SUM, AVG, MIN/MAX)) | **Level:** `L1` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/functions-aggregate.html
- **Metadata Note:** Official reference for COUNT(*), COUNT(col), SUM, and AVG NULL semantics.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.11 PostgreSQL Documentation: Grouping Sets, GROUP BY and HAVING (`res_sql_groupby`)
- **Skill:** `sql_group_by_having` (Grouping & Filtering Groups (GROUP BY / HAVING)) | **Level:** `L2` | **Duration:** `18m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/queries-table-expressions.html#QUERIES-GROUP
- **Metadata Note:** Explains execution order distinction between WHERE (pre-group) and HAVING (post-group).
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.12 PostgreSQL Documentation: CASE Conditional Expressions (`res_sql_case_when`)
- **Skill:** `sql_case_when` (Conditional Bucketing with CASE WHEN) | **Level:** `L2` | **Duration:** `12m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/functions-conditional.html#FUNCTIONS-CASE
- **Metadata Note:** Official CASE WHEN guide for cohort bucketing and conditional sums.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.13 PostgreSQL Documentation: Joined Tables (`res_sql_inner_join`)
- **Skill:** `sql_inner_join` (INNER JOIN & Relational Keys) | **Level:** `L2` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/queries-table-expressions.html#QUERIES-JOIN
- **Metadata Note:** Official guide covering INNER, LEFT, RIGHT, and FULL OUTER joins.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.14 PostgreSQL Documentation: Tutorial on Joins Across Tables (`res_sql_left_anti`)
- **Skill:** `sql_left_join_anti` (LEFT JOIN & Missing-Match (Anti-Join) Patterns) | **Level:** `L2` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/tutorial-join.html
- **Metadata Note:** Official PostgreSQL join walkthrough including unmatched row inspection.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.15 PostgreSQL Documentation: Subquery Expressions (EXISTS & IN) (`res_sql_subqueries`)
- **Skill:** `sql_subqueries_in_exists` (Subqueries, IN & Correlated EXISTS) | **Level:** `L2` | **Duration:** `18m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/functions-subquery.html
- **Metadata Note:** Explains EXISTS, IN, and NULL pitfalls in NOT IN subqueries.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.16 PostgreSQL Documentation: WITH Queries (Common Table Expressions) (`res_sql_cte`)
- **Skill:** `sql_cte_with` (Readable Query Pipelines with CTEs (WITH)) | **Level:** `L2` | **Duration:** `18m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/queries-with.html
- **Metadata Note:** Official CTE pipeline structuring guide.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.17 PostgreSQL Documentation: Window Functions Tutorial (`res_sql_windows`)
- **Skill:** `sql_window_row_number` (Window Functions: ROW_NUMBER & Top-N per Group) | **Level:** `L3` | **Duration:** `20m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/tutorial-window.html
- **Metadata Note:** Official introduction to PARTITION BY, ORDER BY, ROW_NUMBER, and RANK.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.18 PostgreSQL Documentation: Window Functions Reference (LAG, LEAD, DENSE_RANK) (`res_sql_window_funcs_ref`)
- **Skill:** `sql_window_lag_lead` (Period-over-Period Analysis (LAG / LEAD)) | **Level:** `L3` | **Duration:** `20m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://www.postgresql.org/docs/current/functions-window.html
- **Metadata Note:** Reference for LAG/LEAD offsets and window ranking semantics.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.19 Python Official Tutorial: Informal Introduction to Python (`res_py_vars`)
- **Skill:** `py_variables_types` (Python Variables, Strings & Numeric Types) | **Level:** `L1` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://docs.python.org/3/tutorial/introduction.html
- **Metadata Note:** Official Python 3 primer on numbers, strings, and indexing.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.20 Python Official Tutorial: Data Structures (Lists, Sets, Dicts) (`res_py_structs`)
- **Skill:** `py_lists_dicts` (Lists, Dictionaries & Sets) | **Level:** `L1` | **Duration:** `18m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://docs.python.org/3/tutorial/datastructures.html
- **Metadata Note:** Official guide to lists, comprehensions, sets, and dictionaries.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.21 Python Official Tutorial: More Control Flow Tools (`res_py_controlflow`)
- **Skill:** `py_loops_comprehensions` (Control Flow, Loops & Comprehensions) | **Level:** `L1` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://docs.python.org/3/tutorial/controlflow.html
- **Metadata Note:** Official guide on loops, conditionals, and functions.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.22 pandas Official Docs: 10 Minutes to pandas (`res_pd_intro`)
- **Skill:** `py_pandas_series_df` (pandas Series, DataFrames & CSV Loading) | **Level:** `L1` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://pandas.pydata.org/docs/user_guide/10min.html
- **Metadata Note:** Official quickstart on Series, DataFrame inspection, and CSV IO.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.23 pandas Official Docs: Indexing and Selecting Data (`res_pd_indexing`)
- **Skill:** `py_pandas_filtering` (Boolean Indexing, loc & iloc) | **Level:** `L2` | **Duration:** `18m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://pandas.pydata.org/docs/user_guide/indexing.html
- **Metadata Note:** Official reference on loc, iloc, and boolean filter safety.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.24 pandas Official Docs: Working with Missing Data (`res_pd_missing`)
- **Skill:** `py_pandas_missing_values` (Missing Values & Type Conversion in pandas) | **Level:** `L2` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://pandas.pydata.org/docs/user_guide/missing_data.html
- **Metadata Note:** Official guide on NA semantics, isna(), fillna(), and cautious dropna().
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.25 pandas Official Docs: Group by (split-apply-combine) (`res_pd_groupby`)
- **Skill:** `py_pandas_groupby` (pandas GroupBy & Named Aggregations) | **Level:** `L2` | **Duration:** `20m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://pandas.pydata.org/docs/user_guide/groupby.html
- **Metadata Note:** Official reference for split-apply-combine and named aggregations.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.26 Microsoft Learn: Visualization types in Power BI (`res_bi_charts`)
- **Skill:** `bi_chart_selection` (Choosing the Right Visual for the Question) | **Level:** `L1` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-types-for-reports-and-q-and-a
- **Metadata Note:** Official guide comparing line, bar, scatter, KPI, and funnel visuals.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.27 Seaborn Official Tutorial: Visualizing Distributions of Data (`res_bi_matplotlib_dist`)
- **Skill:** `bi_distribution_outliers` (Distributions, Mean vs Median & Outliers) | **Level:** `L2` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://seaborn.pydata.org/tutorial/distributions.html
- **Metadata Note:** Official tutorial on histograms, KDEs, skew, and outlier inspection.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________

### 4.28 Microsoft Learn: Tips for designing a great Power BI dashboard (`res_bi_dashboard_design`)
- **Skill:** `bi_dashboard_hierarchy` (Executive Dashboard Layout & Filtering) | **Level:** `L2` | **Duration:** `15m` | **Source Type:** `official_docs` | **Status:** `DRAFT`
- **URL:** https://learn.microsoft.com/en-us/power-bi/create-reports/service-dashboards-design-tips
- **Metadata Note:** Official principles on KPI placement, visual clarity, and executive scannability.
- **Reviewer Verdict:** `[ ] Approve  [ ] Edit Needed  [ ] Reject` | **Notes:** __________________________________________
