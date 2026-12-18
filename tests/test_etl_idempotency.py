"""Rerunning the load must not duplicate rows."""


def test_no_duplicate_business_keys(q):
    checks = [("fact_orders", "order_id"), ("fact_sessions", "session_id"),
              ("dim_customer", "customer_id"), ("dim_product", "product_id"),
              ("dim_campaign", "campaign_id")]
    for table, key in checks:
        n = q(f"""SELECT COUNT(*) n FROM (
                    SELECT {key} FROM mart.{table} GROUP BY {key} HAVING COUNT(*) > 1) x""").iloc[0]["n"]
        assert n == 0, f"{table} has {n} duplicate {key} values"


def test_composite_keys_are_unique(q):
    for table, keys in [("fact_order_items", "order_id, product_key"),
                        ("fact_campaign_performance", "campaign_key, date_key"),
                        ("fact_initiative_performance", "initiative_key, month_key")]:
        n = q(f"""SELECT COUNT(*) n FROM (
                    SELECT {keys} FROM mart.{table} GROUP BY {keys} HAVING COUNT(*) > 1) x""").iloc[0]["n"]
        assert n == 0, f"{table} has {n} duplicate ({keys}) combinations"


def test_events_have_a_uniqueness_constraint(q):
    """The first load run duplicated events because this constraint did not exist."""
    n = q("""SELECT COUNT(*) n FROM pg_constraint
              WHERE conrelid = 'mart.fact_customer_events'::regclass
                AND contype = 'u'""").iloc[0]["n"]
    assert n >= 1, "fact_customer_events has no uniqueness constraint, reruns will duplicate"


def test_pipeline_audit_recorded_every_step(q):
    n = q("SELECT COUNT(*) n FROM ops.pipeline_audit WHERE status='success'").iloc[0]["n"]
    assert n >= 17, f"only {n} successful pipeline steps logged"
