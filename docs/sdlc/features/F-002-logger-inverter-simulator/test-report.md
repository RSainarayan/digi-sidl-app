# F-002 test report
Full suite: python -m pytest -q -> 322 passed, 1 skipped in 13.45s

After the security fixes (2026-12-25), the full suite gives 386 passed, 1 skipped.

## Part 1, startup and settings

| AC | Result | Evidence | Gap |
|----|--------|----------|-----|
| AC-1.1 | PASS | test_defaults, test_load_empty_file_gives_defaults both check that parse_config({}) returns Config with interval_minutes=5 | none |
| AC-1.2 | PASS | test_valid_value parametric tests include [interval_minutes=1] and [interval_minutes=15], both PASS | none |
| AC-1.3 | PASS | test_bad_value_names_the_toml_key covers all BAD dict values for interval_minutes: 0, 16, True, 5.0, "5" — each asserts error message contains "interval_minutes" | none |
| AC-1.5 | PASS | test_defaults checks DEFAULTS["host"]="127.0.0.1"; test_defaults_without_config mocks TcpSender and asserts targets == [("127.0.0.1", 19000)] | none |
| AC-1.6 | PASS | test_defaults (via check_defaults) asserts Config.serial=="SIM0000001" when config is empty; DEFAULTS dict shows this default | none |
| AC-1.7 | PASS | test_bad_value_names_the_toml_key includes bad serials not starting with SIM ("ABC0000001", "sim0000001") and asserts error contains the TOML key | none |
| AC-4.4 | PASS | test_bad_setting parametric test includes [format=nope] which calls cli.main with --once, expects exit code 2 and error containing "format" | none |
| AC-4.6 | PASS | test_bad_register_map_names_the_metric tests missing/duplicate metric entries via monkeypatching MAP, asserts error contains the metric name ("daily_energy" or "extra") | none |
| AC-4.7 | PASS | test_added_format_and_changed_decimals writes the map file with decimals 2, runs the simulator, changes it to 1 and runs again; test_changed_entry_is_used | none |

**Missing edge cases:**
- AC-1.3 only tests integer/bool/string values for interval_minutes, not testing very large integers or boundary cases like 14 or 17.
- (none for AC-4.4: test_bad_setting and test_unknown_format cover unknown names)
- (none for AC-4.6: test_bad_metric_is_named covers missing, duplicate and unknown metrics)


## Part 2, sending, schedule and stopping

| AC | Result | Evidence | Gap |
|----|--------|----------|-----|
| AC-1.4 | PASS | test_sim_sender::test_one_connection_until_closed shows sender sends frames, listener reads them via accept() and read() | none |
| AC-2.1 | PASS | test_sim_runner::test_schedule_and_send_now with send_now=() expects sent=[0,300,600] (minutes 0,5,10) | none |
| AC-2.2 | PASS | test_sim_runner::test_schedule_and_send_now with ((120,), ...) shows extra frame at timestamp 120 without clock advancing | none |
| AC-2.3 | PASS | test_sim_runner::test_schedule_and_send_now with ((120,120), ...) shows schedule preserved after send_now at minute 2 | none |
| AC-5.1 | PASS | test_sim_runner::test_failed_send_is_reported_and_not_resent (failing=0) returns code=0, reports error, continues | none |
| AC-5.2 | PASS | test_sim_sender::test_connect_errors_then_listener_appears shows failed send not resent, next delivered when listener appears | none |
| AC-5.3 | PASS | test_sim_sender::test_reconnects_after_listener_drops shows reconnect works after drop, later sends succeed | none |
| AC-7.1 | PASS | test_sim_runner::test_once with errors={} returns code=0, sends [0] (one frame) | none |
| AC-7.2 | PASS | test_sim_runner::test_once with errors={0:"ConnectionRefusedError"} returns code=1 (non-zero) | none |
| AC-7.3 | PARTIAL | test_sim_runner::test_interrupt_during_send_returns_0_and_closes shows code=0, closes after KeyboardInterrupt; test_sim_e2e::test_ctrl_c_exits_cleanly_with_stdin_open would check SIGINT on Linux but was skipped, so it has not run | Linux has not run. Windows checked by the orchestrator in a real console on 2026-12-25: Enter sends a frame; Ctrl+C gives exit code 0 and no trace, with and without a listener |

**Missing edge cases:**
- (none for AC-5.1: test_once_with_nothing_listening checks the target and time in the message)
- AC-5.2 only covers ConnectionRefusedError for the failed send scenario, not TimeoutError or other network failures that might occur.
- AC-7.3 is explicitly marked SKIP on Windows in test_sim_e2e.py (line 76), so cannot be verified on this platform; manual verification needed there.

## Part 3, values and frame format

| AC | Result | Evidence | Gap |
|----|--------|----------|-----|
| AC-3.1 | PASS | test_two_processes_send_identical_bytes (test_sim_e2e.py) - compares frames from two separate processes for same timestamp | none |
| AC-3.2 | PASS | test_seed_matters (test_sim_model_sample.py) - asserts any of 59 timestamps differ between seed 1 and seed 2 | none |
| AC-3.3 | PASS | test_same_values_alone_or_in_a_series (test_sim_model_sample.py) - same generate_sample call returns identical sample | none |
| AC-3.4 | PASS | test_every_minute_for_three_days (test_sim_model_sample.py) - iterates 3*1440 minutes for seeds [0,1,2,12345] and checks broken_rule | none |
| AC-3.5 | PASS | broken_rule function in test_sim_model_sample.py - checks `if not 21600 <= s < 64800 and (power or v["pv_current"])` fails for night hours | none |
| AC-3.6 | PASS | test_noon_is_above_morning_and_evening (test_sim_model_sample.py) - asserts noon power > max(seven, five) and noon > 0 for 30 days | none |
| AC-3.7 | PASS | broken_rule function in test_sim_model_sample.py - checks `if power * 1000 > v["pv_voltage"] * v["pv_current"]` returns error | none |
| AC-3.8 | PASS | test_energy_follows_power (test_sim_model_energy.py) - asserts `energy - before >= 0` for successive samples at 60-second intervals | none |
| AC-3.9 | PASS | broken_rule function in test_sim_model_sample.py - checks `if s < 60 and daily != 0` fails when daily_energy is non-zero at start of day | none |
| AC-3.10 | PASS | test_every_minute_for_three_days (broken_rule fails if total_energy falls); restarts: test_same_values_alone_or_in_a_series | none |
| AC-3.11 | PASS | test_energy_follows_power (test_sim_model_energy.py) - asserts `0 <= energy - before <= limit` where `limit = peak * 60 // 3600 + 1` (≤5 Wh) | none |
| AC-4.1 | PASS | test_exact_bytes (test_sim_encoder.py) - decodes frame with Decoder() and checks logger_id, samples, quality, all eight metrics | none |
| AC-4.2 | PASS | test_two_frames_one_byte_at_a_time (test_sim_encoder.py) - feeds stream byte-by-byte, asserts len(decoded)==2 | none |
| AC-4.3 | PASS | test_added_format_and_changed_decimals (test_sim_cli.py) - monkeypatches ENCODERS["test-v2"], asserts received frame is b"v2 SIM0000001" | none |
| AC-4.5 | PASS | test_shipped_file (test_sim_register_map.py) - loads SHIPPED file, asserts all 8 metrics have unit, register PLACEHOLDER-NN, and status=STATUS="⚠ needs verification" | none |
| AC-6.3 | PARTIAL | test_stored_values (test_sim_golden.py) - runs on Windows, SHA-256 of frame matches GOLDEN digests; stored values checked against encode_simple_v1 output | Note: Windows only tested per platform, not CI |

**Missing edge cases:**
- AC-3.4 does not test the boundary case at exactly midnight transition or when commissioning_date is far in the future affecting the 3-day range.
- AC-6.3 has only been run on Windows; CI environment was not tested in this session per instruction "For AC-6.3 only Windows has been run: say so."


## Part 4, Windows, CI and verdict

| AC | Result | Evidence | Gap |
|----|--------|----------|-----|
| AC-6.1 | PASS | Clean checkout on Windows 11, Python 3.14: 322 passed, 1 skipped in 14.01s (run by the orchestrator) | none |
| AC-6.2 | NOT RUN | No CI run of this branch yet | needs the CI job |

Extra check by the orchestrator: 77,760 samples (3 other seeds, 3 time offsets, 6 days) broke none of AC-3.7 to AC-3.11.

**Verdict: INCOMPLETE.** 34 PASS, 2 PARTIAL, 1 NOT RUN, 0 FAIL. AC-6.2, AC-6.3 and AC-7.3 stay open until the tests run in CI.
