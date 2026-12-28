"""Turso Hrana HTTP API v2 adapter with a small DB-API-compatible surface."""
import base64
import requests


def _encode_value(value):
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "integer", "value": "1" if value else "0"}
    if isinstance(value, int):
        return {"type": "integer", "value": str(value)}
    if isinstance(value, float):
        return {"type": "float", "value": value}
    if isinstance(value, (bytes, bytearray, memoryview)):
        return {"type": "blob", "base64": base64.b64encode(bytes(value)).decode("ascii")}
    return {"type": "text", "value": str(value)}


def _decode_value(value):
    kind = value.get("type")
    if kind == "null":
        return None
    if kind == "integer":
        return int(value["value"])
    if kind == "float":
        raw = value.get("value")
        return float("nan") if raw is None else float(raw)
    if kind == "text":
        return value.get("value", "")
    if kind == "blob":
        return base64.b64decode(value.get("base64", ""))
    raise ValueError("Turso returned an unsupported SQL value type.")


class TursoCursor:
    def __init__(self, result):
        columns = result.get("cols") or []
        self.description = [
            (col.get("name"), col.get("decltype"), None, None, None, None, None)
            for col in columns
        ] or None
        self._rows = [
            tuple(_decode_value(value) for value in row)
            for row in (result.get("rows") or [])
        ]
        self._position = 0
        self.rowcount = int(result.get("affected_row_count") or 0)
        rowid = result.get("last_insert_rowid")
        self.lastrowid = int(rowid) if rowid is not None else None

    def fetchone(self):
        if self._position >= len(self._rows):
            return None
        row = self._rows[self._position]
        self._position += 1
        return row

    def fetchall(self):
        rows = self._rows[self._position:]
        self._position = len(self._rows)
        return rows


class TursoConnection:
    def __init__(self, database_url, auth_token):
        value = database_url.strip().rstrip("/")
        if value.startswith("libsql://"):
            value = "https://" + value[len("libsql://"):]
        elif not value.startswith("https://"):
            raise ValueError("TURSO_DATABASE_URL must start with libsql:// or https://")

        if value.endswith("/v2/pipeline"):
            self.endpoint = value
        elif value.endswith("/v2"):
            self.endpoint = value + "/pipeline"
        else:
            self.endpoint = value + "/v2/pipeline"

        self._headers = {
            "Authorization": "Bearer " + auth_token,
            "Content-Type": "application/json",
        }
        self._baton = None

    def execute(self, sql, params=()):
        statement = {"sql": sql, "want_rows": True}
        if isinstance(params, dict):
            statement["named_args"] = [
                {"name": str(name), "value": _encode_value(value)}
                for name, value in params.items()
            ]
        elif params:
            if not isinstance(params, (list, tuple)):
                params = (params,)
            statement["args"] = [_encode_value(value) for value in params]

        body = {
            "baton": self._baton,
            "requests": [{"type": "execute", "stmt": statement}],
        }
        response = requests.post(
            self.endpoint,
            headers=self._headers,
            json=body,
            timeout=20,
        )
        if not response.ok:
            raise RuntimeError(
                "Turso HTTP API returned HTTP "
                + str(response.status_code)
                + ": "
                + response.text[:300]
            )

        payload = response.json()
        self._baton = payload.get("baton")
        results = payload.get("results") or []
        if not results:
            raise RuntimeError("Turso returned an empty SQL response.")
        first = results[0]
        if first.get("type") == "error":
            error = first.get("error") or {}
            raise RuntimeError(error.get("message", "Turso SQL execution failed."))
        result = (first.get("response") or {}).get("result")
        if result is None:
            raise RuntimeError("Turso response did not contain a statement result.")
        return TursoCursor(result)

    def commit(self):
        # Each HTTP statement is executed on the Turso stream.
        return None

    def close(self):
        # Turso automatically expires inactive HTTP streams.
        return None
