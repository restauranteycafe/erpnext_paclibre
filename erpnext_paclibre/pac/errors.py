"""Utilities for parsing responses from the CertificaCFDI PAC web service."""

import base64
import io
import zipfile
from xml.etree import ElementTree

TFD_TAG = "{http://www.sat.gob.mx/TimbreFiscalDigital}TimbreFiscalDigital"

class PacError(Exception):
    """Error returned by the PAC inside a response payload."""

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")

def _looks_like_xml(data: bytes) -> bool:
    stripped = data.lstrip()
    return stripped.startswith(b"<?xml") or stripped.startswith(b"<")

def _extract_xml(payload) -> bytes:
    """Extracts XML from a payload that may be:
    - plain XML (str or bytes)  <- caso de tu client.py que ya descomprime
    - base64 encoding XML directly
    - base64 encoding a ZIP containing the XML
    """
    if isinstance(payload, str):
        payload = payload.strip().encode("utf-8")
    elif isinstance(payload, bytes):
        payload = payload.strip()

    # Already XML: nothing else to do
    if _looks_like_xml(payload):
        return payload

    # Base64 -> ?
    try:
        decoded = base64.b64decode(payload, validate=False)
    except (binascii.Error, ValueError):
        raise ValueError("PAC response is neither XML nor valid base64")

    if _looks_like_xml(decoded):
        return decoded

    if decoded[:2] == b"PK":  # ZIP
        with zipfile.ZipFile(io.BytesIO(decoded)) as zf:
            return zf.read(zf.namelist()[0])

    raise ValueError("PAC response could not be interpreted")

def parse_pac_response(payload):
    """Parses a PAC response and returns (TimbreFiscalDigital element, XML root).

    Raises PacError if the response contains a <Error codigo=... mensaje=.../> node.
    """
    xml_content = _extract_xml(payload)

    try:
        root = ElementTree.fromstring(xml_content)
    except ElementTree.ParseError as e:
        raise ValueError(f"PAC response is not valid XML: {e}") from e

    error = root.find(".//Error")
    if error is not None:
        raise PacError(
            code=error.get("codigo") or "",
            message=error.get("mensaje") or "Error desconocido del PAC",
        )

    tfd = root.find(f".//{TFD_TAG}")
    if tfd is None:
        raise ValueError("PAC response XML does not contain TimbreFiscalDigital")

    return tfd, root
