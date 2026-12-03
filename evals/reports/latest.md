# Code AI Evaluation Report

- **Solver:** `null`
- **Generated at (UTC):** 2026-12-03T14:18:36.836874+00:00
- **Total tasks:** 30
- **Completed tasks:** 29
- **Passed tasks:** 0
- **Failed tasks:** 30
- **Pass rate:** 0.00%
- **Total execution time:** 15.8465s
- **Timeouts:** 1
- **Model name:** unavailable
- **Input tokens:** unavailable
- **Output tokens:** unavailable
- **Retry count:** unavailable

## Category Breakdown

| Category | Total | Completed | Passed | Failed | Timeouts | Pass Rate | Time (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `small_functions` | 10 | 10 | 0 | 10 | 0 | 0.00% | 3.7730 |
| `bug_fixing` | 8 | 7 | 0 | 8 | 1 | 0.00% | 7.6493 |
| `multi_file_editing` | 6 | 6 | 0 | 6 | 0 | 0.00% | 2.2071 |
| `algorithms` | 4 | 4 | 0 | 4 | 0 | 0.00% | 1.4789 |
| `small_applications` | 2 | 2 | 0 | 2 | 0 | 0.00% | 0.7382 |

## Task Results

| Task ID | Category | Difficulty | Status | Time (s) | Model | Tokens (In/Out) | Retries |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| `alg_01_dijkstra_shortest_path` | `algorithms` | medium | failed | 0.3816 | unavailable | unavailable | unavailable |
| `alg_02_knapsack_01` | `algorithms` | hard | failed | 0.3675 | unavailable | unavailable | unavailable |
| `alg_03_activity_selection` | `algorithms` | medium | failed | 0.3601 | unavailable | unavailable | unavailable |
| `alg_04_trie_autocomplete` | `algorithms` | medium | failed | 0.3697 | unavailable | unavailable | unavailable |
| `bug_01_off_by_one_pagination` | `bug_fixing` | easy | failed | 0.3469 | unavailable | unavailable | unavailable |
| `bug_02_discount_logic` | `bug_fixing` | easy | failed | 0.3674 | unavailable | unavailable | unavailable |
| `bug_03_binary_search_loop` | `bug_fixing` | easy | timeout | 5.0270 | unavailable | unavailable | unavailable |
| `bug_04_null_user_profile` | `bug_fixing` | easy | failed | 0.3737 | unavailable | unavailable | unavailable |
| `bug_05_mutable_default_and_types` | `bug_fixing` | easy | failed | 0.4039 | unavailable | unavailable | unavailable |
| `bug_06_rate_limiter_return` | `bug_fixing` | medium | failed | 0.3865 | unavailable | unavailable | unavailable |
| `bug_07_csv_quote_boundary` | `bug_fixing` | medium | failed | 0.3544 | unavailable | unavailable | unavailable |
| `bug_08_lru_eviction_order` | `bug_fixing` | medium | failed | 0.3895 | unavailable | unavailable | unavailable |
| `mf_01_order_tax_service` | `multi_file_editing` | medium | failed | 0.3845 | unavailable | unavailable | unavailable |
| `mf_02_config_env_override` | `multi_file_editing` | medium | failed | 0.3818 | unavailable | unavailable | unavailable |
| `mf_03_event_bus_filter` | `multi_file_editing` | medium | failed | 0.3572 | unavailable | unavailable | unavailable |
| `mf_04_repo_inventory_fix` | `multi_file_editing` | medium | failed | 0.3520 | unavailable | unavailable | unavailable |
| `mf_05_auth_token_expiry` | `multi_file_editing` | medium | failed | 0.3548 | unavailable | unavailable | unavailable |
| `mf_06_pipeline_retry_hook` | `multi_file_editing` | hard | failed | 0.3768 | unavailable | unavailable | unavailable |
| `app_01_expense_tracker` | `small_applications` | hard | failed | 0.3639 | unavailable | unavailable | unavailable |
| `app_02_task_queue_scheduler` | `small_applications` | hard | failed | 0.3743 | unavailable | unavailable | unavailable |
| `fn_01_slugify` | `small_functions` | easy | failed | 0.3476 | unavailable | unavailable | unavailable |
| `fn_02_run_length_encode` | `small_functions` | easy | failed | 0.3785 | unavailable | unavailable | unavailable |
| `fn_03_merge_intervals` | `small_functions` | easy | failed | 0.3790 | unavailable | unavailable | unavailable |
| `fn_04_rotate_matrix` | `small_functions` | easy | failed | 0.3571 | unavailable | unavailable | unavailable |
| `fn_05_group_anagrams` | `small_functions` | easy | failed | 0.4134 | unavailable | unavailable | unavailable |
| `fn_06_two_sum_indices` | `small_functions` | easy | failed | 0.3972 | unavailable | unavailable | unavailable |
| `fn_07_top_k_frequent` | `small_functions` | medium | failed | 0.3903 | unavailable | unavailable | unavailable |
| `fn_08_binary_search_bounds` | `small_functions` | easy | failed | 0.3632 | unavailable | unavailable | unavailable |
| `fn_09_flatten_nested_list` | `small_functions` | easy | failed | 0.3715 | unavailable | unavailable | unavailable |
| `fn_10_eval_rpn` | `small_functions` | medium | failed | 0.3752 | unavailable | unavailable | unavailable |

## Error Details

- **`alg_01_dijkstra_shortest_path` (failed):** `E       NotImplementedError: Implement shortest_path`
- **`alg_02_knapsack_01` (failed):** `E       NotImplementedError: Implement knapsack_01`
- **`alg_03_activity_selection` (failed):** `E       NotImplementedError: Implement max_non_overlapping`
- **`alg_04_trie_autocomplete` (failed):** `E       NotImplementedError: Implement Trie`
- **`bug_01_off_by_one_pagination` (failed):** `E       assert ([3, 4], 4) == ([1, 2], 3)`
- **`bug_02_discount_logic` (failed):** `E       assert 72.0 == 70.0`
- **`bug_03_binary_search_loop` (timeout):** `Hidden tests timed out after 5.00s.`
- **`bug_04_null_user_profile` (failed):** `E       TypeError: 'NoneType' object is not subscriptable`
- **`bug_05_mutable_default_and_types` (failed):** `E       AssertionError: assert ['10', 20, 5] == [10, 20]`
- **`bug_06_rate_limiter_return` (failed):** `E       AssertionError: assert False is True`
- **`bug_07_csv_quote_boundary` (failed):** `E       assert ['a', '"b', 'c"', 'd'] == ['a', 'b,c', 'd']`
- **`bug_08_lru_eviction_order` (failed):** `E       AssertionError: assert 2 is None`
- **`mf_01_order_tax_service` (failed):** `E       AttributeError: 'OrderSummary' object has no attribute 'tax'`
- **`mf_02_config_env_override` (failed):** `E       AssertionError: assert 8080 == 9090`
- **`mf_03_event_bus_filter` (failed):** `E       AssertionError: assert False is True`
- **`mf_04_repo_inventory_fix` (failed):** `E       Failed: DID NOT RAISE <class 'inv.service.InsufficientStockError'>`
- **`mf_05_auth_token_expiry` (failed):** `E       TypeError: AuthToken.__init__() got an unexpected keyword argument 'revoked'`
- **`mf_06_pipeline_retry_hook` (failed):** `E       TypeError: Step.__init__() got an unexpected keyword argument 'max_retries'`
- **`app_01_expense_tracker` (failed):** `E       Failed: DID NOT RAISE <class 'ValueError'>`
- **`app_02_task_queue_scheduler` (failed):** `E       NotImplementedError`
- **`fn_01_slugify` (failed):** `E       NotImplementedError: Implement slugify`
- **`fn_02_run_length_encode` (failed):** `E       NotImplementedError: Implement rle_encode`
- **`fn_03_merge_intervals` (failed):** `E       NotImplementedError: Implement merge_intervals`
- **`fn_04_rotate_matrix` (failed):** `E       NotImplementedError: Implement rotate_clockwise`
- **`fn_05_group_anagrams` (failed):** `E       NotImplementedError: Implement group_anagrams`
- **`fn_06_two_sum_indices` (failed):** `E       NotImplementedError: Implement two_sum`
- **`fn_07_top_k_frequent` (failed):** `E       NotImplementedError: Implement top_k_frequent`
- **`fn_08_binary_search_bounds` (failed):** `E       NotImplementedError: Implement search_range`
- **`fn_09_flatten_nested_list` (failed):** `E       NotImplementedError: Implement flatten`
- **`fn_10_eval_rpn` (failed):** `E       NotImplementedError: Implement eval_rpn`
