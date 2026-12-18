"""Parseo de respuestas del PAC: distingue CFDI timbrado de errores."""

from lxml import etree


def parse_pac_response(payload: bytes):
    """Retorna (tfd_element, root) si es un CFDI timbrado.

    Lanza PacError si el payload es una respuesta de error del PAC/SAT
    (manual p. 36: <Error codigo=... mensaje=.../> dentro del ZIP).
    """
    root = etree.fromstring(payload)

    error = root.find(".//Error")
    if error is not None:
        raise PacError(
            f"[{error.get('codigo', '?')}] {error.get('mensaje', 'Error del PAC')}"
        )

    fault = root.find(".//{http://schemas.xmlsoap.org/soap/envelope/}Fault")
    if fault is not None:
        raise PacError(" ".join(fault.itertext()).strip() or "SOAP Fault del PAC")

    tfd = root.find(
        ".//{http://www.sat.gob.mx/TimbreFiscalDigital}TimbreFiscalDigital"
    )
    if tfd is None:
        raise PacError(
            "El XML de respuesta no contiene TimbreFiscalDigital ni un error reconocible. "
            "Revisa el XML crudo guardado en la factura."
        )
    return tfd, root
