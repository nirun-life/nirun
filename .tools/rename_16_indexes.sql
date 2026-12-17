-- Before the OpenUpgrade 16 -> 17 step: rename the Odoo 16 field indexes
-- (<table>_<column>_index) to the Odoo 17 name (<table>__<column>_index).
-- Odoo 17 looks the index up by name only (Registry.check_indexes), so it then
-- builds nothing and no index is kept twice. Covers plain, btree_not_null and
-- trigram (expression) indexes; raw-SQL indexes with other names are untouched.
DO $$
DECLARE r record; n int := 0;
BEGIN
  FOR r IN
    SELECT c.relname AS tbl, a.attname AS col, i.relname AS idx
    FROM pg_index x
    JOIN pg_class i ON i.oid = x.indexrelid
    JOIN pg_class c ON c.oid = x.indrelid
    JOIN pg_namespace s ON s.oid = c.relnamespace AND s.nspname = 'public'
    JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped
     AND i.relname = c.relname || '_' || a.attname || '_index'
    WHERE NOT x.indisprimary AND NOT x.indisunique
      AND length(c.relname || '__' || a.attname || '_index') <= 63
      AND NOT EXISTS (SELECT 1 FROM pg_class o
                      WHERE o.relname = c.relname || '__' || a.attname || '_index')
  LOOP
    EXECUTE format('ALTER INDEX %I RENAME TO %I', r.idx, r.tbl || '__' || r.col || '_index');
    n := n + 1;
  END LOOP;
  RAISE NOTICE 'renamed % indexes', n;
END $$;
