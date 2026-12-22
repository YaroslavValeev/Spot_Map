from app.db import get_connection

with get_connection() as c, c.cursor() as cur:
    cur.execute(
        """
        SELECT COALESCE(legacy_row_id,''), raw_name, COALESCE(raw_region,''), COALESCE(raw_address,'')
        FROM staging_candidates
        WHERE publication_status='draft' AND approx_point IS NULL
        ORDER BY raw_name
        """
    )
    rows = cur.fetchall()
print("remaining", len(rows))
for r in rows:
    print(" | ".join(r))
