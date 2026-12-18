"""The SQL assertion suite, run as pytest so CI fails on a regression."""


def test_all_quality_assertions_pass(runfile):
    dq = runfile("validation/01_data_quality_tests.sql")
    failed = dq[~dq.passed]
    assert failed.empty, f"failing assertions:\n{failed[['test_name','observed','threshold']]}"


def test_assertion_suite_covers_every_category(runfile):
    dq = runfile("validation/01_data_quality_tests.sql")
    expected = {"referential", "uniqueness", "validity", "completeness",
                "consistency", "reconciliation"}
    assert expected.issubset(set(dq.category)), "a test category disappeared from the suite"


def test_no_orphan_foreign_keys(q):
    checks = [
        ("fact_orders", "customer_key", "dim_customer"),
        ("fact_orders", "channel_key", "dim_channel"),
        ("fact_order_items", "product_key", "dim_product"),
        ("fact_deliveries", "geography_key", "dim_geography"),
    ]
    for fact, col, dim in checks:
        n = q(f"""SELECT COUNT(*) n FROM mart.{fact} f
                   LEFT JOIN mart.{dim} d ON d.{col} = f.{col}
                   WHERE f.{col} IS NOT NULL AND d.{col} IS NULL""").iloc[0]["n"]
        assert n == 0, f"{fact}.{col} has {n} orphans against {dim}"
