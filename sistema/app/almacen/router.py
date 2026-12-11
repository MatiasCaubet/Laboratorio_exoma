"""Ruteo opcional del almacén a una base aparte (CT). Si `ALMACEN_DATABASE_URL` está configurada, las tablas
`dw_*` van al alias «almacen»; si no, quedan en la base por defecto. La base operativa nunca recibe escrituras del ETL
fuera de estas tablas."""
from django.conf import settings

ALIAS = "almacen"


def alias_almacen() -> str:
    return ALIAS if ALIAS in settings.DATABASES else "default"


class RouterAlmacen:
    app = "almacen"

    def db_for_read(self, model, **hints):
        return alias_almacen() if model._meta.app_label == self.app else None

    def db_for_write(self, model, **hints):
        return alias_almacen() if model._meta.app_label == self.app else None

    def allow_relation(self, a, b, **hints):
        if self.app in (a._meta.app_label, b._meta.app_label):
            return a._meta.app_label == b._meta.app_label
        return None

    def allow_migrate(self, db, app_label, **hints):
        if alias_almacen() == "default":
            return None
        if app_label == self.app:
            return db == ALIAS
        return False if db == ALIAS else None
