"""Utilities for parsing responses from the CertificaCFDI PAC web service.

The PAC returns both successful stamps and errors as a ZIP-compressed,
Base64-encoded XML payload, even when the HTTP response is 200. Errors are
returned as an XML document containing an <Error codigo="..." mensaje="..."/>
node, so they must be detected before attempting to extract the stamped CFDI.
"""

import base64
import io
import zipfile
from xml.etree import ElementTree


class PacError(Exception):
    """Error returned by the PAC (CertificaCFDI) inside a response payload.

    Raised when the response XML contains an <Error codigo=... mensaje=.../>
    node instead of a stamped CFDI.
    """

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")


def _extract_xml(payload: bytes) -> bytes:
    """Extracts the XML from a Base64-encoded ZIP payload.

    Handles both the case where the payload is a Base64 string encoding a ZIP
    file and the (less common) case where it is the raw XML directly.
    """
    # 1. Decode base64 (strip whitespace/newlines that some clients add)
    decoded = base64.b64decode(payload.strip())

    # 2. If it is a ZIP archive, extract the first (and usually only) member
    if decoded[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(decoded)) as zf:
            return zf.read(zf.namelist()[0])

    # 3. Otherwise assume the bytes are already XML
    return decoded


def parse_pac_response(payload: bytes):
    """Parses a response payload from the PAC.

    Args:
        payload: The raw response body (ZIP+Base64 encoded XML).

    Returns:
        bytes: The CFDI XML content when the response is a successful stamp.

    Raises:
        PacError: When the response contains a PAC/SAT error instead of a
            stamped voucher.
        ValueError: When the payload cannot be decoded or parsed at all.
    """
    try:
        xml_content = _extract_xml(payload)
    except (ValueError, zipfile.BadZipFile) as e:
        raise ValueError(f"PAC response could not be decoded: {e}") from e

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

    return xml_content
