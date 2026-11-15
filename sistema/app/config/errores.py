class PermisoDenegado(Exception):
    status_code = 403


class TransicionInvalida(Exception):
    status_code = 409


class ErrorDeDominio(Exception):
    status_code = 400


class RecursoNoEncontrado(ErrorDeDominio):
    status_code = 404
